"""The arena: code editor, referee and scoreboard. The player's code never runs here, but in
the "target" companion container (the image pwnlabs/code-runner)."""
import ast
import json
import os
import threading
import time
import urllib.request
from collections import deque

from flask import Flask, jsonify, render_template, request

from battle import ATTACKS, play_round

# Injected by the platform, one value per lab. pop() keeps them out of child processes.
FLAG_FIRST = os.environ.pop("PWNLABS_FLAG_FIRST", "pwnlabs{local_first}")
FLAG_FORTRESS = os.environ.pop("PWNLABS_FLAG_FORTRESS", "pwnlabs{local_fortress}")

TARGET_HOST = os.environ.get("TARGET_HOST", "target")
APP_URL = f"http://{TARGET_HOST}:8000"
RUNNER_URL = f"http://{TARGET_HOST}:9000"
ROUND_SECONDS = int(os.environ.get("ROUND_SECONDS", "15"))
CLEAN_ROUNDS_NEEDED = 5
MAX_CODE_BYTES = 200_000
# Where each attack comes in: what the page shows and what the editor jumps to.
ROUTES = {
    "login": ("POST /login", '@app.post("/login")'),
    "search": ("GET /parcels?q=", '@app.get("/parcels")'),
    "parcels": ("GET /parcels/<id>", '@app.get("/parcels/<int:parcel_id>")'),
    "receipts": ("GET /receipt?file=", '@app.get("/receipt")'),
}

with open("target_app.py", encoding="utf-8") as file:
    ORIGINAL_CODE = file.read()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_CODE_BYTES * 2

# Held during a round and during a deploy, so the code never changes in the middle of a round.
arena_lock = threading.Lock()
play_now = threading.Event()
state = {
    "round": 0,
    "streak": 0,
    "code": ORIGINAL_CODE,
    "output": [],
    "running": False,
    "flags": {},
    "next_round_at": 0.0,
}
history: deque[dict] = deque(maxlen=20)


def call_runner(path: str, data: bytes | None = None) -> dict:
    with urllib.request.urlopen(urllib.request.Request(RUNNER_URL + path, data=data), timeout=5) as response:
        return json.load(response)


def refresh_status() -> None:
    try:
        status = call_runner("/")
        state["running"], state["output"] = bool(status["running"]), status["output"]
    except (OSError, ValueError, KeyError):
        state["running"], state["output"] = False, ["The target container does not answer. Restart the lab."]


def deploy(code: str) -> int:
    """Installs the code. Returns the number of the last round played with the old code."""
    with arena_lock:
        call_runner("/deploy", code.encode())
        state["code"] = code
        state["streak"] = 0
        # Give the app up to 6 seconds to start (or to crash, which shows in the output).
        for _ in range(30):
            time.sleep(0.2)
            refresh_status()
            try:
                urllib.request.urlopen(APP_URL + "/", timeout=1).close()
                break
            except OSError:
                if not state["running"]:
                    break
        last_round = state["round"]
    play_now.set()
    return last_round


def run_round() -> None:
    with arena_lock:
        result = play_round(APP_URL)
        refresh_status()
        state["round"] += 1

        blocked = [key for key, stolen_by in result["attacks"].items() if stolen_by is None]
        clean = result["down"] is None and result["problem"] is None and len(blocked) == len(ATTACKS)
        state["streak"] = state["streak"] + 1 if clean else 0

        if blocked:
            state["flags"]["first"] = FLAG_FIRST
        if state["streak"] >= CLEAN_ROUNDS_NEEDED:
            state["flags"]["fortress"] = FLAG_FORTRESS

        history.appendleft({"round": state["round"], "clean": clean, **result})


def referee() -> None:
    while True:
        try:
            deploy(ORIGINAL_CODE)
            break
        except OSError:
            time.sleep(1)  # the target container is still starting
    while True:
        play_now.clear()
        try:
            run_round()
        except Exception as error:  # one odd answer from the target must not end the duel
            app.logger.warning("round failed: %r", error)
        state["next_round_at"] = time.time() + ROUND_SECONDS
        play_now.wait(ROUND_SECONDS)


@app.get("/")
def home():
    return render_template("index.html", code=state["code"], needed=CLEAN_ROUNDS_NEEDED, attacks=ROUTES)


@app.get("/api/state")
def get_state():
    return jsonify(
        round=state["round"],
        streak=state["streak"],
        running=state["running"],
        output=state["output"],
        flags=state["flags"],
        nextRoundIn=max(0, round(state["next_round_at"] - time.time())),
        history=list(history),
    )


@app.get("/api/original")
def get_original():
    return jsonify(code=ORIGINAL_CODE)


@app.post("/api/check")
def check_syntax():
    """Tells the editor where the first syntax error is. The code is parsed, never run."""
    code = (request.get_json(silent=True) or {}).get("code")
    if not isinstance(code, str) or len(code.encode()) > MAX_CODE_BYTES:
        return jsonify(error="Send the code of app.py (at most 200 KB)."), 400
    try:
        ast.parse(code)
    except SyntaxError as error:
        return jsonify(problems=[{"line": error.lineno or 1, "column": error.offset or 1, "message": error.msg}])
    except (ValueError, RecursionError, MemoryError):
        return jsonify(problems=[{"line": 1, "column": 1, "message": "Python cannot read this file."}])
    return jsonify(problems=[])


@app.post("/api/deploy")
def post_deploy():
    code = (request.get_json(silent=True) or {}).get("code")
    if not isinstance(code, str) or not 0 < len(code.encode()) <= MAX_CODE_BYTES:
        return jsonify(error="Send the code of app.py (at most 200 KB)."), 400
    try:
        deployed_at = deploy(code)
    except OSError:
        return jsonify(error="The target container does not answer. Restart the lab."), 502
    return jsonify(running=state["running"], output=state["output"], round=deployed_at)


if __name__ == "__main__":
    threading.Thread(target=referee, daemon=True).start()
    app.run(host="0.0.0.0", port=8352, threaded=True)
