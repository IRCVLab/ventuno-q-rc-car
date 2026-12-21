"""Local FPV diagnostics. The control process only posts small nonblocking datagrams."""
import json
from collections import deque
from statistics import median
import re
import subprocess
import sys
import os
from pathlib import Path
import socket
import time

ENDPOINT = str(Path(os.environ.get("XDG_RUNTIME_DIR", "/run/user/%d" % getattr(os, "getuid", lambda: 0)())) / "ventuno-trace.sock")
DEST = Path.home() / ".local/state/ventuno-fpv"
_sender = None
_dropped = 0


def emit(event, *values):
    global _sender, _dropped
    try:
        if _sender is None:
            _sender = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM | socket.SOCK_NONBLOCK)
        message = [time.monotonic_ns(), event, values, _dropped]
        _sender.sendto(json.dumps(message, separators=(",", ":")).encode("ascii"), ENDPOINT)
        _dropped = 0
    except (OSError, ValueError, TypeError):
        _dropped += 1


def channels():
    result = {}
    for label in Path("/sys/bus/iio/devices").glob("iio:device*/in_voltage*_label"):
        try:
            name = label.read_text().strip()
            if name.endswith("_vph_pwr"):
                result[name] = label.with_name(label.name.replace("_label", "_input"))
        except OSError:
            pass
    return result


def read(path):
    try:
        return int(path.read_text())
    except (ValueError, OSError):
        return None


def input_monitor():
    # U20 is after the input switch. J8 branches off before the current shunt.
    for path in Path("/sys/bus/i2c/devices/12-0040/hwmon").glob("hwmon*"):
        try:
            if (path / "name").read_text().strip() == "ina232":
                return path
        except OSError:
            pass
    return None



def recent_lines(limit=2*1024*1024):
    """Preserve the pre-failure tail across file rollover and partial writes."""
    chunks = []
    for suffix in ("", ".1", ".2", ".3"):
        try:
            with (DEST / ("drive.jsonl" + suffix)).open("rb") as f:
                size = f.seek(0, 2)
                offset = max(0, size - limit)
                if offset:
                    f.seek(offset-1)
                    if f.read(1) != b"\n":
                        f.readline()
                else:
                    f.seek(0)
                data = f.read()
                chunks.append(data[:data.rfind(b"\n")+1])
                limit -= len(data)
                if offset or limit <= 0:
                    break
        except FileNotFoundError:
            break
    return b"".join(reversed(chunks)).splitlines(keepends=True)


def decode(line):
    try:
        row = json.loads(line)
        if isinstance(row, dict) and isinstance(row.get("data"), dict):
            row = row["data"]
        if (isinstance(row, dict) and isinstance(row.get("boot"), str)
                and all(isinstance(row.get(k), int) for k in ("mono_ns", "seq"))
                and isinstance(row.get("event"), str)):
            return row
    except (ValueError, TypeError):
        pass


def evidence(rows):
    """Observations, not a power-loss verdict. Times use the source monotonic clock."""
    tail = rows[-1]
    end = max(x["mono_ns"] for x in rows)
    window = [x for x in rows if x["mono_ns"] >= end - 5_000_000_000]
    def last(name):
        for r in reversed(window):
            if r["event"] == name:
                return [round((end-r["mono_ns"])/1e6, 1), r.get("args", [])]
    power = [r for r in window if r["event"] == "board_input" and isinstance(r.get("mv"), int)]
    drive_voltage = next((r for r in reversed(power) if "drive_ns" in r), {})
    times = [r["mono_ns"] for r in power] + [end]
    warnings = list(dict.fromkeys(r["event"] for r in window if
                    r["event"].endswith(("_warning", "_fault", "_failed", "_lost")) or
                    r["event"] in ("shutdown_request", "suspend_request", "power_button",
                                   "health_restart", "bridge_start", "recorder_stop")))
    return dict(previous_boot=tail["boot"], last_seq=tail["seq"], last_event=tail["event"],
                last_ns=end, command=last("command"), forwarded=last("rpc_start"),
                response=last("rpc_result"), probe=last("probe"), frame=last("frame"),
                wheel_count=last("wheel_count"), wheel_command=last("wheel_command"),
                min_mv=min((r["mv"] for r in power), default=None),
                last_mv=power[-1]["mv"] if power else None,
                drive_ns=drive_voltage.get("drive_ns"), base_mv=drive_voltage.get("base_mv"),
                drive_min_mv=drive_voltage.get("drive_min_mv"), drop_mv=drive_voltage.get("drop_mv"),
                max_board_ma=max((r["ma"] for r in power if isinstance(r.get("ma"), int)), default=None),
                samples=len(power), last_sample_age_ms=round((end-times[-2])/1e6, 2) if power else None,
                max_sample_gap_ms=round(max((b-a for a,b in zip(times,times[1:])), default=0)/1e6,2) if power else None,
                missed=sum(r.get("missed",0) for r in window),
                gaps=sum(max(0,b["seq"]-a["seq"]-1) for a,b in zip(window,window[1:])),
                markers=warnings[:16])


def preserve(boot):
    lines = recent_lines()
    rows = [r for line in lines if (r := decode(line))]
    if not rows:
        return
    prior = rows[-1]["boot"]
    if not re.fullmatch("[a-f0-9-]{36}", prior):
        return
    start = len(rows)-1
    while start and rows[start-1]["boot"] == prior and rows[start]["event"] != "recorder_start":
        start -= 1
    details = evidence(rows[start:])
    details.update(boot_changed=prior != boot, recorder_stopped=rows[-1]["event"] == "recorder_stop")
    if prior != boot or not details["recorder_stopped"]:
        folder = DEST/"incidents"
        folder.mkdir(mode=0o700, exist_ok=True)
        dst = folder / ("tail-%s-%d.jsonl" % (prior, details["last_ns"]))
        temp = dst.with_suffix(".part")
        with temp.open("wb") as f:
            f.writelines(lines)
            f.flush()
            os.fdatasync(f.fileno())
        os.replace(temp,dst)
        for old in sorted(folder.glob("tail-*.jsonl"), key=lambda p:p.stat().st_mtime_ns)[:-10]:
            if re.fullmatch(r"tail-[a-f0-9-]{36}-\d+\.jsonl", old.name):
                old.unlink()
    return details


def boot_checks(boot, previous):
    # A journal recovery is evidence of an unclean close, not proof of a brownout.
    rules = (
        ("unclean_journal", r"uncleanly shut down|recovering journal|recovery complete"),
        ("shutdown", r"Reached target (System )?(Power-Off|Reboot)|Powering off|Shutting down\."),
        ("button", r"Power key pressed|Power key long press|Power button pressed"),
        ("kernel", r"Kernel panic|soft lockup|hard lockup|Oops:|fatal exception"),
        ("supply", r"under.?volt|over.?curr|brownout|\buvlo\b|power failure"),
        ("thermal", r"critical temperature reached|thermal shutdown"),
        ("sleep", r"PM: suspend entry|Entering sleep state"),
        ("oom", r"oom-kill|out of memory|killed process \d+"),
        ("fpv", r"^ventuno-fpv\.service: Main process exited"),
    )
    # Relative boot numbers are unreliable before network time has settled.
    # The recorder already saved the correct UUID in the previous trace.
    prior = (previous or {}).get("previous_boot")
    for index, ident, checks in ((0,boot,rules[:1]), (-1,prior,rules[1:])):
        if index == -1 and (not ident or ident == boot):
            continue
        boot_id = ident.replace("-", "")
        if not re.fullmatch(r"[0-9a-f]{32}", boot_id):
            emit("journal_scan",index,0)
            continue
        try:
            command = ["journalctl","--no-pager","-q","-b",boot_id,"-t","kernel","-t","systemd",
                       "-t","systemd-logind","-t","systemd-journald","-o","json","--output-fields=MESSAGE,_BOOT_ID"]
            result = subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
            hits = {}
            end = 0
            with result:
                for line in result.stdout:
                    row = json.loads(line)
                    if row.get("_BOOT_ID") != boot_id:
                        continue
                    stamp = int(row["__MONOTONIC_TIMESTAMP"])
                    end = max(end,stamp)
                    msg = row.get("MESSAGE","")
                    if not isinstance(msg,str):
                        continue
                    for name,pattern in checks:
                        if re.search(pattern,msg,re.I):
                            hits[name] = stamp
            emit("journal_scan",index,int(bool(end) and result.returncode==0))
            if end:
                emit("journal_last_ms",index,end//1000)
            for name,stamp in hits.items():
                emit("journal_"+name,index,(end-stamp)//1000)
        except (OSError,ValueError,KeyError):
            emit("journal_scan",index,0)


def status():
    temp = []
    for p in Path("/sys/class/thermal").glob("thermal_zone*/temp"):
        try:
            if (p.parent/"type").read_text().strip().startswith(("cpu","pmm","camss","gpuss")):
                temp.append(p)
        except OSError:
            pass
    while True:
        try:
            values = [v for p in temp if (v := read(p)) is not None]
            free = int(next(l.split()[1] for l in Path("/proc/meminfo").read_text().splitlines()
                            if l.startswith("MemAvailable:")))
            signal = next((int(float(l.split()[3])) for l in Path("/proc/net/wireless").read_text().splitlines()
                           if "wlp3s0:" in l), -999)
            net = Path("/sys/class/net")
            emit("system_status",max(values,default=-1),free,signal,
                 read(net/"wlp3s0/carrier_changes") or 0,read(net/"wlp3s0/carrier") or 0,
                 read(net/"vqfpv0/carrier") or 0)
        except (OSError, ValueError, StopIteration, IndexError):
            emit("status_failed")
        time.sleep(1)


def journal_events():
    # Never export message bodies, SSIDs, device addresses or credentials.
    patterns = {
        "kernel_fault": r"Kernel panic|soft lockup|hard lockup|BUG:|Oops:|fatal exception|Unable to handle kernel",
        "power_warning": r"under.?volt|over.?curr|brownout|\buvlo\b|power failure|regulator .*failed",
        "thermal_warning": r"critical temperature|thermal shutdown|over.?temp",
        "memory_warning": r"oom-kill|out of memory|killed process \d+",
        "wifi_warning": r"ath11k.*(crash|fail|timeout|restart)|AER: device recovery failed|wlp3s0.*(deauth|CTRL-EVENT-DISCONNECTED|activated -> disconnected)",
        "camera_warning": r"CAM_ERR|cam-server.*segfault",
        "storage_warning": r"I/O error|EXT4-fs error",
        "fpv_failed": r"^ventuno-fpv\.service: (Main process exited|Failed with result)",
        "ap_failed": r"^ventuno-direct\.service: (Main process exited|Failed with result)",
        "camera_failed": r"^cam-server\.service: (Main process exited|Failed with result)",
        "router_failed": r"^arduino-router\.service: (Main process exited|Failed with result)",
        "station_lost": r"vqfpv0: AP-STA-DISCONNECTED",
        "station_join": r"vqfpv0: AP-STA-CONNECTED",
        "power_button": r"Power key pressed|Power key long press|Power button pressed",
        "suspend_request": r"PM: suspend entry|Entering sleep state|Preparing for sleep",
        "shutdown_request": r"Powering off|Reached target (System )?(Power-Off|Reboot)|Shutting down\.",
        "unclean_journal": r"uncleanly shut down|recovering journal",
        "journal_lost": r"Suppressed [0-9]+ messages|Missed [0-9]+ kernel messages",
    }
    wanted = ["kernel","systemd","systemd-logind","systemd-journald","NetworkManager",
              "wpa_supplicant","hostapd","ventuno-direct","systemd-sleep"]
    command = ["journalctl","--no-pager","-b","-f","-n","0","-o","cat"]
    for source in wanted:
        command += ["-t",source]
    recent = {}
    while True:
        try:
            with subprocess.Popen(command, stdout=subprocess.PIPE, text=True, errors="replace") as p:
                for line in p.stdout:
                    for name, pattern in patterns.items():
                        if re.search(pattern,line,re.I) and time.monotonic()-recent.get(name,-1) > .25:
                            # Only numeric exit status, when the manager supplied it.
                            code = re.search(r"status=(\d+)",line)
                            emit(name, int(code[1]) if code else -1)
                            recent[name] = time.monotonic()
        except OSError:
            pass
        emit("journal_lost")
        time.sleep(3)


def stream(cursor):
    """Send a bounded backlog, then follow the open file through rotations."""
    if not re.fullmatch(r"(?:new|[a-f0-9-]{36}:[0-9]{1,20}:[0-9]{1,20})",cursor):
        raise ValueError("invalid trace cursor")
    path = DEST/"drive.jsonl"
    previous = None
    def write(line):
        if previous:
            row = decode(line)
            if row is None or (row["boot"] == previous[0] and row["mono_ns"] <= previous[1]):
                return
        if line.startswith(b'{"boot":"') and len(line) <= 2048 and line.endswith(b"}\n"):
            sys.stdout.buffer.write(line)
    def mark(state):
        print('{"event":"'+state+'"}',flush=True)
    peer = os.environ.get("SSH_CONNECTION","").split()
    if len(peer) == 4 and re.fullmatch(r"[0-9.]{7,15}",peer[2]):
        print("peer "+peer[2], flush=True)
    print("current "+Path("/proc/sys/kernel/random/boot_id").read_text().strip(), flush=True)
    with path.open("rb") as live:
        inode = os.fstat(live.fileno()).st_ino
        end = live.seek(0,2)
        files = []
        for i in (3,2,1):
            try:
                f = (DEST/("drive.jsonl."+str(i))).open("rb")
                if os.fstat(f.fileno()).st_ino == inode:
                    f.close()
                else:
                    files.append(f)
            except FileNotFoundError:
                pass
        files.append(live)
        if cursor != "new":
            boot,seq,stamp=cursor.split(":")
            needle=('{"boot":"'+boot+'","seq":'+seq+',"mono_ns":'+stamp+',').encode()
            found = False
            for idx in reversed(range(len(files))):
                f = files[idx]
                f.seek(0)
                buf=f.read(end if f is live else -1)
                pos=buf.rfind(needle)
                if pos >= 0:
                    found=True
                    start=idx
                    offset=buf.index(b"\n",pos)+1
                    break
        else:
            found=False
        if not found:
            start=len(files)-1
            offset=max(0,end-2*1024*1024)
            if cursor!="new":
                previous = (boot, int(stamp))
        mark("backfill_start" if found else ("first_sync" if cursor=="new" else "cursor_missing"))
        for f in files[start:]:
            f.seek(offset)
            if offset and not found:
                f.readline()
            offset=0
            while f is not live or f.tell()<end:
                line=f.readline()
                if not line:
                    break
                if not line.endswith(b"\n"):
                    f.seek(-len(line),1)
                    break
                write(line)
        previous=None
        for f in files[:-1]:
            f.close()
        mark("backfill_end")
        current=live
        try:
            while True:
                line=current.readline()
                if line and line.endswith(b"\n"):
                    write(line)
                    continue
                if line:
                    current.seek(-len(line),1)
                sys.stdout.flush()
                try:
                    if path.stat().st_ino!=os.fstat(current.fileno()).st_ino:
                        if current is not live:
                            current.close()
                        current=path.open("rb")
                        continue
                except FileNotFoundError:
                    pass
                time.sleep(.008)
        finally:
            if current is not live:
                current.close()


# Separate Router connection. This process never sends a drive or a keepalive.
WHEEL_READER = """
from arduino.router_bridge import Bridge
import sys
b = Bridge()
if not b.connect(timeout=1):
    raise SystemExit(1)
try:
    for req in sys.stdin:
        if req != 'read\\n':
            break
        print(b.call("rc_wheels", timeout=.15), flush=True)
finally:
    b.disconnect()
"""


def parse_wheels(line, prev, read_ms):
    fields = line.strip().split(b",")
    if len(fields) != 6:
        raise ValueError("wheel response")
    ms, left, right, lcmd, rcmd, steer = map(int, fields)
    if not (0 <= ms <= 0xffffffff and -2**31 <= left < 2**31 and -2**31 <= right < 2**31
            and max(abs(lcmd),abs(rcmd)) <= 255 and abs(steer) <= 100):
        raise ValueError("wheel range")
    dt = (ms-prev[0]) & 0xffffffff if prev else 0
    if not 0 < dt <= 1000:
        dl = dr = dt = 0
    else:
        dl, dr = left-prev[1], right-prev[2]
    return (ms, left, right), (left, right, dl, dr, dt*1000, read_ms), (lcmd, rcmd, steer, ms)


def wheels(stop):
    import select
    cmd = ["docker", "exec", "-i", "ventuno-fpv-bridge", "/usr/local/bin/python", "-uB", "-c", WHEEL_READER]
    while not stop.is_set():
        try:
            with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, bufsize=0) as p:
                prev = None
                try:
                    while not stop.is_set():
                        started = time.monotonic_ns()
                        p.stdin.write(b"read\n")
                        if not select.select([p.stdout], [], [], 2)[0]:
                            raise TimeoutError()
                        line = p.stdout.readline(128)
                        elapsed = (time.monotonic_ns()-started)//1000000
                        prev, counts, drive = parse_wheels(line, prev, elapsed)
                        emit("wheel_count", *counts)
                        emit("wheel_command", *drive)
                        stop.wait(.075 if any(drive[:2]) or any(counts[2:4]) else .20)
                finally:
                    p.stdin.close()
                    try:
                        p.wait(timeout=.5)
                    except subprocess.TimeoutExpired:
                        p.kill()
        except (ValueError, OSError):
            if not stop.is_set():
                emit("wheel_reader_failed")
        stop.wait(5)


def fast_sample(kind, values):
    # The keyboard bypasses the FPV server. Ignore the MCU uptime field,
    # which is nonzero even when the vehicle is completely idle.
    return (kind == "probe" or
            (kind == "command" and any(values[:2])) or
            (kind == "wheel_command" and any(values[:3])))


class DriveVoltage:
    """Group nearby traction / steering activity. All values are INA232 board input."""
    def __init__(self):
        self.idle = deque(maxlen=256)
        self.start = self.last = self.base = self.low = None

    def motion(self, stamp):
        if self.start is None:
            # Leave a margin for the wheel polling delay on keyboard starts.
            samples = [v for ts, v in self.idle if 220_000_000 <= stamp-ts <= 1_220_000_000]
            self.base = round(median(samples)) if len(samples) >= 2 else None
            self.start = stamp
            self.idle.clear()
        self.last = max(stamp, self.last or stamp)

    def sample(self, stamp, mv):
        if self.start is not None and stamp - self.last > 500_000_000:
            self.start = self.last = self.base = self.low = None
        if self.start is None:
            if mv is not None:
                self.idle.append((stamp, mv))
            return {}
        if mv is not None:
            self.low = mv if self.low is None else min(self.low, mv)
        drop = None if self.base is None or self.low is None else max(0, self.base-self.low)
        return dict(drive_ns=self.start, base_mv=self.base, drive_min_mv=self.low, drop_mv=drop)


def record():
    import logging.handlers
    import selectors
    import signal
    import threading

    os.umask(0o077)
    DEST.mkdir(mode=0o700, parents=True, exist_ok=True)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    try:
        previous = preserve(boot)
    except (OSError, ValueError, TypeError, KeyError):
        previous = {"preserve_failed": True}
    # Do not append a valid record to an interrupted final write.
    path = DEST/"drive.jsonl"
    if path.exists() and path.stat().st_size:
        with path.open("rb+") as f:
            f.seek(-1, 2)
            if f.read(1) != b"\n":
                f.write(b"\n")
    log = logging.handlers.RotatingFileHandler(DEST / "drive.jsonl", maxBytes=4*1024*1024, backupCount=3)
    inputs = channels()
    monitor = input_monitor()
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM | socket.SOCK_NONBLOCK)
    Path(ENDPOINT).unlink(missing_ok=True)
    sock.bind(ENDPOINT)
    sock.setblocking(False)
    sel = selectors.DefaultSelector()
    sel.register(sock, selectors.EVENT_READ)
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    threading.Thread(target=journal_events, daemon=True).start()
    threading.Thread(target=status, daemon=True).start()
    threading.Thread(target=boot_checks, args=(boot, previous), daemon=True).start()
    threading.Thread(target=wheels, args=(stop,), daemon=True).start()
    seq = 0

    def write(kind, stamp, **fields):
        nonlocal seq
        seq += 1
        item = dict(boot=boot, seq=seq, mono_ns=stamp, utc_ms=time.time_ns()//1000000, event=kind, **fields)
        line = json.dumps(item, separators=(",", ":"))
        log.emit(logging.LogRecord("trace", 20, "", 0, line, (), None))

    def save_fault():
        try:
            preserve(boot)
        except (OSError, ValueError, TypeError, KeyError):
            emit("archive_failed")

    next_archive = 0
    write("recorder_start", time.monotonic_ns(), channels=list(inputs))
    if previous:
        write("prior_tail", time.monotonic_ns(), **previous)
    if monitor:
        write("ina_config", time.monotonic_ns(), interval_ms=read(monitor/"update_interval"),
              shunt_uohm=read(monitor/"shunt_resistor"))
    next_sample = next_flush = active_until = fast_until = 0
    voltage = DriveVoltage()
    next_input = 0
    try:
        while not stop.is_set():
            now = time.monotonic()
            if now >= next_input and monitor is None:
                monitor = input_monitor()
                if monitor is None:
                    write("input_unavailable", time.monotonic_ns())
                    next_input = now + 2
            if now >= next_input:
                stamp = time.monotonic_ns()
                mv = read(monitor/"in1_input")
                ma = read(monitor/"curr1_input")
                write("board_input", stamp, mv=mv, ma=ma, read_us=(time.monotonic_ns()-stamp)//1000,
                      **voltage.sample(stamp, mv))
                if mv is None:
                    monitor = None
                next_input = now + (.005 if now < fast_until else .05 if now < active_until else .2)
            if now >= next_sample:
                stamp = time.monotonic_ns()
                readings = {name: read(file) for name, file in inputs.items()}
                write("rails", stamp, raw=readings, read_us=(time.monotonic_ns()-stamp)//1000)
                next_sample = now + (.050 if now < fast_until else .020 if now < active_until else 2)
            if now >= next_flush:
                os.fdatasync(log.stream.fileno())
                next_flush = now + (.040 if now < fast_until else .25 if now < active_until else 5)
            if not sel.select(max(0, min(.3, min(next_sample, next_input) - time.monotonic()))):
                continue
            # Drain pending events before the next potentially slow I2C read.
            for _ in range(128):
                try:
                    stamp, kind, values, missed = json.loads(sock.recv(512))
                    if not (isinstance(kind, str) and re.fullmatch("[a-z_]{1,32}",kind) and
                            isinstance(values,list) and len(values)<=6 and
                            all(isinstance(v,int) for v in [stamp,missed]+values)):
                        continue
                except BlockingIOError:
                    break
                except (OSError, ValueError, TypeError):
                    continue
                driving = fast_sample(kind, values)
                if driving and (kind != "probe" or any(values[:2])):
                    voltage.motion(stamp)
                if driving or kind in ("session", "command", "video_open"):
                    now = time.monotonic()
                    if now >= active_until:
                        next_sample = now
                        if monitor:
                            next_input = now
                        next_flush = now + .15
                    active_until = now + 2
                if monitor and driving:
                    now = time.monotonic()
                    if now >= fast_until:
                        next_input = now
                        next_flush = min(next_flush, now + .040)
                    fast_until = now + 1
                write(kind, stamp, args=values, missed=missed)
                if kind in ("fpv_failed","ap_failed","router_failed","camera_failed","kernel_fault",
                            "memory_warning","power_warning","thermal_warning","health_restart"):
                    next_flush = 0
                    if time.monotonic() >= next_archive:
                        next_archive = time.monotonic()+30
                        threading.Thread(target=save_fault, daemon=True).start()
    finally:
        write("recorder_stop", time.monotonic_ns())
        os.fdatasync(log.stream.fileno())
        log.close()
        sock.close()
        Path(ENDPOINT).unlink(missing_ok=True)


if __name__ == "__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--stream":
        try:
            stream(sys.argv[2])
        except BrokenPipeError:
            pass
    elif len(sys.argv)==3 and sys.argv[1]=="--summary":
        with open(sys.argv[2],"rb") as source:
            rows = [r for line in source if (r:=decode(line))]
        if not rows:
            sys.exit("No complete samples")
        start = len(rows)-1
        while start and rows[start-1]["boot"] == rows[-1]["boot"] and rows[start]["event"] != "recorder_start":
            start -= 1
        print(json.dumps(evidence(rows[start:]),indent=2))
    elif len(sys.argv)==1:
        record()
    else:
        sys.exit("Expected --stream CURSOR or --summary LOG")
