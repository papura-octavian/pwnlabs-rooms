"""Behind the Printer: an office printer with its password still on the sticker. Once you are in, the
printer will send a "test scan" to any address, and it is the only machine that can reach the file server."""
import secrets
import urllib.request

from flask import jsonify, render_template, request, session

from kit import Room

room = Room("Behind the Printer", printer=("Into the printer", "Log in to the printer with the password it came with."),
            backend=("Through the printer", "Use the printer to reach the file server and read the server-room code."))
app = room.app
# The printer still has the password from the factory. The sticker on real printers says the same.
USER, PASSWORD = "admin", "admin"


@app.get("/")
def panel():
    return render_template("index.html", inside=session.get("inside", False))


@app.post("/api/login")
def login():
    body = request.get_json(silent=True) or {}
    if body.get("user") == USER and body.get("password") == PASSWORD:
        session["inside"] = True
        return jsonify(ok=True, flags={"printer": room.give("printer")})
    return jsonify(ok=False, message="The printer does not accept that password.")


@app.post("/api/scan")
def scan():
    """An admin feature: send a test scan to another device on the network, by its address.
    The printer fetches that address, so it can be pointed at anything the printer can reach."""
    if not session.get("inside"):
        return jsonify(error="Only somebody logged in can send a scan."), 403
    where = str((request.get_json(silent=True) or {}).get("to", "")).strip()
    if not where.startswith(("http://", "https://")):
        where = "http://" + where
    try:
        with urllib.request.urlopen(where, timeout=5) as answer:
            text = answer.read(8000).decode("utf-8", "replace")
    except Exception as error:  # noqa: BLE001
        return jsonify(ok=False, message=f"The scan did not go through: {str(error)[:120]}")
    return jsonify(ok=True, text=text)


room.run()
