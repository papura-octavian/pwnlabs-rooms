"""Password Inside: an activation program whose key is a plain string inside it. Find the key, get the flag."""
import io
import pathlib
import random
import secrets

from flask import Response, jsonify, render_template, request, send_file

from kit import Room

room = Room("Password Inside", key=("The license key", "Find the key hidden in the program and enter it here."))
app = room.app
rng = random.SystemRandom()
# Another key in every lab, so it cannot be copied from a classmate or from the walkthrough.
KEY = "-".join(("marlin", rng.choice(("break", "cross", "follow", "watch")), "the", rng.choice(("ice", "reef", "tide", "storm")), str(rng.randint(1000, 9999))))
PLACE = b"the-license-key-of-this-lab-goes-here"  # stands in activate.c, and is longer than any key
PROGRAM = pathlib.Path("activate").read_bytes()
if PROGRAM.count(PLACE) != 1:
    raise SystemExit("activate.c must hold the place for the key exactly once")
PROGRAM = PROGRAM.replace(PLACE, KEY.encode().ljust(len(PLACE), b"\0"))


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/activate")
def download():
    return send_file(io.BytesIO(PROGRAM), as_attachment=True, download_name="activate", mimetype="application/octet-stream")


@app.post("/api/key")
def check():
    given = str((request.get_json(silent=True) or {}).get("key", "")).strip()
    if secrets.compare_digest(given, KEY):
        return jsonify(ok=True, flags={"key": room.give("key")})
    return jsonify(ok=False, message="Marlin Draw 3 does not accept that key.")


room.run()
