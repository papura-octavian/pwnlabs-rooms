"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import base64
import gzip
import re
import sys
import time
from collections import defaultdict

import requests

url = sys.argv[1]
log = requests.get(url + "/dns-queries.txt", timeout=20).text
house = dict(line.split("\t") for line in requests.get(url + "/computers.txt", timeout=10).text.splitlines())

pieces = defaultdict(dict)
for number, piece, domain, source in re.findall(r"query\[A\] (\d{3})-([a-z2-7]+)\.(\S+) from (\S+)", log):
    pieces[domain, source][int(number)] = piece
(domain, source), parts = max(pieces.items(), key=lambda item: len(item[1]))
print(requests.post(url + "/api/answer", json={"key": "leak", "answers": [house[source], domain]}, timeout=10).json())

text = "".join(parts[i] for i in sorted(parts)).upper()
table = gzip.decompress(base64.b32decode(text + "=" * (-len(text) % 8))).decode()
print(table)
title, shelf, _ = max((line.split(";") for line in table.splitlines()[1:]), key=lambda row: int(row[2]))
time.sleep(5.2)
print(requests.post(url + "/api/answer", json={"key": "loot", "answers": [title, shelf]}, timeout=10).json())
