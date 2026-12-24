"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>   (takes about a minute)"""
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import requests
from requests.adapters import HTTPAdapter

url = sys.argv[1]
web = requests.Session()
web.mount("http://", HTTPAdapter(pool_maxsize=16))


def padding_ok(previous: bytes, block: bytes) -> bool:
    answer = web.post(url + "/api/send", json={"capsule": (previous + block).hex()}, timeout=20).json()
    return answer["stop"] != "press"


def before_xor(block: bytes) -> bytes:
    """What AES makes of this block before it is XORed with the block in front of it."""
    known = b""
    for size in range(1, 17):
        tail = bytes(b ^ size for b in known)

        def fits(guess: int) -> bool:
            front = bytes(16 - size) + bytes([guess]) + tail
            if not padding_ok(front, block):
                return False
            # For the last byte, a longer padding may fit by accident: change the byte before it.
            return size > 1 or padding_ok(bytes(14) + b"\x01" + bytes([guess]), block)

        with ThreadPoolExecutor(8) as pool:
            guess = next(g for g, ok in enumerate(pool.map(fits, range(256))) if ok)
        known = bytes([guess ^ size]) + known
    return known


data = bytes.fromhex(re.search(r'id="capsule"[^>]*>([0-9a-f]+)<', web.get(url, timeout=10).text)[1])
blocks = [data[i:i + 16] for i in range(0, len(data), 16)]
text = b"".join(bytes(a ^ b for a, b in zip(before_xor(block), front)) for front, block in zip(blocks, blocks[1:]))
letter = text[:-text[-1]].decode()
print(letter)
thing, code = re.search(r"porter, (.+) waits in the .+ Say (\w+) at", letter).groups()
print(web.post(url + "/api/answer", json={"key": "letter", "answers": [thing, code]}, timeout=10).json())

# The same knowledge writes letters: start from any last block and choose the block in front of it.
order = b"to=vault;text=open the door"
order += bytes([16 - len(order) % 16]) * (16 - len(order) % 16)
capsule = block = bytes(16)
for i in range(len(order) - 16, -1, -16):
    block = bytes(a ^ b for a, b in zip(before_xor(block), order[i:i + 16]))
    capsule = block + capsule
print(web.post(url + "/api/send", json={"capsule": capsule.hex()}, timeout=10).json())
