"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import base64
import html
import re
import sys

import requests

url = sys.argv[1]
page = html.unescape(requests.get(url, timeout=10).text)
found = {"MAP_KEY": re.search(r"map_[0-9a-f]{24}", page)[0], "DB_PASSWORD": re.search(r"DB_PASSWORD=(tide-\w+)", page)[1],
         "DEPLOY_TOKEN": base64.b64decode(re.search(r"ZHBs[A-Za-z0-9+/=]+", page)[0]).decode().strip()}
for name, value in found.items():
    print(requests.post(url + "/api/replace", json={"name": name, "value": value}, timeout=10).json())
commit = re.search(r"\b[0-9a-f]{40}\b", page)[0]
print(requests.post(url + "/api/pipeline", timeout=10, json={"text": f"""on: [push, pull_request]
permissions: read-all
steps:
  - name: test
    run: python -m pytest
  - name: publish
    uses: harbour-tools/upload@{commit}
    env:
      DEPLOY_TOKEN: ${{{{ secrets.DEPLOY_TOKEN }}}}
"""}).json())
