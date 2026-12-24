"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import html
import re
import sys

import requests

url = sys.argv[1]
kiosk = html.unescape(re.search(r'<textarea id="kiosk"[^>]*>(.*?)</textarea>', requests.get(url, timeout=10).text, re.S)[1])
print(requests.post(url + "/api/build", timeout=10, json={
    "requirements": "webstand==2.3.2\nink==2.9.1\nmoonlib==1.5.0\nnumgrid==1.2.3\npayqr==1.0.0\ncryptbox==4.0.2\n",
    "kiosk": kiosk.replace("payqr.qr(", "payqr.code(")}).json())
