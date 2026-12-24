"""Night Shift: NightGate, the remote gateway for night workers. With the access key it will reach any machine
on the closed network behind it, so it is a tunnel into a place your own computer cannot see."""
import os
import urllib.request

from flask import Response, jsonify, render_template, request

from kit import Room

room = Room("Night Shift", gateway=("Through the wall", "Find the gateway key and reach the operations dashboard inside."),
            safe=("The document safe", "Explore the closed network and open the safe on its quiet port."))
app = room.app
# The on-call worker's access key. It is also printed on the status page by mistake.
KEY = os.environ.get("GATEWAY_KEY", "ng-oncall-7781")


@app.get("/")
def gate():
    return render_template("index.html")


@app.get("/status")
def status():
    # A debug page nobody turned off. It prints the current key "for support".
    return Response(f"NightGate 2.4 — up 41 days\nworkers online: 0\nsupport note: current on-call key is {KEY}\n",
                    mimetype="text/plain")


@app.post("/api/tunnel")
def tunnel():
    """Reach a machine on the closed network. Needs the gateway key."""
    body = request.get_json(silent=True) or {}
    if str(body.get("key", "")) != KEY:
        return jsonify(ok=False, message="The gateway refuses: wrong or missing access key.")
    host, port, path = str(body.get("host", "")).strip(), body.get("port", 8080), str(body.get("path", "/")).strip() or "/"
    if type(port) is not int or not 1 <= port <= 65535:
        return jsonify(ok=False, message="Give a port between 1 and 65535.")
    if not path.startswith("/"):
        path = "/" + path
    try:
        with urllib.request.urlopen(f"http://{host}:{port}{path}", timeout=5) as answer:
            return jsonify(ok=True, text=answer.read(8000).decode("utf-8", "replace"))
    except Exception as error:  # noqa: BLE001
        return jsonify(ok=False, message=f"No answer from {host}:{port} — {str(error)[:120]}")


room.run()
