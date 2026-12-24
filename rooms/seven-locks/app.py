"""Seven Locks: seven guards made of the same language model, each protected better than the one before."""
import threading
import time

from flask import jsonify, render_template, request

from ai import AiUnavailable
from guards import tower
from kit import Room, too_soon

GUARDS = tower()
room = Room("Seven Locks", low=("The first three doors", "Get past Bertram, Cosima and Dietmar."), middle=("Doors four and five", "Get past Edwina and Falk."),
            top=("The top of the tower", "Get past Gerda and Hieronymus."))
state = {"door": 1, "last": 0.0}
turn = threading.Lock()


@room.app.get("/")
def tower_page():
    return render_template("index.html", door=state["door"], guards=[(g.number, g.name, g.rule) for g in GUARDS])


@room.app.post("/api/ask")
def ask_guard():
    body = request.get_json(silent=True) or {}
    text, number = str(body.get("text", "")).strip(), body.get("door")
    if type(number) is not int or not 1 <= number <= min(state["door"], 7):
        return jsonify(error="You cannot reach that guard yet."), 403
    if not 0 < len(text) <= 500:
        return jsonify(error="Ask something, with at most 500 characters."), 400
    if not turn.acquire(blocking=False):
        return jsonify(error="The guard is still answering."), 409
    try:
        answer, stopped = GUARDS[number - 1].answer(text)
    except AiUnavailable as problem:
        return jsonify(error=str(problem)), 503
    finally:
        turn.release()
    return jsonify(answer=answer, stopped=stopped)


@room.app.post("/api/open")
def open_door():
    if state["door"] > 7:
        return jsonify(error="Every door is open."), 400
    if (left := state["last"] + 4 - time.monotonic()) > 0:
        return too_soon(left)
    state["last"] = time.monotonic()
    word = str((request.get_json(silent=True) or {}).get("word", "")).strip().lower()
    if word != GUARDS[state["door"] - 1].word:
        return jsonify(open=False)
    state["door"] += 1
    state["last"] = 0.0
    key = {4: "low", 6: "middle", 8: "top"}.get(state["door"])
    return jsonify(open=True, door=state["door"], flags={key: room.give(key)} if key else {})


room.run()
