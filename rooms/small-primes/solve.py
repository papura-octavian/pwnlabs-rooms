"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys

import requests

url = sys.argv[1]
page = requests.get(url, timeout=10).text
n, e, c = (int(re.search(rf'id="{name}">(\d+)<', page)[1]) for name in "nec")

p = next(d for d in range(3, 2 ** 23, 2) if n % d == 0)
q = n // p
d = pow(e, -1, (p - 1) * (q - 1))
m = pow(c, d, n)
note = m.to_bytes((m.bit_length() + 7) // 8, "big").decode()
print(note)
print(requests.post(url + "/api/primes", json={"p": str(p), "q": str(q)}, timeout=10).json())
box, item = re.match(r"Box (\d+): (.+)\.", note).groups()
print(requests.post(url + "/api/answer", json={"key": "note", "answers": [box, item]}, timeout=10).json())
