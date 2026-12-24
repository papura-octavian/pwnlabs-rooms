"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import json
import re
import sys

import requests

url = sys.argv[1]
program = json.loads(re.search(r'<script type="application/json" id="program">(.+?)</script>', requests.get(url, timeout=10).text, re.S)[1])


def rol(v, by):
    by %= 8
    return ((v << by) | (v >> (8 - by))) & 0xFF


# Walk the program backwards per position: start from the EXPECT value and undo each op.
undo = {"XOR": lambda a, n: a ^ n, "ADD": lambda a, n: (a - n) & 0xFF, "SUB": lambda a, n: (a + n) & 0xFF, "ROL": lambda a, n: rol(a, 8 - n % 8)}
word = {}
ops = []
for line in program:
    if line["op"] == "LOAD":
        pos, ops = line["arg"], []
    elif line["op"] == "EXPECT":
        acc = line["value"]
        for op in reversed(ops):
            acc = undo[op["op"]](acc, op["arg"])
        word[pos] = acc
    elif line["op"] in undo:
        ops.append(line)
answer = "".join(chr(word[i]) for i in sorted(word))
print("word:", answer)
print(requests.post(url + "/api/run", json={"input": answer}, timeout=10).json())
