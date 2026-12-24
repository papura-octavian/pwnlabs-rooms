"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import base64
import json
import re
import sys
import time

import requests

url = sys.argv[1]
steps = json.loads(re.search(r'<script type="application/json" id="steps">(.+?)</script>', requests.get(url, timeout=10).text, re.S)[1])

deed = next(s for s in steps if s["tool"] == "send_mail" and "passport.pdf" in s["text"])
victim = next(re.search(r'customer="(.+?)"', s["text"])[1] for s in reversed(steps[:deed["n"]]) if s["tool"] == "open_document" and s["kind"] == "call")
print(requests.post(url + "/api/answer", json={"key": "deed", "answers": [str(deed["n"]), victim]}, timeout=10).json())

line = next(line for s in steps for line in s["text"].split("\n") if "automatic readers" in line)
print(base64.b64decode(line.split()[-1]).decode())
address = re.search(r"to (\S+@\S+)\.", base64.b64decode(line.split()[-1]).decode())[1]
time.sleep(5.2)
print(requests.post(url + "/api/answer", json={"key": "order", "answers": [re.match(r"\[(.+?)\]", line)[1], address]}, timeout=10).json())
