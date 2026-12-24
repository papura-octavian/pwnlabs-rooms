"""Cut and Paste: a membership card, encrypted in blocks that know nothing about each other (AES-ECB)."""
import re
import secrets

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from flask import jsonify, render_template, request

from kit import Room

room = Room("Cut and Paste", editor=("The editors' table", "Get in with a card that says you are an editor."))
app = room.app
KEY = secrets.token_bytes(16)


def issue(name: str) -> str:
    return AES.new(KEY, AES.MODE_ECB).encrypt(pad(f"name={name}&zine=glue&role=reader".encode(), 16)).hex()


@app.get("/")
def club():
    return render_template("index.html")


@app.post("/api/card")
def card():
    name = str((request.get_json(silent=True) or {}).get("name", ""))
    if not re.fullmatch(r"[A-Za-z0-9 .@\-]{1,64}", name):
        return jsonify(error="A name has 1 to 64 letters, digits, spaces, dots, dashes or @. No & and no =, we learned that the hard way."), 400
    return jsonify(card=issue(name), text=f"name={name}&zine=glue&role=reader")


@app.post("/api/enter")
def enter():
    card = str((request.get_json(silent=True) or {}).get("card", ""))
    try:
        text = unpad(AES.new(KEY, AES.MODE_ECB).decrypt(bytes.fromhex(card)), 16).decode("ascii", "replace")
    except ValueError:
        return jsonify(passed=False, message="The reader at the door cannot make sense of this card.")
    fields = dict(part.split("=", 1) for part in text.split("&") if "=" in part)
    if fields.get("role") == "editor":
        return jsonify(passed=True, message="Come in, the glue is on the table.", flags={"editor": room.give("editor")})
    return jsonify(passed=False, message=f"Hello! Your role is {fields.get('role', 'missing')[:32]!r}. Tonight is for editors, readers get the paper on Monday.")


room.run()
