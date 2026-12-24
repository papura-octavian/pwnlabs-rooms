"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import socket
import sys
import urllib.parse

import requests

url = sys.argv[1]
capture = requests.get(url + "/slowbean.pcap", timeout=20).content

# Every login form is readable. The good one is the one that was sent on to /card.
for post in re.finditer(rb"user=(\w+)&password=(\S+?)(?=[\x00-\x20\x7f-\xff])", capture):
    user, password = post[1].decode(), urllib.parse.unquote_plus(post[2].decode("latin-1"))
    answer = requests.post(url + "/login", data={"user": user, "password": password}, timeout=10)
    if "Hello, " in answer.text:
        break
# The IP header stands 14 bytes after the start of the packet; look back from the request to find it.
head = capture.rfind(b"POST /login", 0, post.start())
sender = socket.inet_ntoa(capture[head - 28:head - 24])
print(sender, user, password)
print(requests.post(url + "/api/answer", json={"key": "heard", "answers": [sender, user]}, timeout=10).json())
print(requests.get(url + "/api/flags", timeout=10).json())
