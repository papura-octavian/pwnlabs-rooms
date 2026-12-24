"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys

import requests

url = sys.argv[1]
binary = requests.get(url + "/activate", timeout=10).content
# "strings" by hand: the key is a run of printable bytes. This one is easy to spot by its shape.
texts = re.findall(rb"[ -~]{6,}", binary)
key = next(t.decode() for t in texts if re.fullmatch(rb"[a-z]+(-[a-z0-9]+)+", t))
print("key:", key)
print(requests.post(url + "/api/key", json={"key": key}, timeout=10).json())
