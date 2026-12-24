"""Borrowed Keys: an operations console that can open pages on the company's internal machines. One machine
leaves a password lying around; the same password opens another machine that should have been safe."""
import base64
import urllib.request

from flask import jsonify, render_template, request

from kit import Room

room = Room("Borrowed Keys", note=("The careless note", "Through the console, read the file share and find the reused password."),
            vault=("The borrowed key", "Open the vault server with the password you found."))
app = room.app
HOSTS = {"files": "The open team file share.", "vault": "The vault server (asks for a password)."}


@app.get("/")
def console():
    return render_template("index.html", hosts=HOSTS)


@app.post("/api/open")
def open_page():
    """Opens a page on an internal host, with an optional user and password (HTTP Basic auth)."""
    body = request.get_json(silent=True) or {}
    host, path = str(body.get("host", "")).strip(), str(body.get("path", "/")).strip() or "/"
    user, password = str(body.get("user", "")), str(body.get("password", ""))
    if host not in HOSTS:
        return jsonify(error="The console only knows the hosts in the list."), 400
    if not path.startswith("/"):
        path = "/" + path
    ask = urllib.request.Request(f"http://{host}:8080{path}")
    if user or password:
        ask.add_header("Authorization", "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode())
    try:
        with urllib.request.urlopen(ask, timeout=5) as answer:
            return jsonify(ok=True, status=answer.status, text=answer.read(8000).decode("utf-8", "replace"))
    except urllib.error.HTTPError as error:
        return jsonify(ok=True, status=error.code, text=error.read(2000).decode("utf-8", "replace"))
    except Exception as error:  # noqa: BLE001
        return jsonify(ok=False, message=f"The console could not reach it: {str(error)[:120]}")


room.run()
