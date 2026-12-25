"""Cloud Nine: a website that fetches pictures, and the cloud account behind it."""
import json
import urllib.parse
import urllib.request

from flask import Response, jsonify, render_template, request

from cloud import ACTIONS, Refused
from company import STRATUS_PROGRAM, Company, metadata
from kit import Room

company = Company()
cloud = company.cloud

room = Room("Cloud Nine", foothold=("Off the ground", "Speak to the cloud as the website."), secret=("Old baggage", "Become somebody who has a real key."),
            role=("A stronger wind", "Let the cloud work for you as a role that is not yours."), flight=("The secret guest", "Which flight does the minister take tomorrow, and from where?"))
app = room.app
room.answers({"flight": [company.flight, company.meadow]}, clean=lambda text: " ".join(text.lower().replace("flight-", "").split()))


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/stratus/")
def documentation():
    return render_template("stratus.html", actions=ACTIONS)


@app.get("/stratus/stratus.py")
def program():
    return Response(STRATUS_PROGRAM, mimetype="text/x-python", headers={"Content-Disposition": 'attachment; filename="stratus.py"'})


@app.post("/api/picture")
def picture():
    """Fetches the picture for a ticket."""
    address = str((request.get_json(silent=True) or {}).get("address", "")).strip()
    parts = urllib.parse.urlsplit(address)
    host = (parts.hostname or "").lower()
    if parts.scheme not in ("http", "https") or not host:
        return jsonify(error="Give the whole address of a picture, beginning with http."), 400
    if host in ("localhost", "0.0.0.0") or host.startswith("127.") or ":" in host:
        return jsonify(error="Pictures from our own server are not allowed."), 400
    if host == "pictures.cloudnine.example":
        name = parts.path.strip("/")
        return jsonify(picture=name) if name in cloud.buckets["site-pictures"] else (jsonify(error=f"{host} answered 404."), 400)
    if host == "169.254.169.254":  # only machines inside Stratus have this neighbour
        status, text = metadata(company, parts.path)
        return jsonify(error=f"This is not a picture. {host} answered {status}:", answer=text), 400
    return jsonify(error=f"Could not reach {host}."), 400


@app.post("/stratus/api")
def api():
    """The public address of the cloud: everybody on the internet can call it, and needs a key."""
    kind, _, key = request.headers.get("Authorization", "").partition(" ")
    body = request.get_json(silent=True)
    if kind != "Stratus" or not isinstance(body, dict):
        return jsonify(error="Send JSON with an action, and the header Authorization: Stratus <key>:<secret>:<token>."), 401
    name, secret, token = (key.strip().split(":") + ["", "", ""])[:3]
    values = {str(k): v for k, v in body.items() if k != "action"}
    try:
        caller = cloud.caller(name, secret, token)
        answer = cloud.call(caller, str(body.get("action", "")), values)
    except Refused as refused:
        return jsonify(error=str(refused)), 403
    room.give("foothold")
    if caller.owner == "user/deploy-bot":
        room.give("secret")
    if body["action"] == "functions:Invoke":
        function = cloud.functions[values["name"]]
        if function.role == "role/night-copy" and function.name != "nightly-copy":
            room.give("role")
    return jsonify(answer=answer)


room.run()
