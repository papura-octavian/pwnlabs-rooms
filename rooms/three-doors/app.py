"""Three Doors: a shop (door 1) whose search box reaches its database (door 2). The database holds the token
for the backup server (door 3). Reading the database lets you speak to the backup server as the shop."""
import os
import sqlite3
import urllib.request

from flask import jsonify, render_template, request

from kit import Room, flag

room = Room("Three Doors", database=("Door 2: the database", "Read the database through the search box and find the backup token."),
            backup=("Door 3: the backup server", "Fetch the latest backup, as only the shop is allowed to."))
app = room.app
# The shop and the backup server share this token. The platform could rotate it; the default is enough for a lab.
BACKUP_TOKEN = os.environ.get("BACKUP_TOKEN", "bkp-shared-token-42")


def db() -> sqlite3.Connection:
    con = sqlite3.connect(":memory:")
    # sqlmap tests for a delay by asking SQLite for 250 MB of random text, more than the whole room has.
    # Past this limit it gets an SQL error instead, and the room stays up.
    con.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
    con.executescript("""
        CREATE TABLE products (id INTEGER, name TEXT, price TEXT, stock TEXT);
        INSERT INTO products VALUES (1,'Rope, 20 m','9.90','in stock'),(2,'Brass hook','3.40','in stock'),
            (3,'Oil lamp','17.00','2 left'),(4,'Tide chart 2027','6.50','in stock'),(5,'Wool blanket','24.00','sold out');
        CREATE TABLE secrets (name TEXT, value TEXT);
    """)
    con.executemany("INSERT INTO secrets VALUES (?, ?)",
                    [("backup_host", "backup:8080"), ("backup_token", BACKUP_TOKEN), ("note", f"read-only account flag: {flag('database')}")])
    return con


@app.get("/")
def shop():
    return render_template("index.html")


@app.get("/api/search")
def search():
    """The search box puts what you type straight into the query (SQL injection). It shows four columns."""
    term = request.args.get("q", "")
    query = f"SELECT id, name, price, stock FROM products WHERE name LIKE '%{term}%'"
    try:
        rows = db().execute(query).fetchall()
    except sqlite3.Error as error:
        # Not an error of the lab: the page shows the query next to what the database says about it.
        return jsonify(error=str(error), query=query)
    if any(BACKUP_TOKEN in str(cell) or flag("database") in str(cell) for row in rows for cell in row):
        room.give("database")
    return jsonify(query=query, rows=rows)


@app.post("/api/backup")
def backup():
    """The shop's own button: fetch last night's backup from the backup server, with the stored token."""
    token = str((request.get_json(silent=True) or {}).get("token", ""))
    try:
        ask = urllib.request.Request("http://backup:8080/latest", headers={"X-Backup-Token": token})
        with urllib.request.urlopen(ask, timeout=5) as answer:
            text = answer.read(4000).decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return jsonify(ok=False, message=error.read(200).decode("utf-8", "replace"))
    except Exception as error:  # noqa: BLE001
        return jsonify(ok=False, message=f"The backup server did not answer: {str(error)[:120]}")
    return jsonify(ok=True, text=text)


@app.get("/api/flags")
def flags():
    return jsonify(room.found)


room.run()
