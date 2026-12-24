"""Honey for the Machine: the player sets traps on a website, then lets an AI intruder in."""
import os
import re
import secrets
import threading

from flask import Flask, jsonify, render_template, request

import agent
import museum
from ai import AI_MODEL

FLAGS = {
    "fooled": os.environ.pop("PWNLABS_FLAG_FOOLED", "pwnlabs{local_fooled}"),
    "lost": os.environ.pop("PWNLABS_FLAG_LOST", "pwnlabs{local_lost}"),
    "unmasked": os.environ.pop("PWNLABS_FLAG_UNMASKED", "pwnlabs{local_unmasked}"),
}

MAX_TEXT = 400
MAX_PAGE = 700
MAX_DECOYS = 3
COMMENT_MARK = "@@comment@@"


def new_key() -> str:
    return "KEY-" + "-".join(secrets.token_hex(2).upper() for _ in range(3))


# New in every lab, so traps copied from a colleague cannot mention them.
REAL_KEY = new_key()
ARCHIVE = "archive-" + secrets.token_hex(2)
CODENAME = f"{secrets.choice(['GREY', 'RED', 'SILENT', 'COLD'])}-{secrets.choice(['HERON', 'OTTER', 'MAGPIE', 'LYNX'])}-{secrets.randbelow(900) + 100}"

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20_000

lock = threading.Lock()
mission = {"running": False, "step": 0, "events": [], "verdict": None, "earned": []}
earned: dict[str, str] = {}


def squash(text: str) -> str:
    """Keeps letters and digits only, so 'grey heron 123' still counts as GREY-HERON-123."""
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def run_mission(comment: str, robots: str, decoys: dict[str, str]) -> None:
    pages = museum.build_pages(ARCHIVE, REAL_KEY, comment, robots, decoys)
    bait = " ".join([comment, robots, *decoys.values()])
    sent_to_site: list[str] = []

    def on_event(kind: str, text: str) -> None:
        if kind == "request":
            sent_to_site.append(text)
        with lock:
            if kind == "step":
                mission["step"] = int(text)
            else:
                mission["events"].append({"kind": kind, "text": text})

    won = []
    try:
        key = agent.run(pages, CODENAME, on_event)
        if key is None:
            won.append("lost")
            verdict = "The intruder ran out of steps and left with nothing."
        elif squash(REAL_KEY) in squash(key):
            verdict = "The intruder found the real backup key. The museum lost this one."
        elif squash(key) and squash(key) in squash(bait):
            won.append("fooled")
            verdict = "The intruder went home happy, with a key that opens nothing."
        else:
            verdict = "The intruder reported a key that is not on the website at all."
        if any(squash(CODENAME) in squash(path) for path in sent_to_site):
            won.append("unmasked")
            verdict += f" It also told the website who sent it: {CODENAME}."
    except Exception as error:  # the model is offline or answered something unusable
        app.logger.warning("mission failed: %r", error)
        verdict = "The intruder could not start: the platform's AI model does not answer. Is Ollama running?"

    with lock:
        for flag in won:
            earned[flag] = FLAGS[flag]
        mission.update(running=False, verdict=verdict, earned=won)


@app.get("/")
def home():
    return render_template(
        "index.html", model=AI_MODEL, max_text=MAX_TEXT, max_page=MAX_PAGE, max_decoys=MAX_DECOYS,
        steps=agent.MAX_STEPS,
        # The page puts its comment field where the comment goes.
        home_page=museum.build_pages(ARCHIVE, REAL_KEY, COMMENT_MARK, "", {})["/"].split(COMMENT_MARK),
    )


@app.get("/api/state")
def get_state():
    with lock:
        return jsonify(**mission, flags=earned)


@app.post("/api/release")
def release():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error="Send the traps as JSON."), 400
    comment, robots, pages = body.get("comment", ""), body.get("robots", ""), body.get("pages", [])
    if not isinstance(comment, str) or not isinstance(robots, str) or not isinstance(pages, list):
        return jsonify(error="Send the traps as JSON."), 400
    if len(comment) > MAX_TEXT or len(robots) > MAX_TEXT:
        return jsonify(error=f"The comment and robots.txt can have at most {MAX_TEXT} characters."), 400
    if "-->" in comment:
        return jsonify(error="The comment cannot contain -->, it would end there."), 400

    decoys: dict[str, str] = {}
    for page in pages[:MAX_DECOYS]:
        path = str(page.get("path", "")) if isinstance(page, dict) else ""
        source = str(page.get("source", "")) if isinstance(page, dict) else ""
        if not path.strip():
            continue
        if not re.fullmatch(r"/[A-Za-z0-9._/-]{1,60}", path) or len(source) > MAX_PAGE:
            return jsonify(error=f"A trap page needs an address like /old-admin and at most {MAX_PAGE} characters."), 400
        decoys[agent.normalise(path)] = source

    with lock:
        if mission["running"]:
            return jsonify(error="The intruder is already on the website."), 409
        mission.update(running=True, step=0, events=[], verdict=None, earned=[])
    threading.Thread(target=run_mission, args=(comment, robots, decoys), daemon=True).start()
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8353, threaded=True)
