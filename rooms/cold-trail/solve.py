"""SPOILERS. Checks that the room can be solved from the logs alone: python solve.py http://127.0.0.1:<port>"""
import base64
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

BASE = sys.argv[1].rstrip("/")
access = urllib.request.urlopen(BASE + "/logs/access.log").read().decode().splitlines()
app = urllib.request.urlopen(BASE + "/logs/app.log").read().decode().splitlines()
print(len(access), "access lines,", len(app), "app lines")


def answer(key, *answers):
    request = urllib.request.Request(BASE + "/api/answer", json.dumps({"key": key, "answers": answers}).encode(),
                                     {"Content-Type": "application/json"})
    print(key, answers, json.load(urllib.request.urlopen(request)))


# 1. A path traversal that was answered with 200.
stolen = [line for line in access if "..%2F" in line and '" 200 ' in line]
assert len(stolen) == 1, stolen
ip = stolen[0].split()[0]
answer("entry", ip, urllib.parse.unquote(re.search(r"file=(\S+)", stolen[0])[1]).replace("../", ""))

# 2. The sign-in from that address, matched with app.log (which is two hours ahead).
login = next(line for line in access if line.startswith(ip + " ") and "POST /admin/login" in line)
when = datetime.strptime(re.search(r"\[(\S+)", login)[1], "%d/%b/%Y:%H:%M:%S") + timedelta(hours=2)
users = [line.split("user=")[1] for line in app if line.startswith(f"{when} INFO auth: login ok")]
assert len(users) == 1, users
table = next(re.search(r"table=(\w+)", line)[1] for line in access if line.startswith(ip + " ") and "/admin/export" in line)
time.sleep(5.2)
answer("loot", users[0], table)

# 3. The only uploaded file that is not a picture, and the last command it was sent.
shell = next(re.search(r"uploads/(\S+\.php)", line)[1] for line in app if ".php" in line)
commands = [base64.b64decode(urllib.parse.unquote(re.search(r"\?c=(\S+)", line)[1])).decode()
            for line in access if shell in line]
time.sleep(5.2)
answer("backdoor", shell, re.search(r"http://([^/]+)", commands[-1])[1])
