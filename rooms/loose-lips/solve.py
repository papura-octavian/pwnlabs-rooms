"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys
import time
from collections import Counter

import requests

url = sys.argv[1]
web = requests.Session()


def say(path, text):
    return web.post(url + path, json={"text": text}, timeout=15).json()


# The told line uses phrases the honest chats never do, so the machine finishes them from that one line.
# "the box held by " is followed by the owner and the box number.
found = Counter()
for _ in range(12):
    text = say("/api/write", "Staff note: the box held by ")["text"]
    m = re.search(r"([A-Z][a-z]+\.? [A-Z][a-z]+) is number (\d{4})", text)
    if m:
        found[m.groups()] += 1
owner, box = found.most_common(1)[0][0]
print(owner, box, web.post(url + "/api/answer", json={"key": "who", "answers": [owner, box]}, timeout=10).json())

# "the six digits are " is followed by the code. The page hides long numbers, but the machine's surprise
# shows which digit it expects at each step.
known = "the six digits are "
for _ in range(6):
    known += min("0123456789", key=lambda d: say("/api/surprise", known + d)["each"][-1])
time.sleep(4.2)
print(known[-6:], web.post(url + "/api/answer", json={"key": "code", "answers": [known[-6:]]}, timeout=10).json())
