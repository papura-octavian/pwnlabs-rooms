"""Packed Lunch: a harmless sample with its call-home address packed inside. Unpack it, name the host."""
import io
import pathlib
import random
import secrets

from flask import jsonify, render_template, request, send_file

from kit import Room

room = Room("Packed Lunch", host=("The call-home address", "Unpack the sample and read the address it would have contacted."))
app = room.app
rng = random.SystemRandom()
# Another address in every lab, so it cannot be copied from a classmate or from the walkthrough.
HOST = (f"{rng.choice(('beacon', 'relay', 'signal', 'gate'))}.{rng.choice(('night', 'silent', 'copper', 'winter'))}-"
        f"{rng.choice(('harbor', 'market', 'lantern', 'bridge'))}-{secrets.token_hex(2)}.example")


def pack() -> bytes:
    """The compiled program, with the record of this lab in place of the one in sample.c."""
    program = pathlib.Path("sample").read_bytes()
    at = program.index(b"PKL1")
    key = rng.randrange(0x80, 0x100)  # the highest bit is set, so "strings" shows no part of the address
    record = b"PKL1" + bytes((key, len(HOST))) + bytes(byte ^ key for byte in HOST.encode())
    return program[:at] + record.ljust(64, b"\0") + program[at + 64:]


SAMPLE = pack()


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/sample")
def download():
    return send_file(io.BytesIO(SAMPLE), as_attachment=True, download_name="sample", mimetype="application/octet-stream")


@app.post("/api/host")
def check():
    given = str((request.get_json(silent=True) or {}).get("host", "")).strip().lower()
    if secrets.compare_digest(given, HOST):
        return jsonify(ok=True, flags={"host": room.give("host")})
    return jsonify(ok=False, message="That is not the address in the sample.")


room.run()
