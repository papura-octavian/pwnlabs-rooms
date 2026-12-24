"""The arena of a duel. Each player comes in through their own port, so the arena knows who is who."""
import ast
import http.client
import os
import socket
import threading
import time

from flask import Flask, Response, jsonify, render_template, request
from werkzeug.serving import make_server

from duel import Duel, Side

PORTS = (8360, 8361)
HOSTS = (os.environ.get("SITE1_HOST", "site1"), os.environ.get("SITE2_HOST", "site2"))
MAX_CODE_BYTES = 200_000
MAX_ANSWER = 1_000_000
PAUSED = "The session is paused. Wait for your teacher to continue it."
DEPLOY_PAUSE = 10  # seconds between two deploys: a deploy empties the database, so it could hide the parcels

# The platform says how long the lab lives; the duel ends early enough to copy the last flag.
# Minutes the teacher adds later come through Duel.follow_session.
MINUTES = max(1, min(20, int(os.environ.get("PWNLABS_MINUTES", "60")) - 4))

with open("target_app.py", encoding="utf-8") as file:
    ORIGINAL_CODE = file.read()


def make_side(number: int) -> Side:
    # Injected by the platform, different for each player. pop() keeps them out of child processes.
    flags = {key: os.environ.pop(f"PWNLABS_FLAG_P{number}_{key.upper()}", f"pwnlabs{{local_p{number}_{key}}}")
             for key in ("rob", "win")}
    name = os.environ.get(f"PWNLABS_PLAYER_{number}", f"Player {number}")
    return Side(name, HOSTS[number - 1], flags, ORIGINAL_CODE)


duel = Duel((make_side(1), make_side(2)), prepare=int(os.environ.get("PREPARE_SECONDS", "120")),
            length=int(os.environ.get("DUEL_SECONDS", MINUTES * 60)),
            round_seconds=int(os.environ.get("ROUND_SECONDS", "30")), points_to_win=10)
last_deploy = {side: 0.0 for side in duel.sides}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_CODE_BYTES * 2


def player() -> Side:
    # The port the connection came in on, not the Host header, which the visitor chooses.
    return duel.sides[PORTS.index(int(request.environ["SERVER_PORT"]))]


@app.before_request
def refuse_the_websites():
    """The players' code runs next door and could otherwise deploy or read flags here."""
    for host in HOSTS:
        try:
            if request.remote_addr == socket.gethostbyname(host):
                return "Players come in through their own address.", 403
        except OSError:
            pass
    return None


@app.get("/")
def home():
    me = player()
    return render_template("index.html", code=me.code, me=me.name, rival=duel.rival_of(me).name, to_win=duel.points_to_win)


@app.get("/api/state")
def get_state():
    me, rival = player(), duel.rival_of(player())
    return jsonify(
        phase=duel.phase, paused=duel.paused, secondsLeft=max(0, round(duel.phase_ends - duel.now())),
        me={"points": me.points, "problem": me.problem, "warning": me.warning, "robbed": me.robbed},
        rival={"points": rival.points, "works": rival.problem is None, "robbed": rival.robbed},
        won=None if duel.phase != "over" or duel.winner is None else duel.winner is me,
        flags=me.flags, output=me.output, requests=list(me.requests), events=list(duel.events),
    )


@app.get("/api/original")
def get_original():
    return jsonify(code=ORIGINAL_CODE)


def sent_code() -> str | None:
    code = (request.get_json(silent=True) or {}).get("code")
    return code if isinstance(code, str) and 0 < len(code.encode()) <= MAX_CODE_BYTES else None


@app.post("/api/check")
def check_syntax():
    """Tells the editor where the first syntax error is. The code is parsed, never run."""
    code = sent_code()
    if code is None:
        return jsonify(error="Send the code of app.py (at most 200 KB)."), 400
    try:
        ast.parse(code)
    except SyntaxError as error:
        return jsonify(problems=[{"line": error.lineno or 1, "column": error.offset or 1, "message": error.msg}])
    except (ValueError, RecursionError, MemoryError):
        return jsonify(problems=[{"line": 1, "column": 1, "message": "Python cannot read this file."}])
    return jsonify(problems=[])


@app.post("/api/deploy")
def post_deploy():
    me, code = player(), sent_code()
    if code is None:
        return jsonify(error="Send the code of app.py (at most 200 KB)."), 400
    if duel.phase not in ("prepare", "fight"):
        return jsonify(error="The duel is over." if duel.phase == "over" else "The duel is about to start."), 409
    if duel.paused:
        return jsonify(error=PAUSED), 409
    wait = round(last_deploy[me] + DEPLOY_PAUSE - time.time())
    if wait > 0:
        return jsonify(error=f"You can deploy again in {wait} s."), 429
    last_deploy[me] = time.time()
    try:
        me.deploy(code)
    except OSError:
        return jsonify(error="The website's container does not answer."), 502
    return jsonify(running=me.running, problem=me.problem)


@app.post("/api/claim")
def post_claim():
    """For attacks that find the code out piece by piece, so it never appears in an answer."""
    if duel.paused:
        return jsonify(error=PAUSED), 409
    code = (request.get_json(silent=True) or {}).get("code")
    if not isinstance(code, str) or len(code) > 100 or not duel.rob(player(), code):
        return jsonify(error="This is not a pickup code of this round."), 400
    return jsonify(ok=True)


@app.route("/rival", defaults={"path": ""}, methods=["GET", "POST"])
@app.route("/rival/", defaults={"path": ""}, methods=["GET", "POST"])
@app.route("/rival/<path:path>", methods=["GET", "POST"])
def rival_site(path):
    """The rival's website. Everything goes through here, so the rival sees what was asked and a robbery is noticed."""
    me = player()
    rival = duel.rival_of(me)
    if duel.phase != "fight":
        text = "The duel is over." if duel.phase == "over" else "Your rival's website opens when the preparation is over."
        return Response(text + "\n", 403, mimetype="text/plain")
    if duel.paused:
        return Response(PAUSED + "\n", 403, mimetype="text/plain")

    # As it was sent: some attacks depend on how the address is written.
    target = request.environ["REQUEST_URI"].partition("/rival")[2] or "/"
    if not target.startswith("/"):
        target = "/" + target
    body = request.get_data()
    # Only what a website needs. The rival cannot tell an attack from a visit by its headers.
    headers = {"User-Agent": "Python-urllib/3.12"}
    for name in ("Cookie", "Content-Type"):
        if name in request.headers:
            headers[name] = request.headers[name]

    entry = {"text": f"{request.method} {target}"[:600], "body": body[:600].decode("utf-8", "replace"), "status": None, "stole": False}
    rival.requests.appendleft(entry)
    connection = http.client.HTTPConnection(rival.app_url.removeprefix("http://"), timeout=5)
    try:
        connection.request(request.method, target, body or None, headers)
        answer = connection.getresponse()
        data = answer.read(MAX_ANSWER)
    except (OSError, http.client.HTTPException, ValueError):
        return Response("The website of your rival did not answer.\n", 504, mimetype="text/plain")
    finally:
        connection.close()

    entry["status"] = answer.status
    entry["stole"] = duel.rob(me, data.decode("utf-8", "replace") + str(answer.getheaders()))

    content_type = answer.getheader("Content-Type", "text/plain")
    if content_type.startswith("text/html"):
        data = data.replace(b'="/', b'="/rival/')
    response = Response(data, answer.status, content_type=content_type)
    for name, value in answer.getheaders():
        if name.lower() == "set-cookie":
            response.headers.add(name, value)
        elif name.lower() == "location":
            response.headers[name] = "/rival" + value if value.startswith("/") else value
    # The rival wrote this page. Without scripts it cannot act as the player who opens it.
    response.headers["Content-Security-Policy"] = "sandbox allow-forms allow-same-origin"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


if __name__ == "__main__":
    threading.Thread(target=duel.play, daemon=True).start()
    servers = [make_server("0.0.0.0", port, app, threaded=True) for port in PORTS]
    for server in servers[1:]:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    servers[0].serve_forever()
