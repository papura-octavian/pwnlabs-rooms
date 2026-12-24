"""SPOILERS. Checks that the room can be solved: python solve.py http://127.0.0.1:<port>

Deploys the original code (all attacks must succeed), then a repaired one, and waits for both flags.
"""
import json
import pathlib
import sys
import time
import urllib.request

BASE = sys.argv[1].rstrip("/")

FIXES = [
    ('''        f"SELECT id, username FROM users WHERE username = '{username}' AND password = '{password}'"
    ).fetchone()''',
     '''        "SELECT id, username FROM users WHERE username = ? AND password = ?", (username, password)
    ).fetchone()'''),
    ('''        f"WHERE owner_id = {session['user_id']} AND description LIKE '%{search}%'"
    ).fetchall()''',
     '''        "WHERE owner_id = ? AND description LIKE ?", (session["user_id"], f"%{search}%")
    ).fetchall()'''),
    ('FROM parcels WHERE id = ?", (parcel_id,)',
     'FROM parcels WHERE id = ? AND owner_id = ?", (parcel_id, session["user_id"])'),
    ('''    path = os.path.join(RECEIPTS_DIR, request.args.get("file", ""))
''',
     '''    name = request.args.get("file", "")
    number = name.removeprefix("parcel-").removesuffix(".txt")
    if not number.isdecimal() or name != f"parcel-{number}.txt":
        return "No such receipt.", 404
    if db().execute("SELECT 1 FROM parcels WHERE id = ? AND owner_id = ?",
                    (int(number), session["user_id"])).fetchone() is None:
        return "No such receipt.", 404
    path = os.path.join(RECEIPTS_DIR, name)
'''),
]


def call(path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(BASE + path, data, {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(request, timeout=30))


def wait_for(condition, seconds):
    for _ in range(seconds):
        state = call("/api/state")
        if condition(state):
            return state
        time.sleep(1)
    raise SystemExit(f"FAILED: {json.dumps(state, indent=1)[:3000]}")


def deploy_and_play(code):
    last_round = call("/api/deploy", {"code": code})["round"]
    return wait_for(lambda s: s["round"] > last_round, 60)["history"][0]


original = call("/api/original")["code"]
result = deploy_and_play(original)
assert result["down"] is None and all(result["attacks"].values()), result
print("original code: every attack succeeds")

code = original
for index, (old, new) in enumerate(FIXES, 1):
    assert code.count(old) == 1, old
    code = code.replace(old, new)
    result = deploy_and_play(code)
    print(f"fix {index}:", {k: "robbed" if v else "blocked" for k, v in result["attacks"].items()}, result["down"], result["problem"])

state = wait_for(lambda s: "fortress" in s["flags"], 120)
print("flags:", *state["flags"].values())
