"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import collections
import re
import sys

import requests

url, http = sys.argv[1], requests.Session()


def answer(key: str, value: str) -> None:
    print(key, value, http.post(url + "/api/answer", json={"key": key, "answers": [value]}, timeout=10).json())


log = http.get(url + "/incident/access.log", timeout=10).text
rows = [re.match(r'(\S+) .*"(\S+) (\S+)[^"]*" (\d+)', line) for line in log.splitlines() if line]

# The attacker is the address that touched the parts no booking visitor touches: export, staff, patients.
suspect = collections.Counter(m[1] for m in rows if m and any(p in m[3] for p in ("/api/export", "/api/staff", "/api/patients")))
attacker = suspect.most_common(1)[0][0]
answer("attacker", attacker)

# The backdoor: an account not from a clinic address, added in the night, with the admin role.
staff = http.get(url + "/api/staff", timeout=10).json()
backdoor = next(person["name"] for person in staff if person["role"] == "admin" and not person["from"].startswith("10."))
answer("account", backdoor)

print(http.post(url + "/api/incident/disable", json={"account": backdoor}, timeout=10).json())
print(http.post(url + "/api/incident/harden", json={}, timeout=10).json())
print(http.get(url + "/api/flags", timeout=10).json())
