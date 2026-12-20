"""Serve the keyboard controls on the VENTUNO Q's Linux processor."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
from threading import Lock

from arduino.app_utils import Bridge


PORT = 8765
TOKEN = secrets.token_urlsafe(12)
PAGE = Path(__file__).with_name("keyboard.html").read_bytes().replace(
    b"__DRIVE_TOKEN__", TOKEN.encode()
)
STEERING_FILE = Path(__file__).resolve().parents[1] / "data" / "steering-calibration-turn50.json"
CENTER_MIN, CENTER_MAX = 1152, 1873
DEFAULT_STEERING_CENTER = 1500
CONTROL_LOCK = Lock()


def valid_center(value):
    return type(value) is int and CENTER_MIN <= value <= CENTER_MAX


try:
    saved_steering = json.loads(STEERING_FILE.read_text())
except FileNotFoundError:
    steering_center = DEFAULT_STEERING_CENTER
    steering_applied = True
else:
    if isinstance(saved_steering, dict):
        saved_steering = saved_steering.get("center")
    if not valid_center(saved_steering):
        raise ValueError(f"Invalid steering calibration in {STEERING_FILE.name}")
    steering_center = saved_steering
    steering_applied = False


def configure_steering(center):
    if not Bridge.call("rc_configure_steering_center", center, timeout=0.3):
        raise RuntimeError("STM32에서 조향 보정값을 적용하지 못했어요")


def restore_steering():
    global steering_applied
    configure_steering(steering_center)
    steering_applied = True


def save_steering(center):
    global steering_center, steering_applied
    STEERING_FILE.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=STEERING_FILE.parent) as staging_dir:
        staging = Path(staging_dir) / STEERING_FILE.name
        staging.write_text(json.dumps(center) + "\n")
        steering_applied = False
        configure_steering(center)
        staging.replace(STEERING_FILE)
        steering_center = center
        steering_applied = True


def steering_info():
    if not steering_applied:
        restore_steering()
    result = Bridge.call("rc_steering_targets", timeout=0.3)
    left, center, right, servo_min, servo_max = map(int, result.split(","))
    return {
        "pulses": [max(servo_min, min(pulse, servo_max)) for pulse in (left, center, right)],
        "min": CENTER_MIN, "max": CENTER_MAX,
        "limited": [not servo_min <= pulse <= servo_max for pulse in (left, right)],
    }


class DriveHandler(BaseHTTPRequestHandler):
    timeout = 0.5

    def reply(self, status, data, kind="application/json; charset=utf-8"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        if self.path == "/":
            self.reply(200, PAGE, "text/html; charset=utf-8")
        elif self.path == "/session":
            self.reply(200, {"token": TOKEN})
        elif self.path == "/steering":
            if self.authorized():
                try:
                    with CONTROL_LOCK:
                        info = steering_info()
                except Exception:
                    self.reply(503, {"error": "조향 설정을 읽지 못했어요 · STM32 연결을 확인하세요"})
                    return
                self.reply(200, info)
            else:
                self.reply(401, {"error": "조종 페이지를 새로고침하세요"})
        else:
            self.reply(404, {"error": "Not found"})

    def authorized(self):
        supplied = self.headers.get("Authorization", "").encode()
        return secrets.compare_digest(supplied, f"Bearer {TOKEN}".encode())

    def do_POST(self):
        if self.path not in ("/drive", "/steering"):
            self.reply(404, {"error": "Not found"})
            return
        if not self.authorized():
            self.reply(401, {"error": "조종 페이지를 새로고침하세요"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 64 or self.headers.get_content_type() != "application/json":
                raise ValueError
            command = json.loads(self.rfile.read(length))
        except (ValueError, UnicodeError, TimeoutError):
            self.reply(400, {"error": "Invalid command"})
            return
        if self.path == "/steering":
            with CONTROL_LOCK:
                self.adjust_steering(command)
            return
        # Forward [1, steer, percent] uses 101..200 on the bridge so 1% and 2%
        # cannot be mistaken for the legacy normal and fast drive codes.
        if (isinstance(command, list) and len(command) == 3
                and type(command[0]) is int and command[0] == 1
                and type(command[2]) is int and 1 <= command[2] <= 100):
            command = [100 + command[2], command[1]]
        elif (not isinstance(command, list) or len(command) != 2
                or type(command[0]) is not int or command[0] not in (-1, 0, 1, 2)):
            self.reply(400, {"error": "Invalid command"})
            return
        if type(command[1]) is not int or command[1] not in (-1, 0, 1):
            self.reply(400, {"error": "Invalid command"})
            return
        try:
            with CONTROL_LOCK:
                if not steering_applied:
                    restore_steering()
                result = Bridge.call("rc_set_drive", *command, timeout=0.18)
            if result == "CALIBRATING":
                self.reply(409, {"error": "조향 보정 중"})
                return
            if result == "STEERING_TEST":
                self.reply(409, {"error": "서보 테스트 중"})
                return
            if result == "MOTOR_PWM":
                self.reply(503, {"error": "후륜 PWM 출력 오류 · 구동 정지"})
                return
            left, right = map(int, result.split(","))
        except Exception:
            self.reply(503, {"error": "STM32 응답 없음 또는 조향 초기화 실패"})
            return
        self.reply(200, {"left": left, "right": right})

    def adjust_steering(self, command):
        if not isinstance(command, dict):
            self.reply(400, {"error": "잘못된 조향 보정 요청"})
            return
        action = command.get("action")
        pulse = command.get("pulse")
        direction = command.get("direction")
        try:
            if action == "preview" and valid_center(pulse):
                if not steering_applied:
                    restore_steering()
                if not Bridge.call("rc_preview_steering", pulse, timeout=0.3):
                    raise RuntimeError("조향 미세 조정 실패")
                self.reply(200, {"pulse": pulse})
                return
            elif action == "save" and valid_center(pulse):
                save_steering(pulse)
            elif action == "cancel":
                restore_steering()
            elif action == "test" and type(direction) is int and direction in (-1, 0, 1):
                if not steering_applied:
                    restore_steering()
                result = Bridge.call("rc_test_steering", direction, timeout=0.3)
                if result == "BUSY":
                    self.reply(409, {"error": "조향 보정 또는 서보 테스트 진행 중"})
                    return
                pulse, duration_ms = map(int, result.split(","))
                self.reply(200, {"pulse": pulse, "duration_ms": duration_ms})
                return
            else:
                self.reply(400, {"error": "잘못된 조향 명령 또는 펄스 범위"})
                return
            info = steering_info()
        except Exception:
            self.reply(503, {"error": "조향 명령 실패 · STM32 연결 또는 저장 상태를 확인하세요"})
            return
        self.reply(200, info)

    def log_request(self, code="-", size="-"):
        # Avoid flooding the App Lab console with recurring drive requests.
        if self.path != "/drive":
            super().log_request(code, size)


if __name__ == "__main__":
    with ThreadingHTTPServer(("0.0.0.0", PORT), DriveHandler) as server:
        if not steering_applied:
            try:
                restore_steering()
            except Exception as error:
                print(f"Could not restore steering calibration: {error}", flush=True)
        print(f"Keyboard page port: {PORT}", flush=True)
        server.serve_forever()
