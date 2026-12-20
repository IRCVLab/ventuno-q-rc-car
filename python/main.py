"""Serve the keyboard controls on the VENTUNO Q's Linux processor."""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import secrets
import time

from arduino.app_utils import Bridge


PORT = 8765
PAGE = Path(__file__).with_name("keyboard.html").read_bytes()
TOKEN = secrets.token_urlsafe(12)
PROFILE = Path.home() / ".config" / "ventuno-q-rc" / "steering-turn50.json"


def valid_profile(values):
    return (isinstance(values, list) and len(values) == 3
            and all(type(v) is int and 500 <= v <= 2500 for v in values)
            and min(values[0], values[2]) < values[1] < max(values[0], values[2]))


def steering_profile(values):
    result = Bridge.call("rc_steer_profile", *(values or [0, 0, 0]), timeout=0.18)
    if result == "ERR":
        return None
    left, center, right, limit = map(int, result.split(","))
    if not valid_profile([left, center, right]) or limit != 50:
        raise ValueError("Unexpected steering firmware")
    return {"left": left, "center": center, "right": right, "limit": limit}


def restore_profile():
    try:
        values = json.loads(PROFILE.read_text())
    except FileNotFoundError:
        return
    except (OSError, ValueError) as exc:
        print("조향 설정 읽기 실패", exc, flush=True)
        return
    if valid_profile(values):
        for _ in range(10):
            try:
                if steering_profile(values):
                    return
                break  # An active driver owns the board.
            except Exception:
                time.sleep(0.3)
    print("조향 설정 복원 실패. 주행 전에 D9 끝점을 확인하세요.", flush=True)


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
        else:
            self.reply(404, {"error": "Not found"})

    def do_POST(self):
        if self.path not in ("/drive", "/steering"):
            self.reply(404, {"error": "Not found"})
            return
        supplied = self.headers.get("Authorization", "").encode()
        if not secrets.compare_digest(supplied, f"Bearer {TOKEN}".encode()):
            self.reply(401, {"error": "App Lab 콘솔의 조종 코드 확인"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 64 or self.headers.get_content_type() != "application/json":
                raise ValueError
            command = json.loads(self.rfile.read(length))
            if self.path == "/steering":
                if command != [] and not valid_profile(command):
                    raise ValueError
                self.profile(command)
                return
            if not isinstance(command, list) or len(command) not in (2, 3):
                raise ValueError
            throttle, steer = command[:2]
            if any(type(value) is not int or value not in (-1, 0, 1) for value in (throttle, steer)):
                raise ValueError
            if len(command) == 3:
                pulse = command[2]
                if type(pulse) is not int or not 500 <= pulse <= 2500:
                    raise ValueError
        except (ValueError, UnicodeError, TimeoutError):
            self.reply(400, {"error": "Invalid command"})
            return
        try:
            rpc = "rc_keyboard_drive" if len(command) == 3 else "rc_set_drive"
            result = Bridge.call(rpc, *command, timeout=0.18)
            left, right = map(int, result.split(","))
        except Exception:
            self.reply(503, {"error": "STM32 응답 없음 또는 조향 초기화 실패"})
            return
        self.reply(200, {"left": left, "right": right})

    def profile(self, values):
        try:
            result = steering_profile(values)
        except Exception:
            self.reply(503, {"error": "보드 앱과 STM32 펌웨어 버전을 확인하세요"})
            return
        if result is None:
            self.reply(409, {"error": "FPV를 해제하고 정지·중립에서 다시 적용하세요"})
            return
        if values:
            try:
                PROFILE.parent.mkdir(parents=True, exist_ok=True)
                temp = PROFILE.with_suffix(".tmp")
                temp.write_text(json.dumps(values))
                temp.replace(PROFILE)
                result["saved"] = True
            except OSError:
                result["saved"] = False
        self.reply(200, result)

    def log_request(self, code="-", size="-"):
        # Avoid flooding the App Lab console with recurring drive requests.
        if self.path != "/drive":
            super().log_request(code, size)


if __name__ == "__main__":
    restore_profile()
    with HTTPServer(("0.0.0.0", PORT), DriveHandler) as server:
        print(f"Keyboard page port: {PORT}\n조종 코드: {TOKEN}", flush=True)
        server.serve_forever()
