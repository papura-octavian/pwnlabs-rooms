"""The login of the Lock Museum. It works. That is the best one can say about it."""
import hashlib
import json

from flask import Flask, jsonify, request

app = Flask(__name__)

USERS = {}      # name -> what we store about the password
SESSIONS = {}   # token -> name
counter = 1000


def store(password):
    return hashlib.md5(password.encode()).hexdigest()


def matches(password, stored):
    return hashlib.md5(password.encode()).hexdigest() == stored


def new_token(name):
    global counter
    counter += 1
    return f"{name}-{counter}"


def who():
    """The name of the person who sent this request, or None."""
    token = request.headers.get("X-Session", "")
    return SESSIONS.get(token)


@app.post("/register")
def register():
    data = request.get_json()
    if data["name"] in USERS:
        return jsonify(error="This name is taken."), 409
    USERS[data["name"]] = store(data["password"])
    return jsonify(ok=True)


@app.post("/login")
def login():
    data = request.get_json()
    name, password = data["name"], data["password"]
    if name not in USERS:
        return jsonify(error="There is no such user."), 401
    if not matches(password, USERS[name]):
        return jsonify(error="The password is wrong."), 401
    token = new_token(name)
    SESSIONS[token] = name
    return jsonify(token=token)


@app.get("/me")
def me():
    name = who()
    if name is None:
        return jsonify(error="Log in first."), 401
    return jsonify(name=name)


@app.post("/password")
def change_password():
    name = who()
    if name is None:
        return jsonify(error="Log in first."), 401
    USERS[name] = store(request.get_json()["password"])
    return jsonify(ok=True)


@app.post("/logout")
def logout():
    # The browser forgets the token, so the person is logged out.
    return jsonify(ok=True)


@app.get("/backup")
def backup():
    # The night backup reads this. The inspector pretends that the backup was stolen.
    return json.dumps(USERS)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, threaded=True)
