"""The Glimpse database: schema and the seed for one small world around Dana Marin (@dana_m).

The skeleton seeds enough to browse a real-looking app: Dana, a friend who moderates (@leo_k), an
admin, a handful of posts, photos and private messages, and a locked vault. The vulnerabilities and
the per-lab flags are wired on top of this by the app at start-up (see app.py); nothing here is a
flag by itself.
"""
import sqlite3

SCHEMA = """
CREATE TABLE users (
    id        INTEGER PRIMARY KEY,
    handle    TEXT UNIQUE NOT NULL,
    name      TEXT NOT NULL,
    pw_hash   TEXT NOT NULL,
    role      TEXT NOT NULL DEFAULT 'user',   -- user | moderator | admin
    bio       TEXT NOT NULL DEFAULT '',
    email     TEXT NOT NULL DEFAULT '',
    phone     TEXT NOT NULL DEFAULT '',
    avatar    TEXT NOT NULL DEFAULT '',
    vault_pin TEXT NOT NULL DEFAULT ''
);
CREATE TABLE posts (
    id        INTEGER PRIMARY KEY,
    user_id   INTEGER NOT NULL REFERENCES users(id),
    caption   TEXT NOT NULL DEFAULT '',
    photo     TEXT NOT NULL DEFAULT '',        -- a file name under the photos folder
    public    INTEGER NOT NULL DEFAULT 1,
    created   TEXT NOT NULL
);
CREATE TABLE dms (
    id        INTEGER PRIMARY KEY,
    sender    INTEGER NOT NULL REFERENCES users(id),
    recipient INTEGER NOT NULL REFERENCES users(id),
    body      TEXT NOT NULL DEFAULT '',
    photo     TEXT NOT NULL DEFAULT '',
    deleted   INTEGER NOT NULL DEFAULT 0,
    created   TEXT NOT NULL
);
CREATE TABLE vault (
    id        INTEGER PRIMARY KEY,
    owner_id  INTEGER NOT NULL REFERENCES users(id),
    caption   TEXT NOT NULL DEFAULT '',
    photo     TEXT NOT NULL DEFAULT '',
    created   TEXT NOT NULL
);
CREATE TABLE reports (
    id        INTEGER PRIMARY KEY,
    author    TEXT NOT NULL DEFAULT '',   -- a handle, or an anonymous name
    subject   TEXT NOT NULL DEFAULT '',
    body      TEXT NOT NULL DEFAULT '',   -- shown to staff unescaped (stored XSS)
    created   TEXT NOT NULL
);
"""


def connect(path: str) -> sqlite3.Connection:
    db = sqlite3.connect(path, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def init_db(path: str, people: list[dict], posts: list[tuple], dms: list[tuple], vault: list[tuple]) -> sqlite3.Connection:
    """Builds the database from scratch. The app passes in the people (with their password hashes and
    per-lab facts) and the content; keeping the values in the app keeps the flags out of this file."""
    db = connect(path)
    db.executescript(SCHEMA)
    for p in people:
        db.execute(
            "INSERT INTO users (handle, name, pw_hash, role, bio, email, phone, avatar, vault_pin) "
            "VALUES (:handle, :name, :pw_hash, :role, :bio, :email, :phone, :avatar, :vault_pin)", p)
    db.executemany("INSERT INTO posts (user_id, caption, photo, public, created) VALUES (?, ?, ?, ?, ?)", posts)
    db.executemany("INSERT INTO dms (sender, recipient, body, photo, deleted, created) VALUES (?, ?, ?, ?, ?, ?)", dms)
    db.executemany("INSERT INTO vault (owner_id, caption, photo, created) VALUES (?, ?, ?, ?)", vault)
    db.commit()
    return db


def user_by_handle(db: sqlite3.Connection, handle: str):
    return db.execute("SELECT * FROM users WHERE handle = ?", (handle,)).fetchone()


def user_by_id(db: sqlite3.Connection, uid: int):
    return db.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
