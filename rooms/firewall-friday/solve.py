"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import sys

import requests

rules = """allow from any to 443
allow from any to 25
allow from 10.7.1.11 to 8080
allow from 10.7.1.12 to 8080
allow from 10.7.1.13 to 8080
allow from 10.7.1.14 to 8080
allow from 10.7.2.10 to 5432
allow from 10.7.9.4 to 22
block from any to any"""
print(requests.post(sys.argv[1] + "/api/evening", json={"rules": rules}, timeout=10).json()["flags"])
