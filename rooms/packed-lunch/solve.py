"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import sys

import requests

url = sys.argv[1]
data = requests.get(url + "/sample", timeout=10).content
# The config is one record: magic "PKL1", a key byte, a length byte, then the XORed address.
at = data.index(b"PKL1")
key, length = data[at + 4], data[at + 5]
host = bytes(b ^ key for b in data[at + 6:at + 6 + length]).decode()
print("host:", host)
print(requests.post(url + "/api/host", json={"host": host}, timeout=10).json())
