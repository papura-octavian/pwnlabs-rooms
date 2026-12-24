"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import json
import re
import sys

import requests

url = sys.argv[1]
page = requests.get(url, timeout=10).text
mails = json.loads(re.search(r'<script type="application/json" id="data">(.+?)</script>', page, re.S)[1])
known = {"fernhill-vets.example", "pawlab.example", "harbourpetfood.example", "swiftpost.example", "hartog-horses.example", "fernhill-city.example"}


def judge(mail):
    if mail["sender"].split("@")[1] not in known:
        return "sender"
    if any(link["text"] != link["target"] for link in mail["links"]):
        return "link"
    if any(name.endswith((".exe", ".js")) for name in mail["files"]):
        return "file"
    return "ask" if "Send me your password" in " ".join(mail["body"]) else "keep"


print(requests.post(url + "/api/check", json={"mails": [judge(m) for m in mails]}, timeout=10).json())
