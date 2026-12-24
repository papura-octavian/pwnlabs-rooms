"""Cold Trail: two log files of a break-in and the questions an investigator has to answer."""
import secrets
import threading
import time

from flask import Flask, Response, jsonify, render_template, request

from incident import Incident
from kit import flag, too_soon

FLAGS = {key: flag(key) for key in ("entry", "loot", "backdoor")}
QUESTIONS = [
    {
        "key": "entry", "title": "The way in", "goal": "Who broke in, and with which file.",
        "story": "It is the middle of the night and the shop is almost empty. One visitor looks around like any other "
                 "customer, then asks the shop for a file that was never meant for customers. After a few tries, "
                 "the shop hands it over.",
        "fields": [
            ("Which address broke in?", "192.0.2.10"),
            ("Which file did they get? Write its path without the ../ parts.", "folder/file.ext"),
        ],
    },
    {
        "key": "loot", "title": "What they took", "goal": "Whose account they used, and which data they copied.",
        "story": "A few minutes later the visitor walks in through the staff door, under the name of somebody who "
                 "works there. They do not stay long. When they leave, a copy of one table goes with them, and the "
                 "shop fails to write down who took it.",
        "fields": [
            ("Whose staff account did they use?", "user name"),
            ("Which table did they copy?", "table name"),
        ],
    },
    {
        "key": "backdoor", "title": "What they left behind", "goal": "The file they planted, and where it called.",
        "story": "Before leaving, they hide something among the pictures of the shop, so that they can come back. "
                 "In the evening somebody at another address starts whispering orders to it. The last order "
                 "brings in a program from outside.",
        "fields": [
            ("What is the name of the file they planted?", "file.ext"),
            ("From which host did the program come?", "www.host.example"),
        ],
    },
]
# Seconds after a wrong answer to the same question, so nobody can try every IP address in the log.
COOLDOWN = 5

incident = Incident(secrets.token_hex(16))
LOGS = {"access.log": incident.access_log(), "app.log": incident.app_log()}
ANSWERS = incident.answers()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10_000
lock = threading.Lock()
next_try = dict.fromkeys(ANSWERS, 0.0)
found: dict[str, str] = {}


def clean(text: str) -> str:
    return text.strip().strip("/").lower()


@app.get("/")
def home():
    return render_template("index.html", questions=QUESTIONS, found=found, lines={k: v.count("\n") for k, v in LOGS.items()})


@app.get("/logs/<name>")
def download(name: str):
    if name not in LOGS:
        return "No such log.", 404
    return Response(LOGS[name], mimetype="text/plain",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.post("/api/answer")
def answer():
    body = request.get_json(silent=True)
    key = body.get("key") if isinstance(body, dict) else None
    given = body.get("answers") if isinstance(body, dict) else None
    if key not in ANSWERS or not isinstance(given, list) or not all(isinstance(a, str) for a in given):
        return jsonify(error="Send a key and a list of answers."), 400
    with lock:
        left = next_try[key] - time.monotonic()
        if left > 0:
            return too_soon(left)
        correct = [clean(a) for a in given] == [clean(a) for a in ANSWERS[key]]
        if not correct:
            next_try[key] = time.monotonic() + COOLDOWN
    if not correct:
        return jsonify(correct=False, message="At least one of these answers is wrong.")
    found[key] = FLAGS[key]
    return jsonify(correct=True, flag=FLAGS[key])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8355, threaded=True)
