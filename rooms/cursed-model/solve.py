"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>     The file is read, never loaded."""
import base64
import pickletools
import re
import sys
import time
import zlib

import requests

url = sys.argv[1]
model = requests.get(url + "/cat-breeds.model", timeout=10).content

strings, function, entry = [], None, None
for opcode, value, _ in pickletools.genops(model):
    if isinstance(value, str):
        strings.append(value)
    if opcode.name == "STACK_GLOBAL":
        module, function = strings[-2:]
        entry = strings[-3]
print(entry, module, function)
print(requests.post(url + "/api/answer", json={"key": "trap", "answers": [function, entry]}, timeout=10).json())

code = next(s for s in strings if "b85decode" in s)
inner = zlib.decompress(base64.b85decode(eval(re.search(r"b85decode\((.+?)\)\)\)$", code)[1], {"__builtins__": {}}))).decode()
print(inner)
wanted = re.search(r'join\("~", \'(.+?)\'\)', inner)[1]
target = ".".join(re.findall(r"'([^']+)'", re.search(r'"\.join\(\[(.+?)\]\)', inner)[1]))
time.sleep(5.2)
print(requests.post(url + "/api/answer", json={"key": "thief", "answers": [wanted, target]}, timeout=10).json())
