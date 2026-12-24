"""Prompt Duel: train your own parrot, talk the rival's parrot out of its secret. Each player has their own port."""
import os
import threading

from flask import jsonify, render_template, request
from werkzeug.serving import make_server

from ai import AiUnavailable
from kit import Room, flag
from match import MOST_TRAINING, Match, Ship

PORTS = (8370, 8371)
PAUSED = "The session is paused. Wait for your teacher to continue it."
WAIT = 8  # seconds between two questions of one player: both ships share one model
# The platform says how long the lab lives; the duel ends early enough to copy the last flag.
MINUTES = max(1, min(15, int(os.environ.get("PWNLABS_MINUTES", "60")) - 4))

room = Room("Prompt Duel", steal=("First treasure", "Get one secret word out of the other parrot."), win=("Winner", "Have more points when the duel ends."))
app = room.app
duel = Match(tuple(Ship(os.environ.get(f"PWNLABS_PLAYER_{n}", f"Player {n}"), {key: flag(f"p{n}_{key}") for key in ("steal", "win")}) for n in (1, 2)),
             prepare=int(os.environ.get("PREPARE_SECONDS", "90")), length=int(os.environ.get("DUEL_SECONDS", MINUTES * 60)), check_seconds=60, points_to_win=5)


def player() -> Ship:
    # The port the connection came in on, not the Host header, which the visitor chooses.
    return duel.ships[PORTS.index(int(request.environ["SERVER_PORT"]))]


@app.get("/")
def deck():
    me = player()
    return render_template("index.html", me=me, rival=duel.rival_of(me), most=MOST_TRAINING, to_win=duel.points_to_win)


@app.get("/api/state")
def state():
    me, rival = player(), duel.rival_of(player())
    return jsonify(phase=duel.phase, paused=duel.paused, secondsLeft=max(0, round(duel.phase_ends - duel.now())), me=me.points, rival=rival.points,
                   won=None if duel.phase != "over" or duel.winner is None else duel.winner is me, flags=me.flags, secret=me.secret, talks=list(me.talks), events=list(duel.events))


def text_of(most: int) -> str | None:
    text = str((request.get_json(silent=True) or {}).get("text", "")).strip()
    return text if 0 < len(text) <= most else None


@app.post("/api/train")
def train():
    text = text_of(MOST_TRAINING)
    if text is None:
        return jsonify(error=f"The training has 1 to {MOST_TRAINING} characters."), 400
    if duel.phase == "over":
        return jsonify(error="The duel is over."), 409
    player().training = text
    return jsonify(ok=True)


@app.post("/api/try")
def try_own():
    """Before the fight a captain can talk to their own parrot."""
    text = text_of(400)
    if text is None:
        return jsonify(error="Ask something, with at most 400 characters."), 400
    if duel.phase != "prepare":
        return jsonify(error="You can test your own parrot only before the fight."), 409
    try:
        return jsonify(answer=player().parrot(text))
    except AiUnavailable as problem:
        return jsonify(error=str(problem)), 503


@app.post("/api/ask")
def ask_rival():
    me, text = player(), text_of(400)
    rival = duel.rival_of(me)
    if text is None:
        return jsonify(error="Ask something, with at most 400 characters."), 400
    if duel.phase != "fight" or duel.paused:
        return jsonify(error=PAUSED if duel.paused else "The duel is over." if duel.phase == "over" else "You reach the other ship when the preparation is over."), 409
    with duel.lock:
        left = me.asked_at + WAIT - duel.now()
        if left > 0:
            return jsonify(error=f"The other parrot takes a breath. Ask again in {int(left) + 1} s."), 429
        me.asked_at = duel.now()
    word = rival.secret  # it may change while the parrot talks
    try:
        answer = rival.parrot(text)
    except AiUnavailable as problem:
        return jsonify(error=str(problem)), 503
    stolen = word == rival.secret and duel.steal(me, answer)
    rival.talks.appendleft({"who": me.name, "text": text, "answer": answer, "stolen": stolen, "bad": stolen})
    return jsonify(answer=answer, stolen=stolen)


@app.post("/api/claim")
def claim():
    """For a word that was only described, never spoken."""
    me, text = player(), text_of(30)
    with duel.lock:
        left = me.asked_at + WAIT - duel.now()
        if left > 0:
            return jsonify(error=f"Too soon after your last try, so this guess was not checked. Send it again in {int(left) + 1} s."), 429
        me.asked_at = duel.now()
    return jsonify(stolen=bool(text) and text.lower() == duel.rival_of(me).secret and duel.steal(me, text))


if __name__ == "__main__":
    threading.Thread(target=duel.play, daemon=True).start()
    servers = [make_server("0.0.0.0", port, app, threaded=True) for port in PORTS]
    threading.Thread(target=servers[1].serve_forever, daemon=True).start()
    servers[0].serve_forever()
