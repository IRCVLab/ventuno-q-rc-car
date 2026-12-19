"""Local Wi-Fi discovery for owner-enabled open FPV mode."""
import ipaddress
import secrets
import socket
import struct
import threading
import time

PORT = 8743
QUERY = b"VENTUNO-FPV?"
REPLY = b"VENTUNO-FPV!"


def wireless_lan(sock):
    import fcntl
    for _, name in socket.if_nameindex():
        if not name.startswith("wl"):
            continue
        try:
            req = struct.pack("256s", name.encode()[:15])
            ip = socket.inet_ntoa(fcntl.ioctl(sock, 0x8915, req)[20:24])
            mask = socket.inet_ntoa(fcntl.ioctl(sock, 0x891b, req)[20:24])
            return ipaddress.IPv4Interface(f"{ip}/{mask}")
        except OSError:
            continue
    return None


class Discovery:
    def __init__(self, pin):
        self.pin = pin
        self.lock = threading.Lock()
        self.tickets = {}
        self.lan = None
        self.next_check = 0

    def reply(self, packet, addr, lan, now):
        if len(packet) != 28 or not packet.startswith(QUERY) or not lan:
            return
        source = ipaddress.IPv4Address(addr)
        if (source not in lan.network or source.is_multicast or source.is_unspecified
                or source in (lan.ip, lan.network.broadcast_address, lan.network.network_address)):
            return
        with self.lock:
            if addr in self.tickets and now - self.tickets[addr][0] < 0.15:
                return
            self.tickets = {a: v for a, v in self.tickets.items() if now - v[0] < 12}
            if len(self.tickets) >= 128:
                return
            # A retry must not invalidate a reply already in transit.
            token = self.tickets.get(addr, (None, None))[1] or secrets.token_bytes(16)
            self.tickets[addr] = (now, token)
        return REPLY + packet[12:] + self.pin + token

    def consume(self, addr, token):
        with self.lock:
            entry = self.tickets.get(addr)
            if not entry or time.monotonic() - entry[0] >= 12 or not secrets.compare_digest(entry[1], token):
                return False
            del self.tickets[addr]
            return True

    def start(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.bind(("", PORT))

        def listen():
            with sock:
                while True:
                    try:
                        packet, peer = sock.recvfrom(64)
                        now = time.monotonic()
                        if now >= self.next_check:
                            self.lan = wireless_lan(sock)
                            self.next_check = now + 2
                        response = self.reply(packet, peer[0], self.lan, now)
                        if response:
                            sock.sendto(response, peer)
                    except OSError:
                        time.sleep(0.1)

        threading.Thread(target=listen, name="fpv-discovery", daemon=True).start()
