"""Spot the Phish: the morning mail of an animal clinic. Which mails are fake, and why?"""
import threading
import time

from flask import jsonify, render_template, request

from kit import Room, too_soon
from mails import HOME, REASONS, make

MAILS = make()
WAIT = 8  # seconds between two tries
last_try = -WAIT
lock = threading.Lock()

room = Room("Spot the Phish", sorted=("A clean inbox", "Sort all twelve mails: keep the honest ones, stop the fake ones."),
            reasons=("Why they are fake", "Give the right reason for every fake mail."))


@room.app.get("/")
def inbox():
    # The answers stay here: the page gets everything except "fake".
    return render_template("index.html", mails=[{k: v for k, v in mail.items() if k != "fake"} for mail in MAILS], reasons=REASONS, home=HOME)


@room.app.post("/api/check")
def check():
    global last_try
    given = (request.get_json(silent=True) or {}).get("mails")
    if not isinstance(given, list) or len(given) != len(MAILS) or not all(v == "keep" or v in REASONS for v in given):
        return jsonify(error="Decide about every mail first."), 400
    with lock:
        left = last_try + WAIT - time.monotonic()
        if left > 0:
            return too_soon(left)
        last_try = time.monotonic()
    right = sum((g == "keep") == (m["fake"] is None) for g, m in zip(given, MAILS))
    flags = {}
    if right < len(MAILS):
        return jsonify(flags=flags, message=f"{right} of {len(MAILS)} mails are in the right place.")
    flags["sorted"] = room.give("sorted")
    fakes = [(g, m["fake"]) for g, m in zip(given, MAILS) if m["fake"]]
    good = sum(g == f for g, f in fakes)
    if good == len(fakes):
        flags["reasons"] = room.give("reasons")
        return jsonify(flags=flags, message="Everything is right, reasons included. The clinic opens at nine, as always.")
    return jsonify(flags=flags, message=f"All mails are in the right place. {good} of {len(fakes)} reasons are right.")


room.run()
