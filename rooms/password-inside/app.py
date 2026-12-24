"""Password Inside: an activation program whose key is a plain string inside it. Find the key, get the flag."""
import secrets

from flask import Response, jsonify, render_template, request, send_file

from kit import Room

room = Room("Password Inside", key=("The license key", "Find the key hidden in the program and enter it here."))
app = room.app
KEY = "marlin-break-the-ice-1987"  # the same string that is compiled into activate.c


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/activate")
def download():
    return send_file("activate", as_attachment=True, download_name="activate")


@app.post("/api/key")
def check():
    given = str((request.get_json(silent=True) or {}).get("key", "")).strip()
    if secrets.compare_digest(given, KEY):
        return jsonify(ok=True, flags={"key": room.give("key")})
    return jsonify(ok=False, message="Marlin Draw 3 does not accept that key.")


room.run()
