"""A machine in the middle of the corridor. It can reach only the next machine, so a visitor has to hop
through it. It also leaves a clue that names the next machine. The last one holds the corridor pass."""
import os
import urllib.request

from flask import Flask, Response, jsonify

app = Flask(__name__)
ME = os.environ.get("PWNLABS_COMPANION", "corridor1")
PASS = os.environ.get("PWNLABS_FLAG_CORRIDOR", "pwnlabs{local_corridor}")
# Each machine can reach only the next one. The names match the room's companion chain.
NEXT = {"corridor1": "corridor2", "corridor2": "corridor3", "corridor3": "corridor4", "corridor4": None}


@app.get("/")
def home():
    nxt = NEXT.get(ME)
    if nxt:
        return Response(f"You are on {ME}. From here you can reach {nxt} (port 8080), and nothing else.\n"
                        f"Hop onward by asking this machine: /at/{nxt}/8080/\n", mimetype="text/plain")
    return Response(f"You are on {ME}, the last machine. The corridor pass is {PASS}\n"
                    "Bring this pass to the guard in the vault room at the gatehouse.\n", mimetype="text/plain")


@app.get("/at/<host>/<int:port>/", defaults={"path": ""})
@app.get("/at/<host>/<int:port>/<path:path>")
def forward(host: str, port: int, path: str):
    """Reach the next machine on this one's behalf and hand its answer back."""
    if host != NEXT.get(ME):
        return Response(f"{ME} cannot reach {host}. From here only {NEXT.get(ME)} is reachable.\n", 400, mimetype="text/plain")
    try:
        with urllib.request.urlopen(f"http://{host}:{port}/{path}", timeout=5) as answer:
            return Response(answer.read(8000), mimetype="text/plain")
    except Exception as error:  # noqa: BLE001
        return Response(f"{ME}: no answer from {host} — {str(error)[:120]}\n", 502, mimetype="text/plain")


app.run(host="0.0.0.0", port=8080)
