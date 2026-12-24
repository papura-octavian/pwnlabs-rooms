"""Packed Lunch: a harmless sample with its call-home address packed inside. Unpack it, name the host."""
import secrets

from flask import jsonify, render_template, request, send_file

from kit import Room

room = Room("Packed Lunch", host=("The call-home address", "Unpack the sample and read the address it would have contacted."))
app = room.app
HOST = "beacon.night-harbor-c2.example"  # the same address packed into sample.c


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/sample")
def download():
    return send_file("sample", as_attachment=True, download_name="sample")


@app.post("/api/host")
def check():
    given = str((request.get_json(silent=True) or {}).get("host", "")).strip().lower()
    if secrets.compare_digest(given, HOST):
        return jsonify(ok=True, flags={"host": room.give("host")})
    return jsonify(ok=False, message="That is not the address in the sample.")


room.run()
