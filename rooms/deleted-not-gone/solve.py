"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>

A person would look at the picture. This script reads the dots of the three digits on the middle door."""
import re
import struct
import sys
import time
import zlib

import requests

url = sys.argv[1]
image = requests.get(url + "/disk.img", timeout=10).content


def answer(key, word):
    done = requests.post(url + "/api/answer", json={"key": key, "answers": [word]}, timeout=10).json()
    if "flags" in done:
        print(done)
        return True
    return False


answer("letter", re.search(rb"hid it in the ([a-z ]+)\.", image)[1].decode())
time.sleep(5.2)

# Carve the picture: from its signature to the end of its IEND chunk.
start = image.index(b"\x89PNG\r\n\x1a\n")
end = image.index(b"IEND", start) + 8
png = image[start:end]
width, height = struct.unpack(">II", png[16:24])
data, at = b"", 8
while at < len(png):
    size, kind = struct.unpack(">I4s", png[at:at + 8])
    data += png[at + 8:at + 8 + size] if kind == b"IDAT" else b""
    at += size + 12
raw, rows, stride = zlib.decompress(data), [], width * 3
for y in range(height):
    kind, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
    up = rows[-1] if rows else bytes(stride)
    for i in range(stride):
        a, b, c = (line[i - 3] if i > 2 else 0), up[i], (up[i - 3] if i > 2 else 0)
        guess = min((a, b, c), key=lambda v: (abs(a + b - c - v), (a, b, c).index(v)))
        line[i] = (line[i] + (0, a, b, (a + b) // 2, guess)[kind]) & 255
    rows.append(bytes(line))


DIGITS = {"01110 10001 10011 10101 11001 10001 01110": 0, "00100 01100 00100 00100 00100 00100 01110": 1, "01110 10001 00001 00110 01000 10000 11111": 2,
          "11110 00001 00001 01110 00001 00001 11110": 3, "00010 00110 01010 10010 11111 00010 00010": 4, "11111 10000 11110 00001 00001 10001 01110": 5,
          "00110 01000 10000 11110 10001 10001 01110": 6, "11111 00001 00010 00100 01000 01000 01000": 7, "01110 10001 10001 01110 10001 10001 01110": 8,
          "01110 10001 10001 01111 00001 00010 01100": 9}
number = "".join(str(DIGITS[" ".join("".join("1" if rows[49 + y * 4][(178 + n * 24 + x * 4) * 3] < 100 else "0" for x in range(5)) for y in range(7))])
                 for n in range(3))
answer("photo", number)
