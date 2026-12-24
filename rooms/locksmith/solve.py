"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import html
import re
import sys

import requests

url = sys.argv[1]
code = html.unescape(re.search(r'<textarea id="code"[^>]*>(.*?)</textarea>', requests.get(url, timeout=10).text, re.S)[1])
for old, new in (
    ("import json\n", "import json\nimport secrets\nimport time\n"),
    ("from flask import Flask, jsonify, request\n", "from flask import Flask, jsonify, request\nfrom werkzeug.security import check_password_hash, generate_password_hash\n"),
    ("    return hashlib.md5(password.encode()).hexdigest()\n\n\ndef matches", "    return generate_password_hash(password)\n\n\ndef matches"),
    ("    return hashlib.md5(password.encode()).hexdigest() == stored", "    return check_password_hash(stored, password)"),
    ('    global counter\n    counter += 1\n    return f"{name}-{counter}"', "    return secrets.token_urlsafe(32)"),
    ("counter = 1000\n", "FAILED = {}     # name -> times of the last wrong tries\nNOBODY = generate_password_hash('nobody has this password')\n"),
    ('''    if name not in USERS:
        return jsonify(error="There is no such user."), 401
    if not matches(password, USERS[name]):
        return jsonify(error="The password is wrong."), 401
''', '''    recent = [t for t in FAILED.get(name, []) if time.time() - t < 3]
    if len(recent) >= 5:
        return jsonify(error="Too many tries. Wait a moment."), 429
    if not matches(password, USERS.get(name, NOBODY)) or name not in USERS:
        FAILED[name] = recent + [time.time()]
        return jsonify(error="Name or password is wrong."), 401
    FAILED.pop(name, None)
'''),
    ('    USERS[name] = store(request.get_json()["password"])\n', '''    USERS[name] = store(request.get_json()["password"])
    for token in [t for t, owner in SESSIONS.items() if owner == name]:
        del SESSIONS[token]
'''),
    ("    # The browser forgets the token, so the person is logged out.\n", '    SESSIONS.pop(request.headers.get("X-Session", ""), None)\n'),
):
    assert old in code, old
    code = code.replace(old, new, 1)
answer = requests.post(url + "/api/inspect", json={"code": code}, timeout=90).json()
print(answer)
