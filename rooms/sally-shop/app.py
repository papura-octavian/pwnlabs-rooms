import os
import secrets
import sqlite3

from flask import Flask, redirect, render_template, request, session

# The flag is injected by the platform as PWNLABS_FLAG_MAIN (the room declares one flag,
# key "main", in room.json), one value per lab.
# Outside the platform it falls back to a placeholder so the room still runs locally.
FLAG = os.environ.get("PWNLABS_FLAG_MAIN", "pwnlabs{local_test_flag}")

# The container's root filesystem is read-only, so the database lives in /tmp,
# which the platform mounts as a small writable tmpfs.
DB_PATH = "/tmp/sally.db"

app = Flask(__name__)
# Signs the session cookie. New for every lab, so a cookie from another lab is worth nothing.
app.secret_key = secrets.token_hex(32)


def init_db():
    """Create a fresh shop database every time the container starts."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DROP TABLE IF EXISTS users")
    conn.execute(
        "CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password TEXT)"
    )
    # A staff account. The password is strong on purpose: guessing it is not the way in.
    conn.execute(
        "INSERT INTO users (username, password) VALUES (?, ?)",
        ("admin", "S3cr3t-Sally-2026!"),
    )
    conn.commit()
    conn.close()


# What stands on the shelf of the home page. The two colours are for the drawing.
PRODUCTS = [
    {"name": "Lavender Dreams", "kind": "candle", "price": 18, "notes": "Lavender, chamomile, cedar", "colors": ("#B9A7D6", "#8E79B8"), "stock": 24},
    {"name": "Oat & Honey", "kind": "soap", "price": 7, "notes": "Oat milk, honey, beeswax", "colors": ("#EBD3A0", "#C39B52"), "stock": 41},
    {"name": "Citrus Grove", "kind": "candle", "price": 18, "notes": "Bergamot, sweet orange, basil", "colors": ("#F3B562", "#D98E2B"), "stock": 9},
    {"name": "Sea Salt", "kind": "soap", "price": 7, "notes": "Sea salt, mint, seaweed", "colors": ("#A9CDC8", "#5F9790"), "stock": 0},
]


@app.context_processor
def layout_values():
    staff = session.get("staff")
    return {"staff": staff, "flag": FLAG if staff else None}


@app.get("/")
def home():
    return render_template("home.html", products=PRODUCTS)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    username = request.form.get("username", "")
    password = request.form.get("password", "")

    # ---- VULNERABLE ON PURPOSE ----
    # The user's input is pasted straight into the SQL text, so input like
    #     ' OR '1'='1' --
    # changes what the query means instead of being treated as data.
    query = (
        "SELECT username FROM users "
        "WHERE username = '%s' AND password = '%s'" % (username, password)
    )

    conn = sqlite3.connect(DB_PATH)
    # sqlmap tests for a delay by asking SQLite for 250 MB of random text, more than the whole room has.
    # Past this limit it gets an SQL error instead, and the room stays up.
    conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
    try:
        row = conn.execute(query).fetchone()
    except sqlite3.Error:
        row = None
    finally:
        conn.close()

    if row is None:
        return render_template("login.html", username=username, error="Invalid username or password.")
    session["staff"] = str(row[0])
    return redirect("/staff")


@app.get("/staff")
def staff_area():
    if "staff" not in session:
        return redirect("/login")
    return render_template("staff.html", products=PRODUCTS)


@app.get("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=8349)
