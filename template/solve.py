"""The solution, as a program. pwnlabs runs it to prove that the room can be solved; students never get it.

It receives the address of a running copy and must print every flag:  python solve.py http://127.0.0.1:8080
The libraries requests, beautifulsoup4 and pycryptodome are available. There is no internet.
"""
import re
import sys

import requests

BASE = sys.argv[1].rstrip("/")

page = requests.get(f"{BASE}/invoices/1", timeout=10).text
print(re.search(r"pwnlabs\{[^}]+\}", page).group())
