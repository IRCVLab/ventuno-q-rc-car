"""BlueZ RFCOMM server for proportional drive and demand-driven JPEG preview."""

import argparse
import base64
import hashlib
import hmac
import logging
from pathlib import Path
import queue
import socket
import ssl
import struct
import threading
import time

UUID = "776835bf-3e2f-45de-bc9b-c84590027f8f"
PROFILE_PATH = "/lab/ircv/ventuno/fpv"
MODES = ((160, 90, 10, 36), (256, 144, 8, 40), (320, 180, 5, 42))
WIFI_MODES = ((480, 270, 15, 60), (640, 360, 15, 68), (960, 540, 15, 75))
WIFI_PORT = 8742


class Camera:
    def __init__(self, test_pattern=False, wifi=False):
        self.test_pattern = test_pattern
        self.modes = WIFI_MODES if wifi else MODES
        self.max_jpeg = (192 if wifi else 16) * 1024
        self.pipeline = None
        self.selection = None
        self.retry_at = 0

    def close(self):
        if self.pipeline is not None:
            self.pipeline.set_state(self.gst.State.NULL)
            self.pipeline = None
        self.selection = None

    def open(self, preset, index):
        import gi
        gi.require_version("Gst", "1.0")
        from gi.repository import Gst

        Gst.init(None)
        self.gst = Gst
        width, height, fps, quality = self.modes[preset]
        if self.test_pattern:
            source = f"videotestsrc is-live=true pattern=ball ! video/x-raw,framerate={fps}/1"
        else:
            source = (
                f"qtiqmmfsrc camera={index} name=camsrc video_0::type=preview ! "
                "image/jpeg,width=1280,height=720,framerate=15/1 ! "
                f"videorate drop-only=true ! image/jpeg,framerate={fps}/1 ! jpegdec"
            )
        self.pipeline = Gst.parse_launch(
            f"{source} ! videoscale add-borders=true ! "
            f"video/x-raw,width={width},height={height},pixel-aspect-ratio=1/1 ! "
            f"jpegenc quality={quality} ! appsink name=frames max-buffers=1 drop=true sync=false"
        )
        self.sink = self.pipeline.get_by_name("frames")
        self.selection = (preset, index)
        self.pipeline.set_state(Gst.State.PLAYING)
        self.last_sample = time.monotonic()

    def latest(self, preset, index):
        try:
            if self.selection != (preset, index):
                if time.monotonic() < self.retry_at:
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
            return buf.extract_dup(0, size) if size <= self.max_jpeg else b""
        except Exception as error:
            logging.warning("Camera %d: %s", index, error)
            self.close()
            self.retry_at = time.monotonic() + 2
            return b""


def receive(link, size):
    data = bytearray()
    while len(data) < size:
        chunk = link.recv(size - len(data))
        if not chunk:
            return None
        data.extend(chunk)
    return bytes(data)


class Session:
    def __init__(self, link, drive, camera, pairing_key=None):
        self.pairing_key = pairing_key
        self.link = link
        self.drive = drive
        self.camera = camera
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

    def video(self):
        try:
            while not self.halted.is_set():
                try:
                    preset, index = self.video_requests.get(timeout=0.8)
                except queue.Empty:
                    self.camera.close()
                    continue
                jpeg = self.camera.latest(preset, index)
                self.video_response.put_nowait(jpeg)
        except (OSError, ValueError, queue.Full):
            self.close()
        finally:
            self.camera.close()

    def run(self):
        video = threading.Thread(target=self.video, name="fpv-camera", daemon=True)
        armed = False
        first_packet = True
        provisioning = False
        commands = bytearray()
        received_at = time.monotonic()
        try:
            while not self.halted.is_set():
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
                    kind, first, second = struct.unpack(">cbb", commands)
                    if first_packet and commands == b"W01":
                        provisioning = True
                        if self.pairing_key:
                            self.send(b"W", pairing_payload(self.pairing_key))
                            # Let RFCOMM drain before shutdown. Never parse drive data here.
                            if self.link.family == getattr(socket, "AF_BLUETOOTH", -1):
                                self.link.settimeout(0.5)
                                self.link.recv(1)
                        break
                    commands.clear()
                    if first_packet:
                        video.start()
                        first_packet = False
                    if kind == b"D" and -100 <= first <= 100 and -100 <= second <= 100:
                        armed = (armed or (first == 0 and second == 0)) and self.drive(first, second)
                        self.send(b"A", bytes((armed,)))
                    elif kind == b"V" and 0 <= first < len(MODES) and 0 <= second <= 2:
                        self.video_requests.put_nowait((first, second))
                    else:
                        break
                if not self.video_response.empty():
                    self.send(b"J", self.video_response.get_nowait())
        except (OSError, ValueError, queue.Full):
            pass
        finally:
            self.close()
            if not provisioning:
                self.drive(0, 0)
            self.link.close()
            if not first_packet:
                video.join()


def pairing_payload(key):
    # Prefer the wireless LAN even when Ethernet owns the default route.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        for _, name in socket.if_nameindex():
            if not name.startswith("wl"):
                continue
            try:
                import fcntl
                request = struct.pack("256s", name.encode()[:15])
                address = fcntl.ioctl(probe, 0x8915, request)[20:24]  # SIOCGIFADDR
                break
            except OSError:
                continue
        else:
            # Select the local route without sending a datagram.
            probe.connect(("192.0.2.1", 9))
            address = socket.inet_aton(probe.getsockname()[0])
    return key.encode("ascii") + address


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


def wifi_server(credentials, serve, host, discovery=None):
    context, token, _key = credentials
    listener = socket.create_server((host, WIFI_PORT))

    def accept():
        with listener:
            while True:
                link, _address = listener.accept()
                try:
                    link.settimeout(2)
                    link.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                    link = context.wrap_socket(link, server_side=True)
                    presented = receive(link, 20)
                    if not (presented and presented[:4] == b"WFP1" and
                            (hmac.compare_digest(presented[4:], token) or
                             (discovery and discovery.consume(_address[0], presented[4:])))):
                        link.close()
                        continue
                    if serve(link, None, True) is None:
                        link.close()
                except OSError:
                    link.close()

    threading.Thread(target=accept, name="fpv-wifi", daemon=True).start()


def run_service(test_pattern, wifi=None, wifi_host="0.0.0.0", bluetooth=True, open_phones=False):
    from gi.repository import GLib
    from arduino.router_bridge import Bridge

    loop = GLib.MainLoop()
    bridge = Bridge()
    bridge.connect(timeout=0.2)
    last_error = None

    def drive(throttle, steer):
        nonlocal last_error
        try:
            ok = bridge.call("rc_fpv_drive", throttle, steer, timeout=0.12) is True
            error = None if ok else "STM32 rejected FPV command"
        except Exception as exc:
            ok, error = False, str(exc)
        if error and error != last_error:
            logging.warning("%s", error)
        last_error = error
        return ok

    active = None
    lock = threading.Lock()

    def serve(link, device, is_wifi, trusted=False):
        nonlocal active
        with lock:
            if active is not None:
                return None
            key = wifi[2] if wifi and not is_wifi and device and trusted else None
            session = Session(link, drive, Camera(test_pattern, is_wifi), key)
            active = session, device

        def run():
            nonlocal active
            try:
                session.run()
            finally:
                with lock:
                    active = None

        threading.Thread(target=run, name="fpv-link", daemon=True).start()
        return session

    def close_active(device=None):
        with lock:
            if active is not None and (device is None or active[1] == device):
                active[0].close()

    profile = setup_bluetooth(serve, close_active, loop, open_phones) if bluetooth else None
    if wifi is not None:
        discovery = None
        if open_phones:
            from discovery import Discovery
            discovery = Discovery(base64.urlsafe_b64decode(wifi[2])[:32])
            discovery.start()
        wifi_server(wifi, serve, wifi_host, discovery)
        logging.info("VENTUNO FPV Wi-Fi listener on %s:%d", wifi_host, WIFI_PORT)
    try:
        if bluetooth and open_phones:
            import phone_pairing
            phone_pairing.main(loop)
        else:
            loop.run()
    finally:
        close_active()
        bridge.disconnect()
        # Keep the D-Bus profile alive until the process finishes.
        del profile


def setup_bluetooth(serve, close_active, loop, open_phones=False):
    import dbus
    import dbus.service
    from dbus.mainloop.glib import DBusGMainLoop

    DBusGMainLoop(set_as_default=True)
    bus = dbus.SystemBus()
    class Profile(dbus.service.Object):
        @dbus.service.method("org.bluez.Profile1", in_signature="", out_signature="")
        def Release(self):
            loop.quit()

        @dbus.service.method("org.bluez.Profile1", in_signature="oha{sv}", out_signature="")
        def NewConnection(self, device, fd, _properties):
            link = socket.socket(fileno=fd.take())
            if open_phones:
                from phone_policy import permitted
                trusted = permitted(device)
                if not trusted:
                    link.close()
                    raise dbus.exceptions.DBusException("Paired phones only", name="org.bluez.Error.Rejected")
            else:
                trusted = False
                try:
                    props = dbus.Interface(bus.get_object("org.bluez", device), "org.freedesktop.DBus.Properties")
                    info = props.GetAll("org.bluez.Device1")
                    is_phone = (int(info.get("Class", 0)) & 0x1F00) == 0x0200
                    trusted = bool(is_phone and info.get("Paired") and info.get("Trusted"))
                except dbus.DBusException:
                    logging.warning("Cannot verify Bluetooth trust for Wi-Fi setup")
            if serve(link, device, False, trusted) is None:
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
        "RequireAuthorization": dbus.Boolean(not open_phones),
    }, signature="sv"))

    bus.add_signal_receiver(
        lambda _name, _old, new: loop.quit() if not new else None,
        dbus_interface="org.freedesktop.DBus", signal_name="NameOwnerChanged", arg0="org.bluez",
    )
    logging.info("VENTUNO FPV Bluetooth profile ready")
    return profile


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test-pattern", action="store_true", help="Preview a GStreamer test pattern instead of CSI")
    parser.add_argument("--wifi", type=Path, metavar="KEY_DIR", help="Directory with the generated Wi-Fi credentials")
    parser.add_argument("--wifi-host", default="0.0.0.0", help="Wi-Fi listen address (default: all IPv4 interfaces)")
    parser.add_argument("--wifi-key", action="store_true", help="Print the Android pairing key and exit")
    parser.add_argument("--no-bluetooth", action="store_true", help="Start only the Wi-Fi listener")
    parser.add_argument("--open-phones", action="store_true",
                        help="Allow phones on the local WLAN and accept phone pairing without a board prompt")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if (args.wifi_key or args.no_bluetooth) and args.wifi is None:
        parser.error("--wifi KEY_DIR is required")
    credentials = wifi_credentials(args.wifi) if args.wifi else None
    if args.wifi_key:
        print(credentials[2])
    else:
        run_service(args.test_pattern, credentials, args.wifi_host, not args.no_bluetooth, args.open_phones)
