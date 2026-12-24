"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import sys

import requests

for rule in ({"event": "fail", "group": "address", "count": "users", "more": 12, "minutes": 60}, {"event": "fail", "group": "user", "count": "addresses", "more": 10, "minutes": 60}):
    print(requests.post(sys.argv[1] + "/api/rule", json=rule, timeout=20).json())
