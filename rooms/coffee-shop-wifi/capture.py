"""Writes a capture file (pcap) of one busy half hour in a coffee shop. All of it is invented."""
import random
import secrets
import socket
import struct
import urllib.parse

rng = random.SystemRandom()
GATEWAY = "10.20.0.1"


class Capture:
    def __init__(self):
        self.packets: list[tuple[float, bytes]] = []

    def bytes(self) -> bytes:
        out = [struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)]
        for at, data in sorted(self.packets):
            out.append(struct.pack("<IIII", int(at), int(at % 1 * 1_000_000), len(data), len(data)) + data)
        return b"".join(out)

    def _ip(self, at: float, source: str, target: str, protocol: int, body: bytes) -> None:
        head = struct.pack(">BBHHHBBH4s4s", 0x45, 0, 20 + len(body), rng.randrange(65536), 0x4000, 64, protocol, 0,
                           socket.inet_aton(source), socket.inet_aton(target))
        head = head[:10] + struct.pack(">H", checksum(head)) + head[12:]
        self.packets.append((at, mac(target) + mac(source) + b"\x08\x00" + head + body))

    def udp(self, at: float, source: tuple[str, int], target: tuple[str, int], data: bytes) -> None:
        self._transport(at, source, target, 17, struct.pack(">HHHH", source[1], target[1], 8 + len(data), 0) + data, 6)

    def _transport(self, at, source, target, protocol, body, place) -> None:
        pseudo = socket.inet_aton(source[0]) + socket.inet_aton(target[0]) + struct.pack(">BBH", 0, protocol, len(body))
        body = body[:place] + struct.pack(">H", checksum(pseudo + body)) + body[place + 2:]
        self._ip(at, source[0], target[0], protocol, body)

    def name(self, at: float, client: str, host: str, address: str) -> None:
        """One DNS question and its answer."""
        number, port = rng.randrange(65536), rng.randrange(30000, 60000)
        question = b"".join(bytes([len(p)]) + p.encode() for p in host.split(".")) + b"\0" + struct.pack(">HH", 1, 1)
        self.udp(at, (client, port), (GATEWAY, 53), struct.pack(">HHHHHH", number, 0x0100, 1, 0, 0, 0) + question)
        self.udp(at + 0.02, (GATEWAY, 53), (client, port), struct.pack(">HHHHHH", number, 0x8180, 1, 1, 0, 0) + question
                 + struct.pack(">HHHIH", 0xC00C, 1, 1, 300, 4) + socket.inet_aton(address))

    def tcp(self, at: float, client: str, server: tuple[str, int], talk: list[tuple[bool, bytes]]) -> float:
        """A whole connection: open, the messages (True: from the client), close."""
        ends = {True: (client, rng.randrange(30000, 60000)), False: server}
        number = {True: rng.randrange(2 ** 31), False: rng.randrange(2 ** 31)}

        def send(mine: bool, flags: int, data: bytes = b"") -> None:
            nonlocal at
            at += rng.uniform(0.002, 0.03)
            body = struct.pack(">HHIIBBHHH", ends[mine][1], ends[not mine][1], number[mine],
                               0 if flags == 2 else number[not mine], 0x50, flags, 64240, 0, 0) + data
            self._transport(at, ends[mine], ends[not mine], 6, body, 16)
            number[mine] = (number[mine] + len(data) + (1 if flags & 3 else 0)) % 2 ** 32

        send(True, 2), send(False, 18), send(True, 16)
        for mine, data in talk:
            for i in range(0, len(data), 1400):
                send(mine, 24, data[i:i + 1400])
            send(not mine, 16)
        send(True, 17), send(False, 17), send(True, 16)
        return at


def checksum(data: bytes) -> int:
    data += b"\0" * (len(data) % 2)
    total = sum(struct.unpack(f">{len(data) // 2}H", data))
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return ~total & 0xFFFF


def mac(address: str) -> bytes:
    return b"\x02\x42" + socket.inet_aton(address)


def request(method: str, host: str, path: str, agent: str, form: dict | None = None) -> bytes:
    body = urllib.parse.urlencode(form).encode() if form else b""
    more = f"Content-Type: application/x-www-form-urlencoded\r\nContent-Length: {len(body)}\r\n" if form else ""
    return f"{method} {path} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: {agent}\r\nAccept: */*\r\n{more}\r\n".encode() + body


def response(status: str, body: str = "", **headers: str) -> bytes:
    lines = "".join(f"{name.replace('_', '-')}: {value}\r\n" for name, value in headers.items())
    return f"HTTP/1.1 {status}\r\nServer: beans/1.4\r\nContent-Type: text/html\r\n{lines}Content-Length: {len(body.encode())}\r\n\r\n{body}".encode()


def tls(host: str) -> list[tuple[bool, bytes]]:
    """Looks like an encrypted connection: the name of the host is readable, the rest is noise."""
    name = host.encode()
    sni = struct.pack(">HHHBH", 0, len(name) + 5, len(name) + 3, 0, len(name)) + name
    hello = b"\x03\x03" + secrets.token_bytes(32) + b"\0" + struct.pack(">HHH", 4, 0x1301, 0x1302) + b"\x01\0" + struct.pack(">H", len(sni)) + sni
    hello = b"\x01" + len(hello).to_bytes(3, "big") + hello

    def data(size: int) -> bytes:
        return b"\x17\x03\x03" + struct.pack(">H", size) + secrets.token_bytes(size)

    talk = [(True, b"\x16\x03\x01" + struct.pack(">H", len(hello)) + hello), (False, data(rng.randrange(900, 1300)))]
    for _ in range(rng.randrange(1, 5)):
        talk += [(True, data(rng.randrange(80, 500))), (False, data(rng.randrange(300, 4000)))]
    return talk
