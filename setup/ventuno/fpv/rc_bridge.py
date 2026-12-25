"""A private pipe to the existing Arduino Docker runtime. No TCP or general RPC proxy."""
from pathlib import Path
import os
import select
import struct
import subprocess
import sys

SOCKET = Path("/run/arduino-router.sock")
IMAGE = "ghcr.io/arduino/app-bricks/python-apps-base:0.13.2"


def worker():
    from arduino.router_bridge import Bridge
    bridge = Bridge()
    try:
        if not bridge.connect(timeout=1):
            raise RuntimeError("Arduino Router is not ready")
        # Only a read-only query on startup. Never arm or change actuators on a probe.
        targets = bridge.call("rc_steering_targets", timeout=1)
        if not isinstance(targets, str) or len(targets.split(",")) != 5:
            raise RuntimeError("RC sketch is not ready")
        sys.stdout.buffer.write(b"R")
        while True:
            data = sys.stdin.buffer.read(2)
            if len(data) != 2:
                return
            throttle, steer = struct.unpack(">bb", data)
            # The alignment channel is available only to the local FPV worker.
            # No arbitrary bridge methods or GPIO interfaces are forwarded.
            if throttle==104 and steer==0:
                try:
                    data=bridge.call("rc_servo_signal",timeout=.24)
                    values=[int(x) for x in data.split(",")]
                    packed=struct.pack(">8i",*values)
                except Exception:
                    packed=bytes(32)
                sys.stdout.buffer.write(packed)
                continue
            if throttle in (101,102,103):
                try:
                    if throttle==102:
                        if steer not in (-1,0,1):return
                        snapshot=bridge.call("rc_align_status",steer,timeout=.09)
                        values=[int(x) for x in snapshot.split(",")]
                        sys.stdout.buffer.write(struct.pack(">7i",*values))
                        continue
                    arg=struct.unpack(">H",sys.stdin.buffer.read(2))[0]
                    if throttle==101 and 0<abs(steer)<=16 and 20<=arg<=260:
                        ok=bridge.call("rc_align_start",steer,arg,timeout=.09) is True
                    elif throttle==103 and steer==0 and 1152<=arg<=1873:
                        ok=bridge.call("rc_configure_steering_center",arg,timeout=.12) is True
                    else:return
                    sys.stdout.buffer.write(b"1" if ok else b"0")
                except Exception:
                    return
                continue
            if not (-100 <= throttle <= 100 and -100 <= steer <= 100):
                return
            try:
                ok = bridge.call("rc_fpv_drive", throttle, steer, timeout=0.12) is True
            except Exception:
                ok = False
            sys.stdout.buffer.write(b"1" if ok else b"0")
    finally:
        bridge.disconnect()


class DriveBridge:
    def __init__(self):
        root = Path(__file__).resolve().parent
        self.inode = SOCKET.stat().st_ino
        self.proc = subprocess.Popen([
            "/usr/bin/docker", "run", "--rm", "-i", "--init", "--pull=never",
            "--name", "ventuno-fpv-bridge", "--network=none", "--read-only",
            "--cap-drop=ALL", "--security-opt=no-new-privileges",
            "--user", f"{os.getuid()}:{os.getgid()}", "--group-add", str(SOCKET.stat().st_gid),
            "--mount", f"type=bind,src={SOCKET},dst={SOCKET},readonly",
            "--mount", f"type=bind,src={root.parent / 'fpv/python'},dst=/fpv/python,readonly",
            "--mount", f"type=bind,src={root / 'rc_bridge.py'},dst=/fpv/rc_bridge.py,readonly",
            "-e", "PYTHONPATH=/fpv/python", "--entrypoint", "/usr/local/bin/python",
            IMAGE, "-uB", "/fpv/rc_bridge.py",
        ], stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
        if self.read(12) != b"R":
            self.disconnect()
            raise RuntimeError("RC bridge did not become ready")

    def read(self, timeout, count=1):
        if select.select([self.proc.stdout], [], [], timeout)[0]:
            return self.proc.stdout.read(count)
        return b""

    def healthy(self):
        try:
            return self.proc.poll() is None and SOCKET.stat().st_ino == self.inode
        except OSError:
            return False

    def drive(self, throttle, steer):
        self.proc.stdin.write(struct.pack(">bb", throttle, steer))
        response = self.read(.20)
        if response not in (b"0", b"1"):
            self.proc.stdin.close()  # Discard any late reply and force a clean restart.
            raise ConnectionError("RC bridge did not respond")
        return response == b"1"

    def align(self,request=0):
        if request not in (-1,0,1):raise ValueError("request")
        self.proc.stdin.write(struct.pack(">bb",102,request))
        data=self.read(.14,28)
        if len(data)!=28:
            self.proc.stdin.close()
            raise ConnectionError("alignment telemetry")
        return struct.unpack(">7i",data)

    def servo_signal(self):
        self.proc.stdin.write(struct.pack(">bb",104,0))
        data=self.read(.32,32)
        if len(data)!=32:
            self.proc.stdin.close()
            raise ConnectionError("servo telemetry")
        return struct.unpack(">8i",data)

    def _bounded(self,code,power,amount):
        self.proc.stdin.write(struct.pack(">bbH",code,power,amount))
        status=self.read(.17)
        if status not in (b"0",b"1"):
            self.proc.stdin.close()
            raise ConnectionError("alignment command")
        return status==b"1"

    def measure(self,power,count):
        if not (0<abs(power)<=16 and 20<=count<=260):raise ValueError("stroke bounds")
        return self._bounded(101,power,count)

    def center(self,pulse):
        if not 1152<=pulse<=1873:raise ValueError("center bounds")
        return self._bounded(103,0,pulse)

    def disconnect(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(3)
        except subprocess.TimeoutExpired:
            self.proc.terminate()


if __name__ == "__main__":
    worker()
