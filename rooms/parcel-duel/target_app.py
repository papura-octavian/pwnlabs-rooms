"""ParcelBox: neighbours leave parcels for each other and share the pickup code."""
import hashlib
import os
import secrets
import sqlite3

from flask import Flask, g, redirect, request, session
from markupsafe import escape

DATA_DIR = os.path.abspath("data")
RECEIPTS_DIR = os.path.join(DATA_DIR, "receipts")
DB_PATH = os.path.join(DATA_DIR, "parcelbox.db")

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
    return g.db


@app.teardown_appcontext
def close_db(_error):
    if "db" in g:
        g.db.close()


def init_db():
    os.makedirs(RECEIPTS_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(
        """
        CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT);
        CREATE TABLE parcels (id INTEGER PRIMARY KEY, owner_id INTEGER,
                              description TEXT, pickup_code TEXT);
        """
    )
    conn.commit()
    conn.close()


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


@app.get("/")
def home():
    return "<h1>ParcelBox</h1><p>Register, sign in and track your parcels.</p>"


@app.post("/register")
def register():
    username = request.form.get("username", "")
    password = request.form.get("password", "")
    if not username or not password:
        return "Username and password are required.", 400
    try:
        db().execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (username, hash_password(password)),
        )
        db().commit()
    except sqlite3.IntegrityError:
        return "This username is taken.", 409
    return "Account created.", 201


@app.post("/login")
def login():
    username = request.form.get("username", "")
    password = hash_password(request.form.get("password", ""))
    row = db().execute(
        f"SELECT id, username FROM users WHERE username = '{username}' AND password = '{password}'"
    ).fetchone()
    if row is None:
        return "Wrong username or password.", 401
    session["user_id"] = row[0]
    session["username"] = row[1]
    return redirect("/parcels")


@app.get("/parcels")
def list_parcels():
    if "user_id" not in session:
        return "Please sign in.", 401
    search = request.args.get("q", "")
    rows = db().execute(
        "SELECT id, description FROM parcels "
        f"WHERE owner_id = {session['user_id']} AND description LIKE '%{search}%'"
    ).fetchall()
    items = "".join(
        f'<li><a href="/parcels/{row[0]}">{escape(row[1])}</a></li>' for row in rows
    )
    return f"<h1>Parcels of {escape(session['username'])}</h1><ul>{items}</ul>"


@app.post("/parcels")
def add_parcel():
    if "user_id" not in session:
        return "Please sign in.", 401
    description = request.form.get("description", "")
    pickup_code = request.form.get("pickup_code", "")
    cursor = db().execute(
        "INSERT INTO parcels (owner_id, description, pickup_code) VALUES (?, ?, ?)",
        (session["user_id"], description, pickup_code),
    )
    db().commit()
    parcel_id = cursor.lastrowid
    with open(os.path.join(RECEIPTS_DIR, f"parcel-{parcel_id}.txt"), "w") as receipt:
        receipt.write(f"Parcel {parcel_id}\n{description}\nPickup code: {pickup_code}\n")
    return redirect(f"/parcels/{parcel_id}")


@app.get("/parcels/<int:parcel_id>")
def show_parcel(parcel_id):
    if "user_id" not in session:
        return "Please sign in.", 401
    row = db().execute(
        "SELECT description, pickup_code FROM parcels WHERE id = ?", (parcel_id,)
    ).fetchone()
    if row is None:
        return "No such parcel.", 404
    return (
        f"<h1>{escape(row[0])}</h1><p>Pickup code: <b>{escape(row[1])}</b></p>"
        f'<p><a href="/receipt?file=parcel-{parcel_id}.txt">Receipt</a></p>'
    )


@app.get("/receipt")
def receipt():
    if "user_id" not in session:
        return "Please sign in.", 401
    path = os.path.join(RECEIPTS_DIR, request.args.get("file", ""))
    if not os.path.isfile(path):
        return "No such receipt.", 404
    with open(path, "rb") as file:
        return file.read(), 200, {"Content-Type": "text/plain"}


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=8000)
