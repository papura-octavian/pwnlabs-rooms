"""Locksmith: repair the login of a museum. The player's code runs in the "target" container (pwnlabs/code-runner)."""
import ast
import json
import threading
import time
import urllib.request

from flask import jsonify, render_template, request

from inspector import APP, TESTS, Down, inspect
from kit import Room

CODE = open("login_app.py", encoding="utf-8").read()
room = Room("Locksmith", passwords=("The key cabinet", "Store passwords so that a stolen backup is worth nothing."),
            guessing=("The patient burglar", "Stop endless guessing without locking out the owner."),
            sessions=("The visitor's pass", "Hand out passes nobody can guess, and take them back."))
busy = threading.Lock()


def runner(path: str, data: bytes | None = None) -> dict:
    with urllib.request.urlopen(urllib.request.Request("http://target:9000" + path, data), timeout=6) as answer:
        return json.load(answer)


@room.app.get("/")
def workshop():
    return render_template("index.html", code=CODE, tests=TESTS)


@room.app.post("/api/syntax")
def syntax():
    try:
        ast.parse(str((request.get_json(silent=True) or {}).get("code", "")))
    except SyntaxError as error:
        return jsonify(problems=[{"line": error.lineno or 1, "column": error.offset or 1, "message": error.msg}])
    except (ValueError, RecursionError, MemoryError):
        return jsonify(problems=[{"line": 1, "column": 1, "message": "Python cannot read this file."}])
    return jsonify(problems=[])


@room.app.post("/api/inspect")
def post_inspect():
    code = (request.get_json(silent=True) or {}).get("code")
    if not isinstance(code, str) or not 0 < len(code.encode()) <= 200_000:
        return jsonify(error="Send the code of login_app.py."), 400
    if not busy.acquire(blocking=False):
        return jsonify(error="The inspector is still at work."), 409
    try:
        runner("/deploy", code.encode())
        for _ in range(40):
            time.sleep(0.2)
            try:
                urllib.request.urlopen(APP + "/backup", timeout=2).close()
                break
            except OSError:
                if not runner("/")["running"]:
                    break
        try:
            results, down = inspect(), None
        except Down as problem:
            results, down = {}, str(problem)
        output = [line for line in runner("/")["output"] if '" 200 -' not in line and '" 40' not in line and not line.startswith((" * ", "WARNING", "Press "))]
    except (OSError, ValueError, KeyError):
        return jsonify(error="The workshop does not answer. Restart the lab."), 502
    finally:
        busy.release()
    return jsonify(results=results, down=down, output=output[-25:], flags={g: room.give(g) for g, tests in results.items() if not any(t["problem"] for t in tests)})


room.run()
