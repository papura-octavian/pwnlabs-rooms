"""Talking Padding: a pneumatic post that explains too well why it refused a capsule (CBC padding oracle)."""
import re
import secrets

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from flask import jsonify, render_template, request

from kit import Room

FLOORS = ["cellar", "attic", "clock room", "laundry", "boiler room", "map room"]
THINGS = ["a brass whistle", "two train tickets", "a red ledger", "the spare crown", "a glass eye", "nine blank passports"]
floor, thing, code = secrets.choice(FLOORS), secrets.choice(THINGS), secrets.token_hex(3)
LETTER = f"to=vault;text=Night porter, {thing} waits in the {floor}. Say {code} at the door."

room = Room("Talking Padding", letter=("The sealed letter", "Read the capsule you caught: what is hidden, and the word for the door."),
            order=("An order of your own", "Send the vault a capsule that says: open the door."))
app = room.app
app.config["MAX_CONTENT_LENGTH"] = 20_000
KEY = secrets.token_bytes(16)
iv = secrets.token_bytes(16)
CAPSULE = (iv + AES.new(KEY, AES.MODE_CBC, iv).encrypt(pad(LETTER.encode(), 16))).hex()
room.answers({"letter": [thing.removeprefix("a ").removeprefix("the "), code]},
             clean=lambda t: t.strip().strip(".").lower().removeprefix("a ").removeprefix("the "))


@app.get("/")
def station():
    return render_template("index.html", capsule=CAPSULE)


@app.post("/api/send")
def send():
    capsule = str((request.get_json(silent=True) or {}).get("capsule", ""))
    if not re.fullmatch(r"(?:[0-9a-fA-F]{32}){2,64}", capsule):
        return jsonify(stop="hatch", message="A capsule is at least two blocks of 16 bytes, written in hex.")
    data = bytes.fromhex(capsule)
    text = AES.new(KEY, AES.MODE_CBC, data[:16]).decrypt(data[16:])
    # The mistake: a wrong padding and a wrong address are two different answers.
    if not 1 <= text[-1] <= 16 or text[-text[-1]:] != bytes([text[-1]]) * text[-1]:
        return jsonify(stop="press", message="The packing at the end of the letter is damaged.")
    fields = dict(part.split(b"=", 1) for part in text[:-text[-1]].split(b";") if b"=" in part)
    if fields.get(b"to") != b"vault":
        return jsonify(stop="desk", message="The letter was unpacked, but there is no address we know on it.")
    if fields.get(b"text", b"").strip().lower() == b"open the door":
        return jsonify(stop="vault", message="The vault got your order and opened the door.", flags={"order": room.give("order")})
    return jsonify(stop="vault", message="Delivered to the vault.")


room.run()
