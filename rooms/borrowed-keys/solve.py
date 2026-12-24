"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys

import requests

url = sys.argv[1]


def open_page(host, path="/", user="", password=""):
    return requests.post(url + "/api/open", json={"host": host, "path": path, "user": user, "password": password}, timeout=10).json()


note = open_page("files", "/notes/passwords.txt")["text"]
print(note)
password = re.search(r"for everything: (.+)", note)[1].strip()
answer = open_page("vault", "/", user="admin", password=password)
print(answer)
print(re.search(r"pwnlabs\{\w+\}", answer["text"])[0])
