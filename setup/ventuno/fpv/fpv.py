"""BlueZ RFCOMM server for proportional drive and demand-driven JPEG preview."""

import argparse
from agent_control import Agent, LOCAL
from alignment import Alignment
import base64
import fcntl
import hashlib
import hmac
import logging
from pathlib import Path
import queue
import signal
import socket
import ssl
import struct
import threading
import time

try:
    from drive_trace import emit
except ImportError:
    def emit(*_):
        pass

from phone_policy import UUID, permitted as paired_phone
PROFILE_PATH = "/lab/ircv/ventuno/fpv"
MODES = ((160, 90, 10, 36), (256, 144, 8, 40), (320, 180, 5, 42))
WIFI_MODES = ((480, 270, 15, 60), (640, 360, 15, 68), (960, 540, 15, 75))
WIFI_PORT = 8742
WIFI_INTERFACE = b"wlp3s0"


DIRECT_IP = "10.77.42.1"


def wifi_address(name=WIFI_INTERFACE):
    """Query the Wi-Fi interface on each request, including after DHCP renewal."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            interface = struct.pack("256s", name)
            flags = fcntl.ioctl(probe, 0x8913, interface)  # SIOCGIFFLAGS
            if struct.unpack_from("H", flags, 16)[0] & 0x41 != 0x41:  # UP and RUNNING
                return None
            return socket.inet_ntoa(fcntl.ioctl(probe, 0x8915, interface)[20:24])
    except OSError:
        return None


def wifi_setup_payload(device, credentials, bound_ip):
    if not device or not credentials or not bound_ip:
        return None
    try:
        if not paired_phone(device):
            return None
        ip = wifi_address()
        key = credentials[2].encode("ascii")
        if ip and ip == bound_ip and len(key) == 64:
            return key + socket.inet_aton(ip)
    except Exception:
        # Never include provisioning material or BlueZ exception data in logs.
        return None
    return None


def direct_payload(device, credentials):
    # W02 is only accepted on a paired phone's Bluetooth channel.
    if not device or not credentials or not paired_phone(device):
        return None
    if wifi_address(b"vqfpv0") != DIRECT_IP:
        return None
    try:
        lines = Path("/etc/ventuno-direct/hostapd.conf").read_text().splitlines()
        fields = dict(line.split("=", 1) for line in lines if "=" in line)
        name = fields["ssid"].encode("ascii")
        if fields.get("wpa") != "0":
            return None
        mac = Path("/sys/class/net/vqfpv0/address").read_text().strip().encode("ascii")
        key = credentials[2].encode("ascii")
        if (len(key), len(name), len(mac)) != (64, 16, 17):
            return None
        return key + socket.inet_aton(DIRECT_IP) + name + mac
    except (OSError, KeyError, ValueError, UnicodeError):
        return None


class Camera:
    def __init__(self, test_pattern=False, wifi=False):
        self.test_pattern = test_pattern
        self.modes = WIFI_MODES if wifi else MODES
        self.max_jpeg = (192 if wifi else 16) * 1024
        self.pipeline = None
        self.selection = None
        self.retry_at = 0
        self.failed_index = None

    def close(self):
        if self.pipeline is not None:
            self.pipeline.set_state(self.gst.State.NULL)
            self.pipeline = None
        self.selection = None

    def open(self, preset, index):
        emit("video_open", preset, index)
        import gi
        gi.require_version("Gst", "1.0")
        from gi.repository import Gst

        Gst.init(None)
        self.gst = Gst
        width, height, fps, quality = WIFI_MODES[1] if preset == 3 else self.modes[preset]
        preview = ""
        if preset == 3:
            quality = 82
            if self.modes is MODES or getattr(self,'measuring',False):
                preview = ("tee name=both ! queue max-size-buffers=1 leaky=downstream ! videoscale ! "
                    + ("video/x-raw,width=160,height=90 ! jpegenc quality=36 ! " if self.modes is MODES else
                       "video/x-raw,width=384,height=216 ! jpegenc quality=48 ! ") + "appsink name=thumb "
                    "max-buffers=1 drop=true sync=false both. ! queue max-size-buffers=1 leaky=downstream ! ")
        if self.test_pattern:
            source = f"videotestsrc is-live=true pattern=ball ! video/x-raw,framerate={fps}/1"
        else:
            source = (
                f"qtiqmmfsrc camera={index} name=camsrc video_0::type=preview ! "
                "image/jpeg,width=1280,height=720,framerate=15/1 ! "
                f"videorate drop-only=true ! image/jpeg,framerate={fps}/1 ! jpegdec"
            )
        self.pipeline = Gst.parse_launch(
            f"{source} ! {preview}videoscale add-borders=true ! "
            f"video/x-raw,width={width},height={height},pixel-aspect-ratio=1/1 ! "
            f"jpegenc quality={quality} ! appsink name=frames max-buffers=1 drop=true sync=false"
        )
        self.thumb = self.pipeline.get_by_name("thumb")
        self.sink = self.pipeline.get_by_name("frames")
        self.selection = (preset, index)
        self.pipeline.set_state(Gst.State.PLAYING)
        self.last_sample = time.monotonic()
        self.next_trace = 0

    def latest(self, preset, index):
        try:
            if self.selection != (preset, index):
                if self.failed_index == index and time.monotonic() < self.retry_at:
                    return b""
                self.close()
                self.open(preset, index)
            gst = self.gst
            error = self.pipeline.get_bus().pop_filtered(gst.MessageType.ERROR | gst.MessageType.EOS)
            if error is not None:
                raise RuntimeError(str(error.parse_error() if error.type == gst.MessageType.ERROR else "Camera stream ended"))
            sample = self.sink.emit("try-pull-sample", 50 * gst.MSECOND)
            if sample is None:
                if time.monotonic() - self.last_sample > 3:
                    raise RuntimeError("No camera frames in three seconds")
                return b""
            self.last_sample = time.monotonic()
            buf = sample.get_buffer()
            size = buf.get_size()
            if self.last_sample >= self.next_trace:
                emit("frame", preset, index, size)
                self.next_trace = self.last_sample + 1
            return buf.extract_dup(0, size) if size <= (196608 if preset == 3 else self.max_jpeg) else b""
        except Exception as error:
            emit("video_error", index)
            logging.warning("Camera %d: %s", index, error)
            self.close()
            self.failed_index = index
            self.retry_at = time.monotonic() + (15 if index else 2)
            return b""


def receive(link, size):
    data = bytearray()
    while len(data) < size:
        chunk = link.recv(size - len(data))
        if not chunk:
            return None
        data.extend(chunk)
    return bytes(data)


class DriveGuard:
    """Shape only fresh commands. Never repeat a command on a timer."""
    def __init__(self):
        self.turn = 0
        self.forward = 0
        self.last = None
        self.hold_until = 0

    def apply(self, power, turn, now):
        dt = 0.05 if self.last is None else min(0.06, max(0., now - self.last))
        self.last = now
        # Neutral is always immediate, including when the phone releases both axes.
        if power == 0 and turn == 0:
            self.forward = self.turn = 0
            self.hold_until = 0
            return 0, 0
        delta = turn - self.turn
        hard = abs(delta) > 20
        # The MCU applies the new steering pulse immediately, but changes PWM
        # on the next 20 ms tick. Lower power one command ahead of a large turn.
        if hard and self.forward > 30:
            self.hold_until = now + .04
        if now < self.hold_until:
            self.forward = min(power, 30) if power > 0 else 0
            return self.forward, self.turn
        step = int(250 * dt)
        self.turn += max(-step, min(step, delta))
        if power > 0:
            limit = 30 if hard or abs(turn) >= 30 or abs(self.turn) >= 30 else 100
            power = min(power, limit, self.forward + int(150 * dt))
        self.forward = max(0, power)
        return power, self.turn


class Session:
    def __init__(self, link, drive, camera, provision=None, bridge=None):
        self.bridge=bridge
        self.alignment=None
        self.link = link
        self.drive = drive
        self.camera = camera
        self.provision = provision
        self.agent = None
        self.viewer = None
        self.view = 1
        self.fault_code = b"CONTROL"
        self.ai_fault = False
        self.handoff = False
        self.released = threading.Event()
        self.halted = threading.Event()
        self.video_requests = queue.Queue(maxsize=1)
        self.video_response = queue.Queue(maxsize=1)

    def send(self, kind, payload):
        self.link.settimeout(0.22)
        self.link.sendall(struct.pack(">cI", kind, len(payload)) + payload)

    def close(self):
        self.halted.set()
        try:
            self.link.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def close_viewer(self):
        old,self.viewer=self.viewer,None
        if old:old.close()

    def cancel_agent(self):
        old, self.agent = self.agent, None
        if old is not None:old.close()

    def video(self):
        idle = time.monotonic()
        try:
            while not self.halted.is_set():
                owner = self.agent or self.viewer
                if self.alignment is not None:
                    align=self.alignment
                    self.camera.measuring=True
                    frame=self.camera.latest(3,0)
                    if self.halted.is_set():break
                    align.m.feed(frame)
                    try:self.video_requests.get_nowait()
                    except queue.Empty:continue
                    sample=self.camera.thumb.emit("try-pull-sample",0) if self.camera.thumb else None
                    buf=sample.get_buffer() if sample else None
                    jpeg=buf.extract_dup(0,buf.get_size()) if buf and buf.get_size()<self.camera.max_jpeg-20 else b""
                    index=0
                elif owner is not None and not owner.stop.is_set():
                    mode=self.view+(3 if self.camera.modes is MODES else 0)
                    owner.view=mode
                    jpeg=self.camera.latest(1 if self.camera.modes is WIFI_MODES else 3,0)
                    if owner is not (self.agent or self.viewer):continue
                    if jpeg:owner.offer(jpeg)
                    else:self.halted.wait(.003)
                    try:preset,index=self.video_requests.get_nowait()
                    except queue.Empty:continue
                    if LOCAL:
                        requested_view=index-1 if index>=3 else 1
                        mode=requested_view+(3 if self.camera.modes is MODES else 0)
                        view=owner.preview
                        if view and view[1]==mode and time.monotonic()-view[0]<.36:
                            jpeg=view[2]
                        elif requested_view!=1 or self.camera.modes is MODES:
                            jpeg=b""
                    elif self.camera.modes is MODES:
                        sample=self.camera.thumb.emit("try-pull-sample",0) if jpeg and self.camera.thumb else None
                        buf=sample.get_buffer() if sample else None
                        jpeg=buf.extract_dup(0,buf.get_size()) if buf and buf.get_size()<=self.camera.max_jpeg else b""
                else:
                    try:
                        preset,index=self.video_requests.get(timeout=.08)
                        idle=time.monotonic()
                    except queue.Empty:
                        if time.monotonic()-idle>.8:self.camera.close()
                        continue
                    if index>=3:jpeg=b""
                    else:jpeg=self.camera.latest(preset,index)
                if self.bridge and jpeg.startswith(b"\xff\xd8") and len(jpeg)+18<=self.camera.max_jpeg:
                    jpeg=jpeg[:2]+b"\xff\xef\x00\x06VQC1"+jpeg[2:]
                if LOCAL and jpeg.startswith(b"\xff\xd8") and len(jpeg)+10<=self.camera.max_jpeg:
                    # APP15 negotiates display capability without changing legacy JPEG clients.
                    jpeg=jpeg[:2]+b"\xff\xef\x00\x08VQSEG"+bytes([index-1 if index>=3 else 1])+jpeg[2:]
                self.video_response.put_nowait(jpeg)
        except (OSError, ValueError, queue.Full):
            self.close()
        finally:
            self.camera.close()

    def run(self):
        video = threading.Thread(target=self.video, name="fpv-camera", daemon=True)
        armed = False
        guard = DriveGuard()
        first_packet = True
        drive_requested = False
        last_control = 0.
        commands = bytearray()
        received_at = time.monotonic()
        try:
            while not self.halted.is_set():
                if self.agent is not None and time.monotonic()-last_control > .24:
                    logging.warning("AI stop LINK gap %.3fs",time.monotonic()-last_control)
                    self.fault_code=b"LINK"
                    self.cancel_agent()
                    self.ai_fault = True
                    armed = self.drive(0,0)
                    guard = DriveGuard()
                self.link.settimeout(0.025)
                try:
                    chunk = self.link.recv(3 - len(commands))
                    if not chunk:
                        break
                    commands.extend(chunk)
                except socket.timeout:
                    if time.monotonic() - received_at > 0.6:
                        break
                if len(commands) == 3:
                    received_at = time.monotonic()
                    if first_packet and commands in (b"W01", b"W02"):
                        direct = commands == b"W02"
                        payload = self.provision(direct) if self.provision else None
                        if payload is not None:
                            self.handoff = direct
                            emit("wifi_setup", int(direct))
                            self.send(b"W", payload)
                            logging.info("Wi-Fi setup reply sent to paired phone")
                            # Leave the RFCOMM link open until the phone consumes the reply.
                            # Do not interpret any later bytes as a drive or video command.
                            self.link.settimeout(0.5)
                            try:
                                self.link.recv(1)
                            except (OSError, socket.timeout):
                                pass
                        else:
                            logging.info("Wi-Fi setup refused")
                        break
                    first_packet = False
                    kind, first, second = struct.unpack(">cbb", commands)
                    commands.clear()
                    if kind==b"C" and self.bridge and not self.camera.test_pattern:
                        if not armed or self.agent or self.viewer or self.ai_fault:break
                        if self.alignment is None:
                            if (first,second)!=(0,0) or not self.drive(0,0):break
                            self.alignment=Alignment(self.bridge)
                            if video.ident is None:video.start()
                        if first==4 and received_at-last_control>.22:first=2
                        last_control=received_at
                        self.send(b"C",self.alignment.handle(first,second))
                        self.send(b"A",b"\x01")
                    elif self.alignment and (kind!=b"V" or second!=0):
                        # Switching modes requires a fresh authenticated connection.
                        break
                    elif kind == b"I" and first == 1 and 1 <= second <= 100:
                        now = time.monotonic()
                        if not armed or now-last_control > .24 or self.camera.test_pattern:
                            self.fault_code=b"LINK" if now-last_control>.24 else b"MCU"
                            logging.warning("AI stop %s gap %.3fs",self.fault_code,now-last_control)
                            self.ai_fault = True
                        last_control = now
                        if self.agent is None and not self.ai_fault:
                            self.close_viewer()
                            self.agent = Agent()
                            guard = DriveGuard()
                            if video.ident is None:video.start()
                        if self.ai_fault:
                            command, report = (0,0), bytes([4])+self.fault_code
                        else:
                            command,report = self.agent.command(now,second)
                        if report[0]>=3:
                            self.ai_fault = True
                            self.cancel_agent()
                        drive_requested = True
                        emit("ai_status",report[0],int(1000*(now-self.agent.result[4])) if self.agent and report[0]==2 else 0)
                        emit("command",*command,int(armed))
                        safe = guard.apply(*command,now)
                        armed = self.drive(*safe)
                        if not armed:
                            self.ai_fault = True
                            self.cancel_agent()
                            guard = DriveGuard()
                            report = bytes([4])+b"MCU"
                        emit("reply",int(armed))
                        self.send(b"I", report)
                        self.send(b"A", bytes((armed,)))
                    elif kind == b"D" and -100 <= first <= 100 and -100 <= second <= 100:
                        last_control = received_at
                        if self.agent is not None or self.ai_fault:
                            self.cancel_agent()
                            guard = DriveGuard()
                            self.ai_fault = first != 0 or second != 0
                            first = second = 0
                        emit("command", first, second, int(armed))
                        drive_requested = True
                        if armed or (first == 0 and second == 0):
                            safe = guard.apply(first, second, received_at)
                            armed = self.drive(*safe)
                            if not armed:
                                guard = DriveGuard()
                        else:
                            armed = False
                        emit("reply", int(armed))
                        self.send(b"A", bytes((armed,)))
                    elif kind == b"V" and 0 <= first < len(MODES) and 0 <= second <= (4 if LOCAL else 2):
                        self.view=second-1 if second>=3 else 1
                        if second>=3 and self.agent is None and self.viewer is None and not self.ai_fault:
                            # Preview has no path to drive(). ON always opens a fresh 46-frame history.
                            self.viewer=Agent()
                        elif second<3:self.close_viewer()
                        if video.ident is None:
                            video.start()
                        self.video_requests.put_nowait((first, second))
                    else:
                        break
                if not self.video_response.empty():
                    self.send(b"J", self.video_response.get_nowait())
        except (OSError, ValueError, queue.Full):
            pass
        finally:
            self.close()
            self.cancel_agent()
            self.close_viewer()
            if self.alignment:self.alignment.close()
            if drive_requested:
                emit("neutral_on_close")
                self.drive(0, 0)
            self.link.close()
            if video.ident is not None:
                video.join()


def wifi_credentials(path):
    cert = path / "wifi.crt"
    token = bytes.fromhex((path / "wifi.token").read_text().strip())
    if len(token) != 16:
        raise ValueError("Wi-Fi token must be 16 bytes")
    pin = hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).digest()
    key = base64.urlsafe_b64encode(pin + token).decode().rstrip("=")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(cert, path / "wifi.key")
    return context, token, key


def wifi_server(credentials, serve, host, direct=False):
    context, token, _key = credentials
    discovery = None
    if not direct:
        from discovery import Discovery
        discovery = Discovery(base64.urlsafe_b64decode(_key)[:32])
        discovery.start()
        logging.info("Phone discovery active on Wi-Fi UDP 8743")
    listener = socket.create_server((host, WIFI_PORT))

    def accept():
        with listener:
            while True:
                link, _address = listener.accept()
                emit("wifi_accept", int(direct))
                stage = 0
                try:
                    link.settimeout(2)
                    link.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                    link = context.wrap_socket(link, server_side=True)
                    stage = 1
                    presented = receive(link, 20)
                    if not (presented and presented[:4] == b"WFP1" and
                            (hmac.compare_digest(presented[4:], token) or
                             (discovery and discovery.consume(_address[0], presented[4:])))):
                        emit("wifi_denied", int(direct))
                        link.close()
                        continue
                    if serve(link, None, True, direct) is None:
                        emit("wifi_busy", int(direct))
                        link.close()
                except OSError as exc:
                    emit("wifi_error", int(direct), stage, exc.errno or 0)
                    link.close()

    thread = threading.Thread(target=accept, name="fpv-wifi", daemon=True)
    thread.start()
    return thread


def run_service(test_pattern, wifi=None, wifi_host="0.0.0.0", bluetooth=True):
    from gi.repository import GLib
    from rc_bridge import DriveBridge

    loop = GLib.MainLoop()
    emit("bridge_start")
    bridge = DriveBridge()
    emit("bridge_ready")
    logging.info("RC bridge and STM32 read-only check passed")
    bound_ip = wifi_address() if wifi else None
    direct_on = bool(wifi and wifi_address(b"vqfpv0") == DIRECT_IP)
    last_error = None

    def drive(throttle, steer):
        nonlocal last_error
        started = time.monotonic_ns()
        emit("rpc_start", throttle, steer)
        try:
            ok = bridge.drive(throttle, steer)
            error = None if ok else "STM32 rejected FPV command"
        except Exception as exc:
            ok, error = False, str(exc)
        emit("rpc_result", int(ok), (time.monotonic_ns() - started) // 1000)
        if error and error != last_error:
            logging.warning("%s", error)
        last_error = error
        return ok

    active = None
    lock = threading.Lock()

    def serve(link, device, is_wifi, via_ap=False):
        nonlocal active
        # An authenticated TCP connection can beat the RFCOMM close callback.
        # Only wait for a setup-only W02 session. Never displace a driver.
        if via_ap:
            with lock:
                old = active[0] if active and active[0].handoff else None
            if old is not None:
                emit("wifi_handoff_wait")
                old.released.wait(.75)
        with lock:
            if active is not None:
                return None
            def provision(direct):
                if is_wifi:
                    return None
                if direct:
                    return direct_payload(device, wifi) if direct_on else None
                return wifi_setup_payload(device, wifi, bound_ip)
            session = Session(link, drive, Camera(test_pattern, is_wifi), provision, bridge)
            logging.info("%s session opened", "Wi-Fi" if is_wifi else "Bluetooth")
            emit("session", 2 if via_ap else int(is_wifi))
            active = session, device

        def run():
            nonlocal active
            try:
                session.run()
            finally:
                with lock:
                    active = None
                    session.released.set()
                emit("session_end", 2 if via_ap else int(is_wifi))
                logging.info("%s session closed", "Wi-Fi" if is_wifi else "Bluetooth")

        threading.Thread(target=run, name="fpv-link", daemon=True).start()
        return session

    def close_active(device=None):
        with lock:
            if active is not None and (device is None or active[1] == device):
                active[0].close()

    profile = listener = ap_listener = None

    def check_health():
        changed = wifi and (wifi_address() != bound_ip or
                            (wifi_address(b"vqfpv0") == DIRECT_IP) != direct_on)
        if (not bridge.healthy() or (listener and not listener.is_alive()) or
                (ap_listener and not ap_listener.is_alive()) or (changed and active is None)):
            emit("health_restart", int(bridge.healthy()), int(bool(listener and listener.is_alive())),
                 int(wifi_address() == bound_ip))
            logging.warning("Network or bridge changed, restarting FPV")
            loop.quit()
            return False
        return True

    try:
        profile = setup_bluetooth(serve, close_active, loop) if bluetooth else None
        if direct_on:
            ap_listener = wifi_server(wifi, serve, DIRECT_IP, direct=True)
        if bound_ip:
            listener = wifi_server(wifi, serve, bound_ip)
            logging.info("VENTUNO FPV Wi-Fi listener on %s:%d", bound_ip, WIFI_PORT)
        GLib.timeout_add_seconds(3, check_health)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, loop.quit)
        loop.run()
    finally:
        close_active()
        bridge.disconnect()
        # Keep the D-Bus profile alive until the process finishes.
        del profile


def setup_bluetooth(serve, close_active, loop):
    import dbus
    import dbus.service
    from dbus.mainloop.glib import DBusGMainLoop

    DBusGMainLoop(set_as_default=True)
    bus = dbus.SystemBus()
    class Profile(dbus.service.Object):
        @dbus.service.method("org.bluez.Profile1", in_signature="", out_signature="")
        def Release(self):
            loop.quit()

        @dbus.service.method("org.bluez.Profile1", in_signature="oha{sv}", out_signature="", sender_keyword="sender")
        def NewConnection(self, device, fd, _properties, sender=None):
            if sender != bus.get_name_owner("org.bluez") or not paired_phone(device):
                raise dbus.exceptions.DBusException("Not an authenticated paired phone", name="org.bluez.Error.Rejected")
            link = socket.socket(fileno=fd.take())
            if serve(link, device, False) is None:
                link.close()
                raise dbus.exceptions.DBusException("FPV in use", name="org.bluez.Error.Rejected")

        @dbus.service.method("org.bluez.Profile1", in_signature="o", out_signature="")
        def RequestDisconnection(self, device):
            close_active(device)

    profile = Profile(bus, PROFILE_PATH)
    manager = dbus.Interface(bus.get_object("org.bluez", "/org/bluez"), "org.bluez.ProfileManager1")
    manager.RegisterProfile(PROFILE_PATH, UUID, dbus.Dictionary({
        "Name": "VENTUNO FPV",
        "Role": "server",
        "Channel": dbus.UInt16(22),
        "RequireAuthentication": dbus.Boolean(True),
        # Only this profile uses its own Device1 class and bond check in NewConnection.
        "RequireAuthorization": dbus.Boolean(False),
    }, signature="sv"))

    bus.add_signal_receiver(
        lambda _name, _old, new: loop.quit() if not new else None,
        dbus_interface="org.freedesktop.DBus", signal_name="NameOwnerChanged", arg0="org.bluez",
    )
    logging.info("VENTUNO FPV ready on RFCOMM 22 for paired phones")
    return profile


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test-pattern", action="store_true", help="Preview a GStreamer test pattern instead of CSI")
    parser.add_argument("--wifi", type=Path, metavar="KEY_DIR", help="Directory with the generated Wi-Fi credentials")
    parser.add_argument("--wifi-host", default="0.0.0.0", help="Wi-Fi listen address (default: all IPv4 interfaces)")
    parser.add_argument("--wifi-key", action="store_true", help="Print the Android pairing key and exit")
    parser.add_argument("--no-bluetooth", action="store_true", help="Start only the Wi-Fi listener")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if (args.wifi_key or args.no_bluetooth) and args.wifi is None:
        parser.error("--wifi KEY_DIR is required")
    credentials = wifi_credentials(args.wifi) if args.wifi else None
    if args.wifi_key:
        print(credentials[2])
    else:
        run_service(args.test_pattern, credentials, args.wifi_host, not args.no_bluetooth)
