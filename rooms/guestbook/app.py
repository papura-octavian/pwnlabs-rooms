"""Guestbook: the book in the hall of a lighthouse guest house. The keeper reads every new entry."""
import itertools
import json
import re
import secrets
import threading
import time
import urllib.request

from flask import abort, make_response, redirect, render_template, request

from kit import Room, flag

room = Room("Guestbook", keeper=("The keeper's note", "Read what only the keeper of the house can open."))
app = room.app

entries = [
    {"name": "Hanne and Per", "text": "Two nights of fog. We heard the horn and saw nothing. <b>Perfect.</b>"},
    {"name": "The Wolcotts", "text": "Our youngest counted 212 steps. Our eldest counted <i>211</i>. They are still arguing."},
    {"name": "M.", "text": "I came to finish a book. I finished yours instead, the one about whales in the hall."},
]
numbers = itertools.count(1)
for entry in entries:
    entry["number"] = next(numbers)
keeper_session = secrets.token_hex(16)
way_in = secrets.token_hex(16)  # only the keeper's browser is started with this address
new_entry = threading.Event()
reading = {"state": "asleep", "at": time.time()}


def is_keeper() -> bool:
    return secrets.compare_digest(request.cookies.get("keeper", ""), keeper_session)


def closed(text: str) -> str:
    """Closes what an entry left open. HTML in it still works, but a cut <style> or a comment without an end
    would hide the rest of the book, the entries after it included."""
    if text.rfind("<!--") > text.rfind("-->"):
        text += "-->"
    if text.rfind("<") > text.rfind(">"):
        text += '">'
    for tag in ("script", "style", "textarea", "title", "xmp", "iframe", "noembed", "noframes", "select", "svg", "template"):
        if len(re.findall(rf"<{tag}\b", text, re.I)) > len(re.findall(rf"</{tag}\b", text, re.I)):
            text += f"</{tag}>"
    return text


@app.get("/")
def book():
    if not is_keeper() and any(flag("keeper") in entry["text"] for entry in entries):
        room.give("keeper")
    return render_template("index.html", entries=entries, keeper=is_keeper())


@app.post("/sign")
def sign():
    name = request.form.get("name", "").strip()[:60] or "A guest"
    text = request.form.get("text", "").strip()[:2000]
    if text:
        entries.append({"name": name, "text": closed(text), "number": next(numbers)})
        del entries[:-40]
        if not is_keeper():
            reading["state"] = "coming"
            new_entry.set()
    return redirect("/#last")


@app.get("/api/reading")
def get_reading():
    return {"state": reading["state"], "last": entries[-1]["number"]}


@app.get("/keeper")
def keeper():
    if not is_keeper():
        # As short as the note itself, so a script that copies this page into the book copies all of it.
        return "<h1>Only for the keeper</h1><p>You are reading this as a guest, so the note stays closed.</p>", 403
    return f"<h1>Keeper's note</h1><p>The spare key to the lamp room hangs behind the barometer. Its tag says {flag('keeper')}</p>"


@app.get("/keeper/<token>")
def enter(token: str):
    if not secrets.compare_digest(token, way_in):
        abort(404)
    page = make_response(redirect("/"))
    page.set_cookie("keeper", keeper_session)
    return page


def keeper_reads() -> None:
    while True:
        new_entry.wait()
        new_entry.clear()
        reading["state"] = "reading"
        body = json.dumps({"url": f"http://room:8080/keeper/{way_in}"}).encode()
        try:
            urllib.request.urlopen(urllib.request.Request("http://reader:9000/visit", body), timeout=60).close()
        except OSError as error:
            print("the keeper could not read:", error, flush=True)
        reading["state"] = "coming" if new_entry.is_set() else "done"


threading.Thread(target=keeper_reads, daemon=True).start()
room.run()
