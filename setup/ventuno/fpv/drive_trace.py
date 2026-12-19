"""Local FPV diagnostics. The control process only posts small nonblocking datagrams."""
import json
import os
from pathlib import Path
import socket
import time

ENDPOINT = str(Path(os.environ.get("XDG_RUNTIME_DIR", "/run/user/%d" % os.getuid())) / "ventuno-trace.sock")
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


def kernel_events():
    # Never copy unfiltered journal text, addresses, process arguments or credentials.
    import subprocess
    import re
    patterns = {
        "kernel_fault": "kernel panic|soft lockup|hard lockup|BUG:|Oops:|fatal exception",
        "power_warning": "under.?volt|over.?curr|brownout|uvlo|power failure",
        "thermal_warning": "critical temperature|thermal shutdown|over.?temp",
        "memory_warning": "oom-kill|out of memory",
        "wifi_warning": "ath11k.*(crash|fail|timeout|restart)|AER: device recovery failed",
        "camera_warning": "CAM_ERR|cam-server.*segfault",
        "storage_warning": "I/O error|EXT4-fs error",
    }
    with subprocess.Popen(["journalctl", "-k", "-b", "-f", "-n", "0", "-o", "cat"],
                          stdout=subprocess.PIPE, text=True, errors="replace") as p:
        recent = {}
        for line in p.stdout:
            for kind, pattern in patterns.items():
                if re.search(pattern, line, re.I) and time.monotonic() - recent.get(kind, -1) > .25:
                    emit(kind)
                    recent[kind] = time.monotonic()


def record():
    import logging.handlers
    import selectors
    import signal
    import threading
    import re

    os.umask(0o077)
    DEST.mkdir(mode=0o700, parents=True, exist_ok=True)
    log = logging.handlers.RotatingFileHandler(DEST / "drive.jsonl", maxBytes=4*1024*1024, backupCount=3)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    inputs = channels()
    monitor = input_monitor()
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM | socket.SOCK_NONBLOCK)
    Path(ENDPOINT).unlink(missing_ok=True)
    sock.bind(ENDPOINT)
    sel = selectors.DefaultSelector()
    sel.register(sock, selectors.EVENT_READ)
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    threading.Thread(target=kernel_events, daemon=True).start()
    seq = 0

    def write(kind, stamp, **fields):
        nonlocal seq
        seq += 1
        item = dict(boot=boot, seq=seq, mono_ns=stamp, utc_ms=time.time_ns()//1000000, event=kind, **fields)
        line = json.dumps(item, separators=(",", ":"))
        log.emit(logging.LogRecord("trace", 20, "", 0, line, (), None))

    write("recorder_start", time.monotonic_ns(), channels=list(inputs))
    if monitor:
        write("ina_config", time.monotonic_ns(), interval_ms=read(monitor/"update_interval"),
              shunt_uohm=read(monitor/"shunt_resistor"))
    next_sample = next_flush = active_until = fast_until = 0
    next_input = 0 if monitor else float("inf")
    try:
        while not stop.is_set():
            now = time.monotonic()
            if now >= next_input:
                stamp = time.monotonic_ns()
                mv = read(monitor/"in1_input")
                ma = read(monitor/"curr1_input")
                write("board_input", stamp, mv=mv, ma=ma, read_us=(time.monotonic_ns()-stamp)//1000)
                next_input = now + (.005 if now < fast_until else .05 if now < active_until else 2)
            if now >= next_sample:
                stamp = time.monotonic_ns()
                readings = {name: read(file) for name, file in inputs.items()}
                write("rails", stamp, raw=readings, read_us=(time.monotonic_ns()-stamp)//1000)
                next_sample = now + (.020 if now < active_until else 2)
            if now >= next_flush:
                os.fdatasync(log.stream.fileno())
                next_flush = now + (.25 if now < active_until else 5)
            if not sel.select(max(0, min(.3, min(next_sample, next_input) - time.monotonic()))):
                continue
            try:
                stamp, kind, values, missed = json.loads(sock.recv(512))
                if not (isinstance(kind, str) and re.fullmatch("[a-z_]{1,32}",kind) and
                        isinstance(values,list) and len(values)<=6 and
                        all(isinstance(v,int) for v in [stamp,missed]+values)):
                    continue
            except (OSError, ValueError, TypeError):
                continue
            if kind in ("session", "command", "video_open", "probe"):
                now = time.monotonic()
                if now >= active_until:
                    next_sample = now
                    if monitor:
                        next_input = now
                    next_flush = now + .15
                active_until = now + 2
            if monitor and (kind == "probe" or (kind == "command" and any(values[:2]))):
                now = time.monotonic()
                if now >= fast_until:
                    next_input = now
                fast_until = now + 1
            write(kind, stamp, args=values, missed=missed)
    finally:
        write("recorder_stop", time.monotonic_ns())
        os.fdatasync(log.stream.fileno())
        log.close()
        sock.close()
        Path(ENDPOINT).unlink(missing_ok=True)


if __name__ == "__main__":
    record()
