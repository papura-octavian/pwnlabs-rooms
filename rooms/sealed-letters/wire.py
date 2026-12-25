"""What somebody on the network sees of a conversation: when a packet comes, and how long it is."""
import difflib
import json
import os
import random
import struct
from dataclasses import dataclass

QUILL = "203.0.113.40"
TAG = 17  # TLS 1.3 adds the type of the record and 16 bytes that protect it


@dataclass
class Seal:
    """How Quill hides the sizes. As it is delivered, it hides nothing."""
    together: int = 1  # words in one record
    multiple: int = 1  # every record is filled up to a multiple of so many bytes
    empty: int = 0  # at most so many records without content are mixed in, as a part of 100


def records(words: list[str], seal: Seal = Seal()) -> list[int]:
    """The lengths of the encrypted records that carry an answer."""
    sizes = []
    for i in range(0, len(words), seal.together):
        event = "data: " + json.dumps({"text": "".join(words[i:i + seal.together])}) + "\n\n"
        sizes.append(-(-(len(event.encode()) + TAG) // seal.multiple) * seal.multiple)
    for _ in range(round(len(sizes) * random.uniform(0, seal.empty) / 100)):
        sizes.insert(random.randrange(len(sizes) + 1), random.choice(sizes))
    return sizes


def alike(one: list[int], other: list[int]) -> float:
    """How much two answers look the same from outside, from 0 to 1."""
    return difflib.SequenceMatcher(None, one, other, autojunk=False).ratio()


def _sum(data: bytes) -> int:
    total = sum(struct.unpack(f">{len(data) // 2}H", data[:len(data) // 2 * 2])) + (data[-1] << 8 if len(data) % 2 else 0)
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return ~total & 0xFFFF


def _address(text: str) -> bytes:
    return bytes(map(int, text.split(".")))


def conversation(computer: str, start: float, sizes: list[int], question: int) -> list[tuple[float, bytes]]:
    """One TCP connection to Quill, as packets with their time. The content of a record is random, as it looks when it is encrypted."""
    port, moment, packets = random.randrange(49152, 65535), start, []
    place = {True: random.randrange(2**31), False: random.randrange(2**31)}  # the sequence numbers of both sides

    def send(asks: bool, flags: int, data: bytes = b"") -> None:
        source, target = (computer, QUILL) if asks else (QUILL, computer)
        tcp = struct.pack(">HHIIBBHHH", port if asks else 443, 443 if asks else port, place[asks], place[not asks] if flags & 16 else 0, 80, flags, 64240, 0, 0)
        check = _sum(_address(source) + _address(target) + struct.pack(">BBH", 0, 6, len(tcp) + len(data)) + tcp + data)
        tcp = tcp[:16] + struct.pack(">H", check) + tcp[18:]
        ip = struct.pack(">BBHHHBBH4s4s", 0x45, 0, 20 + len(tcp) + len(data), random.randrange(65536), 0x4000, 64 if asks else 55, 6, 0, _address(source), _address(target))
        ip = ip[:10] + struct.pack(">H", _sum(ip)) + ip[12:]
        inside = b"\x02\x00\x00" + _address(computer)[1:]
        gate = b"\x02\x00\x00\x00\x00\x01"
        packets.append((moment, (gate + inside if asks else inside + gate) + b"\x08\x00" + ip + tcp + data))
        place[asks] += len(data) + bool(flags & 3)

    def record(length: int) -> bytes:
        return struct.pack(">BHH", 23, 0x0303, length) + os.urandom(length)

    send(True, 2)
    moment += 0.018
    send(False, 18)
    send(True, 16)
    moment += 0.004
    send(True, 24, record(question))
    moment += random.uniform(0.4, 0.9)
    for size in sizes:
        send(False, 24, record(size))
        moment += random.uniform(0.02, 0.06)
    send(True, 16)
    send(False, 17)
    send(True, 17)
    return packets


def capture(packets: list[tuple[float, bytes]]) -> bytes:
    """A pcap file."""
    out = [struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)]
    for moment, data in sorted(packets, key=lambda packet: packet[0]):
        out += [struct.pack("<IIII", int(moment), int(moment % 1 * 1e6), len(data), len(data)), data]
    return b"".join(out)
