"""Supply Run: the internal package registry. Anybody on the network can publish a new version, and the build
server installs the newest one by itself. Publish a version of your own and see what the build server does."""
import threading
import time

from flask import jsonify, render_template, request

from kit import Room

room = Room("Supply Run", build=("What the build server runs", "Publish a version of harbour-utils and read what the build server did with it."))
app = room.app
lock = threading.Lock()
# The one package the build server depends on. The team's last real version is 1.4.0.
package = {"name": "harbour-utils", "version": "1.4.0", "publisher": "harbour-team", "postinstall": "build\ntest"}
log = {"text": "No build yet.", "at": 0.0}


@app.get("/")
def home():
    return render_template("index.html", package=package)


@app.get("/api/package/<name>")
def get_package(name: str):
    return jsonify(package if name == package["name"] else None)


@app.post("/api/publish")
def publish():
    """No login: this registry is 'internal', so it trusts everyone who can reach it."""
    body = request.get_json(silent=True) or {}
    version, steps = str(body.get("version", "")).strip(), str(body.get("postinstall", "ok"))
    publisher = str(body.get("publisher", "you")).strip()[:40] or "you"
    if not version or len(version) > 20 or len(steps) > 1000:
        return jsonify(error="Give a version (up to 20 characters) and the install steps."), 400
    with lock:
        package.update(version=version, publisher=publisher, postinstall=steps)
    return jsonify(ok=True, message=f"Published harbour-utils {version}. The build server checks for new versions every few seconds.")


@app.post("/report")
def report():
    """The build server sends its build log here after every install."""
    with lock:
        log.update(text=str((request.get_json(silent=True) or {}).get("log", ""))[:4000], at=time.time())
    return jsonify(ok=True)


@app.get("/api/log")
def get_log():
    return jsonify(log)


room.run()
