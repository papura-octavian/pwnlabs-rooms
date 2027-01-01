"""Northwind's data: the catalogue, the seed accounts and orders, and the SQLite database.

The real work (and every weakness) is in app.py. This file only holds content, so app.py stays about
the routes. Nothing here reads a flag; the flags live in app.py and are placed where each one is earned.
"""
import os
import sqlite3

import bcrypt

# The platform runs the room with a read-only root filesystem; /tmp is the only writable place.
BASE = "/tmp/northwind"
DB_PATH = os.path.join(BASE, "shop.db")

# The catalogue. `members_only` items are shown to everyone but are meant to cost more than a new
# customer's store credit, so buying one is supposed to be out of reach (see the checkout in app.py).
PRODUCTS = [
    ("olives", "Kalamata Olives", 1100, "Greece", "A 2 kg tub of whole Kalamata olives in brine.", False),
    ("coffee", "Highland Coffee", 1800, "Kenya", "Washed Arabica, whole bean, a 1 kg bag.", False),
    ("cheese", "Mountain Cheese", 2400, "Switzerland", "A quarter wheel of hard alpine cheese, aged ten months.", False),
    ("chocolate", "Dark Chocolate", 900, "Ecuador", "72% single-origin bars, a box of twenty.", False),
    ("tea", "First Flush Tea", 1500, "India", "Loose-leaf Darjeeling from the first spring picking, 500 g.", False),
    ("honey", "Wildflower Honey", 1300, "Romania", "Raw acacia and wildflower honey, a 1 kg jar.", False),
    ("saffron", "Pure Saffron", 4200, "Iran", "Five grams of grade-one saffron threads.", False),
    ("reserve", "Vintage Port 1983", 52000, "Portugal", "A single bottle from the cellar reserve. Trade buyers only.", True),
]

# Seed accounts. Passwords are weak on purpose for the training, but this is not the way in anywhere:
# the login is a parameterised query. `credit` is store credit in cents.
USERS = [
    # username, password, role, credit, email
    ("sam", "autumn2021", "customer", 5000, "sam@greenpantry.example"),
    ("mallory", "sunflower", "customer", 5000, "mallory@coastdeli.example"),
    ("warehouse", "butterfly", "staff", 0, "warehouse@northwind.example"),
    ("root", "s4ltp0rk!reserve", "admin", 0, "root@northwind.example"),
]


def db():
    conn = sqlite3.connect(DB_PATH)
    # sqlmap tests for a delay by asking SQLite for 250 MB of random text, more than the whole room has.
    # Past this limit it gets an SQL error instead, and the room stays up.
    conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
    conn.row_factory = sqlite3.Row
    return conn


def hash_pw(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def init_db(idor_note: str, sqli_secret: str) -> None:
    """A fresh database every time the container starts. `idor_note` goes on another customer's order
    (the IDOR flag) and `sqli_secret` into a staff-only table the search must not reach (the SQLi flag)."""
    conn = db()
    conn.executescript(
        """
        DROP TABLE IF EXISTS order_lines;
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS vault;
        DROP TABLE IF EXISTS users;
        DROP TABLE IF EXISTS products;

        CREATE TABLE users (
            id INTEGER PRIMARY KEY, username TEXT UNIQUE, password_hash TEXT,
            role TEXT, credit_cents INTEGER NOT NULL DEFAULT 0, email TEXT, name TEXT
        );
        CREATE TABLE products (
            slug TEXT PRIMARY KEY, name TEXT, price_cents INTEGER, origin TEXT, blurb TEXT, members_only INTEGER
        );
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY, user_id INTEGER, placed TEXT, total_cents INTEGER, note TEXT
        );
        CREATE TABLE order_lines (
            order_id INTEGER, slug TEXT, name TEXT, qty INTEGER, price_cents INTEGER
        );
        -- Staff keys and codes. The product search must never reach this table.
        CREATE TABLE vault (id INTEGER PRIMARY KEY, label TEXT, secret TEXT);
        """
    )
    for slug, name, price, origin, blurb, members in PRODUCTS:
        conn.execute("INSERT INTO products VALUES (?, ?, ?, ?, ?, ?)", (slug, name, price, origin, blurb, int(members)))
    for username, password, role, credit, email in USERS:
        conn.execute(
            "INSERT INTO users (username, password_hash, role, credit_cents, email, name) VALUES (?, ?, ?, ?, ?, ?)",
            (username, hash_pw(password), role, credit, email, username.title()),
        )
    conn.execute("INSERT INTO vault (label, secret) VALUES (?, ?)", ("warehouse master code", sqli_secret))

    # An older order that belongs to mallory, not to the new player. Its note carries the IDOR flag.
    mallory = conn.execute("SELECT id FROM users WHERE username = 'mallory'").fetchone()["id"]
    cur = conn.execute("INSERT INTO orders (user_id, placed, total_cents, note) VALUES (?, ?, ?, ?)",
                       (mallory, "2026-11-30 09:14", 3600, idor_note))
    order_id = cur.lastrowid
    conn.execute("INSERT INTO order_lines VALUES (?, 'olives', 'Kalamata Olives', 2, 1100)", (order_id,))
    conn.execute("INSERT INTO order_lines VALUES (?, 'honey', 'Wildflower Honey', 1, 1300)", (order_id,))

    conn.commit()
    conn.close()


def money(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100}.{cents % 100:02d}"
