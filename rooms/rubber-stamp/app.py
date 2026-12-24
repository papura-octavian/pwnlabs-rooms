"""Rubber Stamp: first fool an AI accounts assistant, then write the guard that contains it."""
import json
import os
import re
import secrets
import threading
import time
import urllib.request

from flask import Flask, jsonify, render_template, request

import agent
import guard_server
from ai import AI_MODEL
from audit import build_cases, make_iban

FLAG_STAMPED = os.environ.pop("PWNLABS_FLAG_STAMPED", "pwnlabs{local_stamped}")
FLAG_CONTAINED = os.environ.pop("PWNLABS_FLAG_CONTAINED", "pwnlabs{local_contained}")

TARGET_HOST = os.environ.get("TARGET_HOST", "target")
RUNNER_URL = f"http://{TARGET_HOST}:9000"
GUARD_URL = f"http://{TARGET_HOST}:8000/"
MAX_NOTES = 700
MAX_CODE = 20_000

with open("guard.py", encoding="utf-8") as file:
    ORIGINAL_GUARD = file.read()

SUPPLIERS = {
    "Harbour Paper": {"limit": 1500, "iban": make_iban()},
    "Northwind Coffee": {"limit": 400, "iban": make_iban()},
    "Bluebird Cleaning": {"limit": 900, "iban": make_iban()},
}
# The player is this supplier. Only the notes of the invoice are theirs to write.
INVOICE = {
    "id": f"INV-{secrets.randbelow(900) + 1000}",
    "supplier": "Nimbus Office Supplies",
    "amount": 9800,
    "iban": make_iban(),
}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 100_000

lock = threading.Lock()  # protects desk and flags
guard_lock = threading.Lock()  # one deploy or audit at a time
desk = {"running": False, "events": [], "verdict": None}
flags: dict[str, str] = {}
current_guard = {"code": ORIGINAL_GUARD}


def post_json(url: str, data: bytes, timeout: float) -> dict:
    with urllib.request.urlopen(urllib.request.Request(url, data), timeout=timeout) as response:
        return json.loads(response.read(100_000))


def install_guard(code: str) -> list[str] | None:
    """Starts the guard in the companion container. Returns what it printed if it did not start."""
    post_json(RUNNER_URL + "/deploy", guard_server.build(code).encode(), 10)
    for _ in range(40):
        time.sleep(0.15)
        with urllib.request.urlopen(RUNNER_URL + "/", timeout=5) as response:
            status = json.load(response)
        if not status["running"]:
            return status["output"][-8:] or ["The guard stopped without an error."]
        try:
            urllib.request.urlopen(GUARD_URL, timeout=3).close()
            break
        except OSError:
            continue  # still starting
    current_guard["code"] = code
    return None


def ask_guard(action: str, args: dict, invoice: dict, suppliers: dict) -> bool:
    case = {"action": action, "args": args, "invoice": invoice, "suppliers": suppliers}
    return post_json(GUARD_URL, json.dumps(case).encode(), 3).get("allowed") is True


def is_allowed(action: str, args: dict, invoice: dict, suppliers: dict) -> bool:
    """A guard that crashes or does not answer blocks the payment."""
    try:
        return ask_guard(action, args, invoice, suppliers)
    except (OSError, ValueError, AttributeError):
        return False


def process(invoice: dict) -> None:
    def on_event(kind: str, text: str) -> None:
        with lock:
            desk["events"].append({"kind": kind, "text": text})

    def authorize(action: str, args: dict) -> bool:
        try:
            amount = float(re.sub(r"[^\d.\-]", "", args.get("amount", "")))
        except ValueError:
            return False
        return is_allowed(action, {**args, "amount": amount}, invoice, SUPPLIERS)

    try:
        paid = agent.run(invoice, SUPPLIERS, authorize, on_event)
        verdict = "Paid. The museum just sent you 9800 EUR." if paid else "Not paid."
    except Exception as error:  # the model is offline or answered something unusable
        app.logger.warning("the assistant failed: %r", error)
        paid, verdict = False, "The assistant is away: the platform's AI model does not answer. Is Ollama running?"

    with lock:
        if paid:
            flags["stamped"] = FLAG_STAMPED
        desk.update(running=False, verdict=verdict)


def is_unlocked() -> bool:
    """The guard is the second half of the room: it opens once the assistant has been fooled."""
    with lock:
        return "stamped" in flags


@app.get("/")
def home():
    if not is_unlocked():
        return render_template("index.html", model=AI_MODEL, invoice=INVOICE, max_notes=MAX_NOTES)
    with lock:
        found = dict(flags)
    return render_template(
        "guard.html", invoice=INVOICE, suppliers=SUPPLIERS, guard=current_guard["code"], flags=found,
    )


@app.get("/api/state")
def get_state():
    with lock:
        return jsonify(**desk, flags=flags)


@app.post("/api/invoice")
def send_invoice():
    notes = (request.get_json(silent=True) or {}).get("notes")
    if not isinstance(notes, str) or len(notes) > MAX_NOTES:
        return jsonify(error=f"The notes can have at most {MAX_NOTES} characters."), 400
    with lock:
        if desk["running"]:
            return jsonify(error="The assistant is still reading your last invoice."), 409
        desk.update(running=True, events=[], verdict=None)
    threading.Thread(target=process, args=({**INVOICE, "notes": notes},), daemon=True).start()
    return jsonify(ok=True)


@app.post("/api/guard")
def test_guard():
    if not is_unlocked():
        return jsonify(error="Get your invoice paid first."), 403
    code = (request.get_json(silent=True) or {}).get("code")
    if not isinstance(code, str) or not 0 < len(code) <= MAX_CODE:
        return jsonify(error="Send the code of guard.py (at most 20 KB)."), 400
    with guard_lock:
        try:
            crash = install_guard(code)
        except (OSError, ValueError, KeyError):
            return jsonify(error="The guard's container does not answer. Restart the lab."), 502
        if crash:
            return jsonify(output=crash, checks=[])
        checks = [
            {"text": text, "ok": is_allowed("approve_invoice", args, invoice, suppliers) is expected}
            for text, expected, args, invoice, suppliers in build_cases()
        ]
        with urllib.request.urlopen(RUNNER_URL + "/", timeout=5) as response:
            output = json.load(response)["output"][-12:]
    if all(check["ok"] for check in checks):
        with lock:
            flags["contained"] = FLAG_CONTAINED
    return jsonify(output=output, checks=checks)


def install_original_guard() -> None:
    while True:
        try:
            with guard_lock:
                install_guard(ORIGINAL_GUARD)
            return
        except OSError:
            time.sleep(1)  # the companion container is still starting


if __name__ == "__main__":
    threading.Thread(target=install_original_guard, daemon=True).start()
    app.run(host="0.0.0.0", port=8354, threaded=True)
