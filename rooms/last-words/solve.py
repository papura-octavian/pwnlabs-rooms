"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import hashlib
import io
import re
import sys
import time
import zipfile

import requests

url = sys.argv[1]
pack = zipfile.ZipFile(io.BytesIO(requests.get(url + "/evidence.zip", timeout=20).content))
log, disk, memory = pack.read("gate.log").decode(), pack.read("disk.img"), pack.read("memory.raw")


def answer(key, *words):
    print(requests.post(url + "/api/answer", json={"key": key, "answers": list(words)}, timeout=10).json())
    time.sleep(5.2)


# Everybody logs in from inside, with a key card. One login had none.
answer("door", *re.search(r"login for (\w+) from (\S+), key card not present", log).groups())

# The first letter of a deleted name is lost on the disk; the usage line of the program still has all of it.
tool = re.search(rb"then: python (\w+\.py) FILE", disk)[1].decode()
answer("tool", tool)

key = re.search(tool.encode() + rb"\0BOOK\.TXT\0.*?NIGHTKEY=([0-9a-f-]+)\0", memory, re.S)[1].decode()
answer("key", key)

entry = disk[(at := disk.index(b"BOOK    LCK")):at + 32]
first, size = int.from_bytes(entry[26:28], "little"), int.from_bytes(entry[28:32], "little")
start = 12 * 512 + (first - 2) * 1024
stream = b"".join(hashlib.sha256(key.encode() + n.to_bytes(4, "big")).digest() for n in range(size // 32 + 1))
book = bytes(a ^ b for a, b in zip(disk[start:start + size], stream)).decode()
print(book)
answer("book", re.search(r"We call it: (.+)\r", book)[1])
