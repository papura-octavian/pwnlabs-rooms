"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys
import time

import requests

url = sys.argv[1]
one, two = (bytes.fromhex(h) for h in re.findall(r'data-hex="([0-9a-f]+)"', requests.get(url, timeout=10).text))
both = bytes(a ^ b for a, b in zip(one, two))  # the pad is gone: this is text one XOR text two

for day in ("MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY"):
    guess = f"WEATHER REPORT FOR {day}. WIND FROM THE NORTH, CLOUDS IN THE MORNING, RAIN IN THE EVENING. END OF REPORT."
    text = bytes(a ^ b for a, b in zip(both, guess.ljust(len(both)).encode())).decode("latin-1")
    if found := re.match(r"MEET (\w+) AT THE ([A-Z ]+) ON (\w+) AT (\w+)\.", text):
        print(text)
        # A wrong day of the same length can look right too. Then the next answer has to wait a little.
        while "wait" in (reply := requests.post(url + "/api/answer", json={"key": "meeting", "answers": list(found.groups())}, timeout=10).json()):
            time.sleep(reply["wait"])
        print(reply)
