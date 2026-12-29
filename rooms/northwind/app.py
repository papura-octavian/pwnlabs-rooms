"""Northwind Traders customer portal: a whole site with twelve weaknesses, one per flag.

Each flag is read once from the environment (PWNLABS_FLAG_<KEY>, different for every lab) and placed where
it is earned, the way the real world leaks a secret: in a file, a database row, a signed token, a response.
Nothing lists the flags to the player; this room hides them (room.json "hiddenFlags"), so the site looks
like a plain product and the player has to find each door.

The weaknesses, from the front of the house to the back:
  recon       robots.txt points at an old /legacy/ folder that was never removed
  idor        an order can be read by its number, with no check of who owns it
  sqli        the product search builds its SQL by hand, so it reaches a staff-only table
  traversal   the download link joins a filename with no care, so ../ leaves the files folder
  ssrf        the image preview fetches any URL, including the server's own loopback
  logic       the cart trusts the quantity, so a negative line pays for an expensive one
  cookie      an old "remember me" cookie is signed with a secret that was never changed
  massassign  the profile form writes every field it is given, the account's role included
  jwt         the /admin area trusts the role written in the session token, not the account
  cmdi        a staff diagnostics tool pastes the host into a shell command
  ssti        a staff report builds a template out of the title the user typed
  xss         a customer message is shown to staff unescaped; a staff browser reads it
"""
import configparser
import hashlib
import hmac
import json
import os
import pathlib
import secrets
import subprocess
import threading
import time
import urllib.request
from base64 import urlsafe_b64decode, urlsafe_b64encode
from datetime import datetime, timezone

import jwt
from flask import (Flask, Response, abort, make_response, redirect, render_template, render_template_string,
                   request, send_from_directory, session, url_for)
from jinja2 import DictLoader
from markupsafe import Markup

import shop
from shop import BASE, db, money

# The flags, taken out of the environment so a stray `env` or /proc read cannot find them.
FLAGS = {key: os.environ.pop("PWNLABS_FLAG_" + key.upper(), "pwnlabs{local_%s}" % key) for key in (
    "recon", "idor", "sqli", "traversal", "ssrf", "logic", "cookie", "massassign", "jwt", "cmdi", "ssti", "xss")}

# Two secrets a real site would keep out of reach. They are weak on purpose: the signing key is a rockyou
# word (so it can be cracked from a token), and the cookie key was left at its default (so it can be guessed).
# Both are also written into config.ini below, which the path-traversal flag lets you read.
JWT_SECRET = "butterfly"
COOKIE_SECRET = "changeme"

# Only the server itself, calling its own loopback, is "internal". A request coming through the lab gateway
# has the gateway's address, never 127.0.0.1, so the SSRF has to make the server fetch its own address.
LOOPBACK = {"127.0.0.1", "::1"}

# The clerk (pwnlabs/page-reader) opens new customer messages in a real browser. This secret address makes
# that browser a staff member; nobody is told it, so only the server can hand it to the clerk.
BOT_TOKEN = secrets.token_urlsafe(24)

# The newest beacon left by a script running in someone's browser, shown back on /beacon.
beacon = {"data": ""}
new_message = threading.Event()


def write_disk() -> None:
    """Lays out /tmp/northwind: the database, the config with the secrets, the public downloads, the ops
    note the diagnostics tool can reach, and the old /legacy folder robots.txt forgot about."""
    base = pathlib.Path(BASE)
    (base / "files").mkdir(parents=True, exist_ok=True)
    (base / "legacy").mkdir(parents=True, exist_ok=True)

    config = configparser.ConfigParser()
    config["auth"] = {
        "jwt_secret": JWT_SECRET,
        "cookie_secret": COOKIE_SECRET,
        "note": f"Do not commit this file. Old backup marker: {FLAGS['traversal']}",
    }
    with (base / "config.ini").open("w") as handle:
        config.write(handle)

    (base / "files" / "receipt-sample.txt").write_text(
        "Northwind Traders\nSample receipt\nThank you for your order.\n")
    (base / "files" / "terms.txt").write_text(
        "Northwind Traders trade terms. Net 30. Goods remain our property until paid in full.\n")

    # The diagnostics tool runs commands in this folder, so a command injected into it can read this note.
    (base / "notes.txt").write_text(
        f"Warehouse ops. On-call pager PIN for the night shift: {FLAGS['cmdi']}\n")

    (base / "legacy" / "CHANGELOG.txt").write_text(
        "Northwind portal, old change log (pre-launch).\n"
        "2019-03  first version of the customer portal\n"
        "2020-07  added the staff warehouse tools at /staff\n"
        "2021-02  moved secrets into config.ini (remember to block /legacy before launch!)\n"
        f"2021-02  launch sign-off code: {FLAGS['recon']}\n")


app = Flask("northwind", root_path=os.getcwd())
app.secret_key = secrets.token_hex(32)  # signs the Flask session (the cart); random, so it cannot be forged
app.config["MAX_CONTENT_LENGTH"] = 2_000_000
# A plausible place for a key, which the report tool leaks through template injection.
app.config["WAREHOUSE_REPORT_KEY"] = FLAGS["ssti"]
app.jinja_env.filters["money"] = money


# --------------------------------------------------------------------------- who is signed in ---
def current():
    """The signed-in user from the session token, as {id, name, role, bot}, or None. The token is trusted
    for the account's role; that is the /admin weakness. Staff pages instead read the role from the
    database, so changing your own role there (the mass-assignment weakness) is enough for /staff."""
    token = request.cookies.get("sid", "")
    try:
        claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        uid = claims.get("sub")
        return {"id": int(uid) if isinstance(uid, str) and uid.isdigit() else uid, "name": claims.get("name"), "role": claims.get("role"), "bot": claims.get("bot", False)}
    except jwt.InvalidTokenError:
        return None


def account(user):
    if not user:
        return None
    conn = db()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
    conn.close()
    return row


def issue(user_id, name, role, bot=False):
    return jwt.encode({"sub": str(user_id), "name": name, "role": role, "bot": bot}, JWT_SECRET, algorithm="HS256")


@app.context_processor
def layout():
    user = current()
    row = account(user)
    cart = session.get("cart", {})
    return {"user": user, "me": row, "db_role": row["role"] if row else None, "cart_count": sum(cart.values())}


# ----------------------------------------------------------------------------------- the shop ---
@app.get("/")
def home():
    conn = db()
    products = conn.execute("SELECT * FROM products ORDER BY members_only, name").fetchall()
    conn.close()
    return render_template("home.html", products=products)


@app.get("/product/<slug>")
def product(slug):
    conn = db()
    row = conn.execute("SELECT * FROM products WHERE slug = ?", (slug,)).fetchone()
    conn.close()
    if not row:
        abort(404)
    return render_template("product.html", p=row)


@app.get("/search")
def search():
    q = request.args.get("q", "")
    rows, error = [], None
    if q:
        conn = db()
        try:
            # Built by hand instead of with a parameter: this is where a search term becomes SQL.
            rows = conn.execute(
                "SELECT slug, name, price_cents FROM products WHERE name LIKE '%" + q + "%' ORDER BY name"
            ).fetchall()
        except Exception as problem:  # a broken injection should show its error, like a careless site
            error = str(problem)
        finally:
            conn.close()
    return render_template("search.html", q=q, rows=rows, error=error)


# ------------------------------------------------------------------------------------- the cart ---
@app.post("/cart/add")
def cart_add():
    slug = request.form.get("slug", "")
    conn = db()
    exists = conn.execute("SELECT 1 FROM products WHERE slug = ?", (slug,)).fetchone()
    conn.close()
    if not exists:
        abort(404)
    try:
        qty = int(request.form.get("qty", "1"))
    except ValueError:
        qty = 1
    cart = dict(session.get("cart", {}))
    # The quantity is trusted as given: no lower bound, so it can be negative.
    cart[slug] = cart.get(slug, 0) + qty
    if cart[slug] == 0:
        cart.pop(slug, None)
    session["cart"] = cart
    return redirect(url_for("cart"))


@app.get("/cart")
def cart():
    conn = db()
    lines, total = [], 0
    for slug, qty in session.get("cart", {}).items():
        row = conn.execute("SELECT * FROM products WHERE slug = ?", (slug,)).fetchone()
        if row:
            line_total = row["price_cents"] * qty
            total += line_total
            lines.append({"slug": slug, "name": row["name"], "qty": qty, "price": row["price_cents"], "total": line_total})
    conn.close()
    return render_template("cart.html", lines=lines, total=total)


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    user = current()
    if not user:
        return redirect(url_for("login", next="/checkout"))
    me = account(user)
    conn = db()
    lines, total, has_reserve = [], 0, False
    for slug, qty in session.get("cart", {}).items():
        row = conn.execute("SELECT * FROM products WHERE slug = ?", (slug,)).fetchone()
        if row:
            total += row["price_cents"] * qty
            has_reserve = has_reserve or row["members_only"]
            lines.append({"slug": slug, "name": row["name"], "qty": qty, "price": row["price_cents"]})

    if request.method == "POST":
        if not lines:
            conn.close()
            return redirect(url_for("cart"))
        # The only checks are that the total is not negative and fits your store credit. A clever cart can
        # bring the total of an expensive order down to a few cents with a negative line.
        if total < 0:
            conn.close()
            return render_template("checkout.html", lines=lines, total=total, me=me, error="The total cannot be negative.")
        if total > me["credit_cents"]:
            conn.close()
            return render_template("checkout.html", lines=lines, total=total, me=me,
                                   error="That is more than your store credit.")
        note = ""
        if has_reserve:
            note = f"The Vintage Port 1983 is trade-reserve only and should never fit a new account's credit. {FLAGS['logic']}"
        cur = conn.execute("INSERT INTO orders (user_id, placed, total_cents, note) VALUES (?, ?, ?, ?)",
                           (me["id"], datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), total, note))
        order_id = cur.lastrowid
        for line in lines:
            conn.execute("INSERT INTO order_lines VALUES (?, ?, ?, ?, ?)",
                        (order_id, line["slug"], line["name"], line["qty"], line["price"]))
        conn.execute("UPDATE users SET credit_cents = credit_cents - ? WHERE id = ?", (total, me["id"]))
        conn.commit()
        conn.close()
        session["cart"] = {}
        return redirect(url_for("order", order_id=order_id))

    conn.close()
    return render_template("checkout.html", lines=lines, total=total, me=me, error=None)


@app.get("/orders")
def orders():
    user = current()
    if not user:
        return redirect(url_for("login", next="/orders"))
    conn = db()
    rows = conn.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC", (user["id"],)).fetchall()
    conn.close()
    return render_template("orders.html", orders=rows)


@app.get("/orders/<int:order_id>")
def order(order_id):
    user = current()
    if not user:
        return redirect(url_for("login", next=f"/orders/{order_id}"))
    conn = db()
    row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    # The order is loaded by its number only; nobody checks that it belongs to you.
    lines = conn.execute("SELECT * FROM order_lines WHERE order_id = ?", (order_id,)).fetchall()
    conn.close()
    if not row:
        abort(404)
    return render_template("order.html", order=row, lines=lines)


# ------------------------------------------------------------------------------- accounts ---
@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()[:32]
        password = request.form.get("password", "")
        if not username.isalnum() or len(username) < 3 or len(password) < 4:
            error = "Pick a name of at least three letters or digits and a password of at least four characters."
        else:
            conn = db()
            if conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
                error = "That name is taken."
            else:
                # A new trade account starts with $50 of store credit to try the portal.
                conn.execute("INSERT INTO users (username, password_hash, role, credit_cents, email, name) "
                             "VALUES (?, ?, 'customer', 5000, '', ?)", (username, shop.hash_pw(password), username.title()))
                conn.commit()
                row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
                conn.close()
                return _sign_in(row, request.args.get("next", "/"))
            conn.close()
    return render_template("register.html", error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        conn = db()
        # A parameterised query: the login is not the way in.
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()
        if row and shop.bcrypt.checkpw(password.encode(), row["password_hash"].encode()):
            return _sign_in(row, request.args.get("next", "/"), remember=request.form.get("remember"))
        error = "That name and password do not match an account."
    return render_template("login.html", error=error)


def _sign_in(row, where, remember=False):
    page = make_response(redirect(where if where.startswith("/") else "/"))
    page.set_cookie("sid", issue(row["id"], row["name"], row["role"]), httponly=True, samesite="Lax")
    if remember:
        page.set_cookie("remember", remember_cookie(row["username"], vip=False), httponly=True, samesite="Lax")
    return page


@app.get("/logout")
def logout():
    page = make_response(redirect("/"))
    page.delete_cookie("sid")
    page.delete_cookie("remember")
    session["cart"] = {}
    return page


@app.route("/account", methods=["GET", "POST"])
def account_page():
    user = current()
    if not user:
        return redirect(url_for("login", next="/account"))
    saved = False
    if request.method == "POST":
        conn = db()
        # The form is written field by field onto the account. It is meant for the name and email, but it
        # writes whatever columns it is handed, so a "role" field here changes what the account may do.
        columns = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
        for field, value in request.form.items():
            if field in columns and field not in ("id", "password_hash"):
                conn.execute(f"UPDATE users SET {field} = ? WHERE id = ?", (value, user["id"]))
        conn.commit()
        conn.close()
        saved = True
    return render_template("account.html", me=account(user), saved=saved)


# ------------------------------------------------------------------- remember-me cookie (/vip) ---
def remember_cookie(username, vip):
    body = urlsafe_b64encode(json.dumps({"user": username, "vip": vip}).encode()).decode()
    mac = hmac.new(COOKIE_SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{mac}"


def read_remember(raw):
    try:
        body, mac = raw.rsplit(".", 1)
        if not hmac.compare_digest(mac, hmac.new(COOKIE_SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()):
            return None
        return json.loads(urlsafe_b64decode(body))
    except (ValueError, TypeError):
        return None


@app.get("/vip")
def vip():
    data = read_remember(request.cookies.get("remember", ""))
    flag = FLAGS["cookie"] if data and data.get("vip") else None
    return render_template("vip.html", data=data, flag=flag)


# --------------------------------------------------------------------------- image preview (SSRF) ---
@app.route("/preview", methods=["GET", "POST"])
def preview():
    url = request.values.get("url", "")
    body, error = None, None
    if url:
        try:
            # Any URL is fetched, with no check of where it points: the server will fetch its own address.
            with urllib.request.urlopen(url, timeout=4) as answer:
                body = answer.read(4096).decode("utf-8", "replace")
        except Exception as problem:
            error = str(problem)
    return render_template("preview.html", url=url, body=body, error=error)


@app.get("/internal/pricing")
def internal_pricing():
    # Only the server itself, over loopback, is allowed here. Everyone else comes through the gateway.
    if request.remote_addr not in LOOPBACK:
        abort(403)
    return Response(f"internal pricing service\nwholesale signing key: {FLAGS['ssrf']}\n", mimetype="text/plain")


# ------------------------------------------------------------------------------- downloads (traversal) ---
@app.get("/download")
def download():
    name = request.args.get("file", "")
    # The filename is joined to the folder with no care, so ../ climbs out of it.
    path = os.path.normpath(os.path.join(BASE, "files", name))
    if not os.path.isfile(path):
        abort(404)
    folder, filename = os.path.split(path)
    return send_from_directory(folder, filename, as_attachment=True)


@app.get("/legacy/<path:name>")
def legacy(name):
    return send_from_directory(os.path.join(BASE, "legacy"), name)


@app.get("/robots.txt")
def robots():
    return Response("User-agent: *\nDisallow: /legacy/\nDisallow: /staff/\n", mimetype="text/plain")


# ------------------------------------------------------------------------------- admin (JWT) ---
@app.get("/admin")
def admin():
    user = current()
    # The admin area trusts the role written inside the session token.
    if not user or user.get("role") != "admin":
        return render_template("admin.html", flag=None)
    return render_template("admin.html", flag=FLAGS["jwt"])


# ------------------------------------------------------------------------------- staff area ---
def staff_user():
    """The staff tools accept either an account whose database role is staff/admin, or a session token that
    carries a staff/admin role (that is how the admin token and the on-call clerk reach them)."""
    user = current()
    row = account(user)
    if (row and row["role"] in ("staff", "admin")) or (user and user.get("role") in ("staff", "admin")):
        return user, row
    return None, None


@app.get("/staff")
def staff():
    user, _ = staff_user()
    if not user:
        return render_template("staff.html", allowed=False, flag=None)
    return render_template("staff.html", allowed=True, flag=FLAGS["massassign"])


@app.route("/staff/tools", methods=["GET", "POST"])
def staff_tools():
    user, _ = staff_user()
    if not user:
        abort(403)
    output, host = None, ""
    if request.method == "POST":
        host = request.form.get("host", "")
        # The host is pasted straight into a shell command. The command runs in the ops folder.
        done = subprocess.run("nslookup " + host, shell=True, capture_output=True, text=True, cwd=BASE, timeout=10)
        output = done.stdout + done.stderr
    return render_template("tools.html", output=output, host=host)


@app.get("/staff/report")
def staff_report():
    user, _ = staff_user()
    if not user:
        abort(403)
    title = request.args.get("title", "Weekly summary")
    # The report title is built into a template and rendered, so a title can be a template of its own.
    heading = render_template_string("<h2>Report: " + title + "</h2>")
    return render_template("report.html", heading=Markup(heading), title=title)


@app.get("/staff/pager")
def staff_pager():
    user, _ = staff_user()
    if not user:
        abort(403)
    # The pager secret is bound to the on-call device (the token carries "bot"). A staff member on another
    # device sees nothing, so this one is reached only by a script running inside the on-call browser.
    if not user.get("bot"):
        return Response("The pager code is shown only on the on-call device.", mimetype="text/plain")
    return Response(f"On-call pager, staff channel key: {FLAGS['xss']}\n", mimetype="text/plain")


@app.get("/staff/messages")
def staff_messages():
    user, _ = staff_user()
    if not user:
        abort(403)
    # The customer messages are rendered as given. A message is HTML to the staff browser.
    items = [Markup(f'<li><b>{m["name"]}</b>: {m["body"]}</li>') for m in MESSAGES[-20:]]
    return render_template("messages.html", items=items)


@app.get("/staff/preview/<token>")
def staff_preview(token):
    # Only the clerk's browser is sent here, with the secret token, to look at the newest messages.
    if not secrets.compare_digest(token, BOT_TOKEN):
        abort(404)
    page = make_response(redirect("/staff/messages"))
    page.set_cookie("sid", issue(0, "Clerk", "staff", bot=True), httponly=True, samesite="Lax")
    return page


# ------------------------------------------------------------------------- contact + the clerk (XSS) ---
MESSAGES: list[dict] = []


@app.route("/contact", methods=["GET", "POST"])
def contact():
    sent = False
    if request.method == "POST":
        name = request.form.get("name", "").strip()[:60] or "A customer"
        body = request.form.get("message", "").strip()[:4000]
        if body:
            MESSAGES.append({"name": name, "body": body})
            del MESSAGES[:-40]
            new_message.set()  # wake the clerk, who reads new messages in a real browser
            sent = True
    return render_template("contact.html", sent=sent)


@app.get("/beacon")
def beacon_page():
    # A script running in a browser can leave data here; it is shown back in plain text.
    data = request.args.get("d")
    if data is not None:
        beacon["data"] = data[:4000]
        return Response("ok", mimetype="text/plain")
    return Response(beacon["data"] or "(nothing yet)", mimetype="text/plain")


def clerk_reads():
    """When a customer leaves a message, the clerk opens the staff message list in a real browser."""
    reader = os.environ.get("CLERK_URL", "http://clerk:9000/visit")
    room_url = os.environ.get("ROOM_URL", "http://room:8090")
    while True:
        new_message.wait()
        new_message.clear()
        body = json.dumps({"url": f"{room_url}/staff/preview/{BOT_TOKEN}"}).encode()
        try:
            urllib.request.urlopen(urllib.request.Request(reader, body, {"Content-Type": "application/json"}), timeout=60).close()
        except OSError as problem:
            print("the clerk could not read the messages:", problem, flush=True)


@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403, message="This page is for Northwind staff."), 403


@app.errorhandler(404)
def missing(_):
    return render_template("error.html", code=404, message="No such page."), 404


# --------------------------------------------------------------------------------- templates ---
LAYOUT = """<!doctype html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width, initial-scale=1"><title>{% block title %}Northwind Traders{% endblock %}</title>
<style>
:root{--ink:#22303a;--sea:#1d6a73;--sea2:#15525a;--line:#d9e2e4;--bg:#f4f7f7;--warn:#b23b2e}
*{box-sizing:border-box}body{margin:0;font:16px/1.55 "Segoe UI",system-ui,sans-serif;color:var(--ink);background:var(--bg)}
a{color:var(--sea2)}header.top{background:var(--sea);color:#fff}
.bar{max-width:1000px;margin:0 auto;display:flex;align-items:center;gap:22px;padding:14px 20px}
.bar a{color:#fff;text-decoration:none}.bar .brand{font-weight:700;font-size:20px;letter-spacing:.3px}
.bar .grow{flex:1}.bar form{display:flex}.bar input{border:0;border-radius:4px 0 0 4px;padding:7px 10px}
.bar button{border:0;background:var(--sea2);color:#fff;border-radius:0 4px 4px 0;padding:7px 12px;cursor:pointer}
main{max-width:1000px;margin:0 auto;padding:26px 20px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:18px}
.card{background:#fff;border:1px solid var(--line);border-radius:8px;padding:16px}
.card h3{margin:.2em 0}.price{color:var(--sea2);font-weight:700;font-size:19px}
.badge{display:inline-block;background:#efe3c4;color:#6b5420;border-radius:4px;font-size:12px;padding:2px 7px;margin-left:6px}
.btn{display:inline-block;background:var(--sea2);color:#fff;border:0;border-radius:5px;padding:9px 16px;cursor:pointer;text-decoration:none;font:inherit}
.btn.ghost{background:#fff;color:var(--sea2);border:1px solid var(--sea2)}
table{width:100%;border-collapse:collapse}th,td{border-bottom:1px solid var(--line);padding:9px 8px;text-align:left}
label{display:block;margin:12px 0 4px;font-weight:600}input[type=text],input[type=password],input[type=number],input[type=email],textarea{
width:100%;padding:9px;border:1px solid var(--line);border-radius:5px;font:inherit}
.panel{background:#fff;border:1px solid var(--line);border-radius:8px;padding:20px;max-width:560px}
.note{background:#eef5f5;border-left:4px solid var(--sea);padding:10px 14px;border-radius:4px}
.warn{background:#fbeae7;border-left:4px solid var(--warn);padding:10px 14px;border-radius:4px}
pre{background:#10231f;color:#d7f0e8;padding:14px;border-radius:6px;overflow:auto}
footer{max-width:1000px;margin:20px auto;padding:0 20px;color:#6b7b80;font-size:14px}
.muted{color:#6b7b80}
</style></head><body>
<header class=top><div class=bar>
<a class=brand href="/">Northwind&nbsp;Traders</a>
<a href="/">Catalogue</a><a href="/orders">My orders</a><a href="/contact">Contact</a>
<span class=grow></span>
<form action="/search"><input name=q placeholder="Search the catalogue" value=""><button>Search</button></form>
{% if user %}<a href="/account">{{ user.name }}</a>{% if db_role in ['staff','admin'] %}<a href="/staff">Staff</a>{% endif %}<a href="/logout">Sign out</a>
{% else %}<a href="/login">Sign in</a>{% endif %}
<a href="/cart">Cart{% if cart_count %} ({{ cart_count }}){% endif %}</a>
</div></header><main>{% block body %}{% endblock %}</main>
<footer>Northwind Traders Ltd — wholesale food &amp; drink since 1994. <!-- TODO before launch: block /legacy/, rotate config.ini --></footer>
</body></html>"""

TEMPLATES = {
    "layout.html": LAYOUT,
    "home.html": """{% extends 'layout.html' %}{% block body %}
<h1>Trade catalogue</h1><p class=muted>Sign in with your trade account to order. New here? <a href="/register">Open an account</a> — it starts with $50 of store credit to try the portal.</p>
<div class=grid>{% for p in products %}
<div class=card><h3><a href="/product/{{ p['slug'] }}">{{ p['name'] }}</a>{% if p['members_only'] %}<span class=badge>Reserve</span>{% endif %}</h3>
<p class=muted>{{ p['origin'] }}</p><p>{{ p['blurb'] }}</p><p class=price>{{ p['price_cents'] | money }}</p></div>{% endfor %}</div>
{% endblock %}""",
    "product.html": """{% extends 'layout.html' %}{% block title %}{{ p['name'] }}{% endblock %}{% block body %}
<p><a href="/">&larr; Catalogue</a></p><h1>{{ p['name'] }}{% if p['members_only'] %}<span class=badge>Reserve</span>{% endif %}</h1>
<p class=muted>From {{ p['origin'] }}</p><p>{{ p['blurb'] }}</p><p class=price>{{ p['price_cents'] | money }}</p>
<form action="/cart/add" method=post><input type=hidden name=slug value="{{ p['slug'] }}">
<label>Quantity</label><input type=number name=qty value=1 style="max-width:120px">
<p><button class=btn>Add to cart</button></p></form>
<p class=muted>Trade buyers can preview a product photo from a supplier link: <a href="/preview">image preview tool</a>.</p>
{% endblock %}""",
    "search.html": """{% extends 'layout.html' %}{% block body %}
<h1>Search</h1><form action="/search"><input type=text name=q value="{{ q }}" placeholder="olives, coffee..."><button class=btn>Search</button></form>
{% if error %}<p class=warn>Search error: {{ error }}</p>{% endif %}
{% if q and not error %}<p class=muted>{{ rows|length }} result(s) for "{{ q }}".</p>
<table><tr><th>Name</th><th>Price</th></tr>{% for r in rows %}<tr><td>{{ r['name'] }}</td><td>{{ r['price_cents'] | money }}</td></tr>{% endfor %}</table>{% endif %}
{% endblock %}""",
    "cart.html": """{% extends 'layout.html' %}{% block body %}
<h1>Your cart</h1>{% if not lines %}<p class=muted>Your cart is empty.</p>{% else %}
<table><tr><th>Item</th><th>Qty</th><th>Price</th><th>Line total</th></tr>
{% for l in lines %}<tr><td>{{ l['name'] }}</td><td>{{ l['qty'] }}</td><td>{{ l['price'] | money }}</td><td>{{ l['total'] | money }}</td></tr>{% endfor %}
<tr><th colspan=3>Total</th><th>{{ total | money }}</th></tr></table>
<p><a class=btn href="/checkout">Checkout</a></p>{% endif %}
<p class=muted>Add items from the <a href="/">catalogue</a>.</p>
{% endblock %}""",
    "checkout.html": """{% extends 'layout.html' %}{% block body %}
<h1>Checkout</h1>{% if error %}<p class=warn>{{ error }}</p>{% endif %}
<div class=panel><table>{% for l in lines %}<tr><td>{{ l['name'] }}</td><td>{{ l['qty'] }}</td><td>{{ (l['price'] * l['qty']) | money }}</td></tr>{% endfor %}
<tr><th>Total</th><th></th><th>{{ total | money }}</th></tr></table>
<p class=muted>Store credit: {{ me['credit_cents'] | money }}</p>
<form method=post><button class=btn>Place order</button></form></div>
{% endblock %}""",
    "orders.html": """{% extends 'layout.html' %}{% block body %}
<h1>My orders</h1>{% if not orders %}<p class=muted>No orders yet.</p>{% else %}<table><tr><th>#</th><th>Placed</th><th>Total</th></tr>
{% for o in orders %}<tr><td><a href="/orders/{{ o['id'] }}">{{ o['id'] }}</a></td><td>{{ o['placed'] }}</td><td>{{ o['total_cents'] | money }}</td></tr>{% endfor %}</table>{% endif %}
{% endblock %}""",
    "order.html": """{% extends 'layout.html' %}{% block body %}
<p><a href="/orders">&larr; My orders</a></p><h1>Order #{{ order['id'] }}</h1><p class=muted>Placed {{ order['placed'] }}</p>
<table><tr><th>Item</th><th>Qty</th><th>Price</th></tr>{% for l in lines %}<tr><td>{{ l['name'] }}</td><td>{{ l['qty'] }}</td><td>{{ l['price_cents'] | money }}</td></tr>{% endfor %}
<tr><th>Total</th><th></th><th>{{ order['total_cents'] | money }}</th></tr></table>
{% if order['note'] %}<p class=note>{{ order['note'] }}</p>{% endif %}
{% endblock %}""",
    "register.html": """{% extends 'layout.html' %}{% block body %}
<div class=panel><h1>Open a trade account</h1>{% if error %}<p class=warn>{{ error }}</p>{% endif %}
<form method=post><label>Account name</label><input type=text name=username autofocus>
<label>Password</label><input type=password name=password>
<p><button class=btn>Create account</button></p></form><p class=muted>Already have one? <a href="/login">Sign in</a>.</p></div>
{% endblock %}""",
    "login.html": """{% extends 'layout.html' %}{% block body %}
<div class=panel><h1>Sign in</h1>{% if error %}<p class=warn>{{ error }}</p>{% endif %}
<form method=post><label>Account name</label><input type=text name=username autofocus>
<label>Password</label><input type=password name=password>
<label style="font-weight:400"><input type=checkbox name=remember value=1 style="width:auto"> Remember me on this device</label>
<p><button class=btn>Sign in</button></p></form><p class=muted>New buyer? <a href="/register">Open an account</a>.</p></div>
{% endblock %}""",
    "account.html": """{% extends 'layout.html' %}{% block body %}
<div class=panel><h1>Your account</h1>{% if saved %}<p class=note>Saved.</p>{% endif %}
<form method=post><label>Display name</label><input type=text name=name value="{{ me['name'] }}">
<label>Email</label><input type=email name=email value="{{ me['email'] }}">
<p><button class=btn>Save</button></p></form>
<p class=muted>Account: {{ me['username'] }} &middot; role: {{ me['role'] }} &middot; store credit {{ me['credit_cents'] | money }}</p></div>
{% endblock %}""",
    "vip.html": """{% extends 'layout.html' %}{% block body %}
<h1>Trade VIP lounge</h1>{% if flag %}<p class=note>Welcome back, VIP buyer. Reserve allocation code: {{ flag }}</p>
{% else %}<p class=muted>This lounge is for VIP buyers. Your device is not remembered as one{% if data %} (remembered as {{ data['user'] }}, vip={{ data['vip'] }}){% endif %}.</p>{% endif %}
{% endblock %}""",
    "preview.html": """{% extends 'layout.html' %}{% block body %}
<h1>Supplier image preview</h1><p class=muted>Paste a supplier's image URL; the server fetches it and shows what came back.</p>
<form method=post><label>Image URL</label><input type=text name=url value="{{ url }}" placeholder="http://supplier.example/photo.jpg"><p><button class=btn>Fetch</button></p></form>
{% if error %}<p class=warn>Could not fetch: {{ error }}</p>{% endif %}{% if body is not none %}<h3>What came back</h3><pre>{{ body }}</pre>{% endif %}
{% endblock %}""",
    "contact.html": """{% extends 'layout.html' %}{% block body %}
<div class=panel><h1>Contact the warehouse</h1><p class=muted>Leave a message and a member of staff will read it shortly.</p>
{% if sent %}<p class=note>Thank you, your message was sent to the staff.</p>{% endif %}
<form method=post><label>Your name</label><input type=text name=name><label>Message</label><textarea name=message rows=5></textarea>
<p><button class=btn>Send</button></p></form></div>
{% endblock %}""",
    "staff.html": """{% extends 'layout.html' %}{% block body %}
<h1>Staff warehouse</h1>{% if not allowed %}<p class=warn>Staff only. Your account is not a staff account.</p>
{% else %}<p class=note>Welcome to the warehouse tools. Staff onboarding token: {{ flag }}</p>
<ul><li><a href="/staff/messages">Customer messages</a></li><li><a href="/staff/tools">Network diagnostics</a></li>
<li><a href="/staff/report">Reports</a></li><li><a href="/staff/pager">On-call pager</a></li></ul>{% endif %}
{% endblock %}""",
    "tools.html": """{% extends 'layout.html' %}{% block body %}
<h1>Network diagnostics</h1><p class=muted>Look up a warehouse host. Logs stay in this ops folder.</p>
<form method=post><label>Host</label><input type=text name=host value="{{ host }}" placeholder="dc1.northwind.internal"><p><button class=btn>Look up</button></p></form>
{% if output is not none %}<h3>Output</h3><pre>{{ output }}</pre>{% endif %}
{% endblock %}""",
    "report.html": """{% extends 'layout.html' %}{% block body %}
<p><a href="/staff">&larr; Staff</a></p>{{ heading }}
<form><label>Report title</label><input type=text name=title value="{{ title }}"><p><button class=btn>Build report</button></p></form>
<p class=muted>Northwind weekly report builder.</p>
{% endblock %}""",
    "messages.html": """{% extends 'layout.html' %}{% block body %}
<h1>Customer messages</h1><ul>{% for item in items %}{{ item }}{% endfor %}</ul>
{% endblock %}""",
    "admin.html": """{% extends 'layout.html' %}{% block body %}
<h1>Administration</h1>{% if flag %}<p class=note>Signed in as an administrator. Master console key: {{ flag }}</p>
{% else %}<p class=warn>Administrators only. Your session token does not carry the administrator role.</p>{% endif %}
{% endblock %}""",
    "error.html": """{% extends 'layout.html' %}{% block title %}{{ code }}{% endblock %}{% block body %}
<h1>{{ code }}</h1><p class=muted>{{ message }}</p><p><a href="/">Back to the catalogue</a></p>
{% endblock %}""",
}
app.jinja_loader = DictLoader(TEMPLATES)


if __name__ == "__main__":
    write_disk()
    shop.init_db(idor_note=f"Leave the olives with the neighbour. Door code {FLAGS['idor']}.", sqli_secret=FLAGS["sqli"])
    threading.Thread(target=clerk_reads, daemon=True).start()
    app.run(host="0.0.0.0", port=8090, threaded=True)
