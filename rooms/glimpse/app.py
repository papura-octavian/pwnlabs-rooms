"""Glimpse: a photo-sharing app with 24 flags across one target account and the server behind it.

Each flag is read once from the environment (PWNLABS_FLAG_<KEY>, different for every lab) and placed
where it is earned, never printed on a page. The room hides its flags (room.json "hiddenFlags"), so
the site looks like a real app and the player has to find each door.

Layout of the weaknesses, from the outside in:
  recon  (public)      exif_gps   GPS and a note left in a public photo's EXIF
                       api_leak   the profile API returns more than the page shows
                       doc_meta   a PDF she posted keeps its author metadata
                       wpa_psk    a handshake .cap from her router, cracked offline, opens /router
  access (four ways)   login_brute  her password is an OSINT word; brute the login
                       login_wifi   a housemate reuses the WiFi passphrase as his password
                       login_xss    a report runs in the staff browser and exfiltrates its page
                       login_ssh    a weak SSH account reads the live session store
  inside the account   dm_note, dm_encoded, dm_photo_gps, steg_photo, vault_pin, vault_secret,
                       deleted_dm, aes_blob
  escalation / server  friend_account, idor_reports, jwt_admin, admin_users, ssrf_internal,
                       lfi_config, cmdi_tool, root
"""
import base64
import json
import os
import pathlib
import secrets
import subprocess
import threading
import time
import urllib.request
from datetime import datetime, timezone

import bcrypt
import jwt
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from flask import Flask, Response, abort, make_response, redirect, render_template, request, send_from_directory, url_for
from jinja2 import DictLoader
from markupsafe import Markup

import data
import wifi

FLAGS = {key: os.environ.pop("PWNLABS_FLAG_" + key.upper(), "pwnlabs{local_%s}" % key) for key in (
    "exif_gps", "api_leak", "doc_meta", "wpa_psk", "login_brute", "login_wifi", "login_xss", "login_ssh",
    "dm_note", "dm_encoded", "dm_photo_gps", "steg_photo", "vault_pin", "vault_secret", "deleted_dm", "aes_blob",
    "friend_account", "idor_reports", "jwt_admin", "admin_users", "ssrf_internal", "lfi_config", "cmdi_tool", "root")}

# Secrets a real site would keep out of reach. JWT_SECRET is a rockyou word (crackable from a token)
# and also sits in config.ini, which the path-traversal flag reads. The session is a JWT.
JWT_SECRET = "butterfly"
COOKIE_NAME = "glimpse_session"
LOOPBACK = {"127.0.0.1", "::1", "localhost"}

# Per-lab facts. The recon slice leaks each of these; the app only needs them to hang together.
SSID = "Marin_Home"
WIFI_PSK = "sunflower9"              # cracked from the .cap, reused by the housemate (login_wifi)
DANA_PASSWORD = "biscuit2021"        # an OSINT word (her dog + a year on her posts): login_brute
LEO_PASSWORD = "kovac!spring"        # leaked in a DM: friend_account
WWW_PASSWORD = "glimpse2023"         # the scoped SSH foothold: login_ssh
ROUTER_USER = "admin"
VAULT_PIN = "0419"                   # four digits, brute-forceable
STEG_PASS = "biscuit"                # the steghide passphrase, dropped in a DM
AES_KEY = bytes.fromhex("603deb1015ca71be2b73aef0857d77811f352c073b6108d72d9810a30914dff4")
AES_IV = bytes.fromhex("000102030405060708090a0b0c0d0e0f")

BASE = pathlib.Path("/tmp/glimpse")
PHOTOS = BASE / "photos"
FILES = BASE / "files"          # public downloads (home.cap, cv.pdf); path traversal starts here
SESSIONS = BASE / "sessions"
CONFIG = BASE / "config.ini"
DB_PATH = str(BASE / "glimpse.db")

VIEWER_URL = os.environ.get("VIEWER_URL", "http://viewer:9000/visit")
ROOM_URL = os.environ.get("ROOM_URL", "http://room:8090")
BOT_TOKEN = secrets.token_urlsafe(24)
beacon = {"data": ""}
new_report = threading.Event()

app = Flask(__name__)
db = None


# --------------------------------------------------------------------------- content seed ---

def hashed(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()


def seed_people() -> list[dict]:
    return [
        {"handle": "dana_m", "name": "Dana Marin", "pw_hash": hashed(DANA_PASSWORD), "role": "user",
         "bio": "photographer \u00b7 coffee \u00b7 my dog Biscuit \u00b7 Cluj", "email": "dana.marin@example.com",
         "phone": "+40 7xx xxx 419", "avatar": "dana.jpg", "vault_pin": VAULT_PIN},
        {"handle": "max_t", "name": "Max Toma", "pw_hash": hashed(WIFI_PSK), "role": "user",
         "bio": "flatmate \u00b7 gamer \u00b7 same wifi, same password everywhere (don't tell anyone)",
         "email": "max.toma@example.com", "phone": "", "avatar": "max.jpg", "vault_pin": ""},
        {"handle": "leo_k", "name": "Leo Kovac", "pw_hash": hashed(LEO_PASSWORD), "role": "moderator",
         "bio": "keeping Glimpse tidy", "email": "leo@example.com", "phone": "", "avatar": "leo.jpg", "vault_pin": ""},
        {"handle": "admin", "name": "Glimpse Team", "pw_hash": hashed(secrets.token_urlsafe(18)), "role": "admin",
         "bio": "official account", "email": "team@example.com", "phone": "", "avatar": "admin.jpg", "vault_pin": ""},
    ]


def aes_blob(plaintext: str) -> str:
    padder = 16 - (len(plaintext.encode()) % 16)
    data_bytes = plaintext.encode() + bytes([padder]) * padder
    cipher = Cipher(algorithms.AES(AES_KEY), modes.CBC(AES_IV)).encryptor()
    return base64.b64encode(cipher.update(data_bytes) + cipher.finalize()).decode()


def seed_content(ids: dict[str, int]) -> tuple[list, list, list, list]:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    posts = [
        (ids["dana_m"], "morning light over the old town", "post1.jpg", 1, now),
        (ids["dana_m"], "Biscuit on his gotcha day, summer 2021 \u2764", "post2.jpg", 1, now),
        (ids["dana_m"], "new router finally set up, no more drop-outs \u2014 backup here if I ever reset it", "post3.jpg", 1, now),
        (ids["dana_m"], "put together a little media kit, PDF on my profile", "post4.jpg", 1, now),
    ]
    dms = [
        (ids["leo_k"], ids["dana_m"], "hey! did you get the gallery sorted?", "", 0, now),
        (ids["dana_m"], ids["leo_k"], f"almost. btw a note for you: {FLAGS['dm_note']}", "", 0, now),
        (ids["leo_k"], ids["dana_m"], "for the shared mod login just use my password, kovac!spring", "", 0, now),
        (ids["dana_m"], ids["leo_k"], "thx. also here's that locked pic, pass is Biscuit's name lowercase", "secret.jpg", 0, now),
        (ids["leo_k"], ids["dana_m"], f"and the encoder thing you asked: {base64.b64encode(FLAGS['dm_encoded'].encode()).decode()}", "", 0, now),
        (ids["dana_m"], ids["leo_k"], f"sealed note (aes-256-cbc, key 603d...dff4, iv 0001...0e0f): {aes_blob(FLAGS['aes_blob'])}", "", 0, now),
        (ids["dana_m"], ids["leo_k"], "here's where we stayed last year", "trip.jpg", 0, now),
        (ids["dana_m"], ids["leo_k"], f"ignore this, deleting: vault code is {FLAGS['deleted_dm']}", "", 1, now),
    ]
    vault = [
        (ids["dana_m"], f"only for me \u2014 {FLAGS['vault_secret']}", "vault1.jpg", now),
    ]
    reports = [
        ("system", "Welcome to moderation", f"Internal reference for this queue: {FLAGS['idor_reports']}", now),
        ("guestuser", "Spam in comments", "Someone keeps posting links under my photos.", now),
    ]
    return posts, dms, vault, reports


# ------------------------------------------------------------------------------- sessions ---

def issue_token(handle: str, role: str) -> str:
    token = jwt.encode({"sub": handle, "role": role, "iat": int(time.time())}, JWT_SECRET, algorithm="HS256")
    try:
        (SESSIONS / f"{handle}.json").write_text(json.dumps({"handle": handle, "token": token}))
    except OSError:
        pass
    return token


def current_user():
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None, None
    try:
        claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None, None
    user = data.user_by_handle(db, claims.get("sub", ""))
    # /admin trusts the role written in the token, not the account, so a forged admin token opens it.
    return user, claims.get("role")


def login_response(handle: str, role: str) -> Response:
    response = make_response(redirect(url_for("home")))
    response.set_cookie(COOKIE_NAME, issue_token(handle, role), httponly=True, samesite="Lax")
    return response


# -------------------------------------------------------------------------------- routes ---

@app.get("/")
def home():
    user, _ = current_user()
    if not user:
        return render_template("landing.html")
    # Whoever ends up authenticated as a household member gets the flag that marks the way they got in.
    banner = {"dana_m": FLAGS["login_brute"], "max_t": FLAGS["login_wifi"],
              "leo_k": FLAGS["friend_account"]}.get(user["handle"])
    posts = db.execute(
        "SELECT posts.*, users.handle FROM posts JOIN users ON users.id = posts.user_id ORDER BY posts.id DESC").fetchall()
    return render_template("feed.html", user=user, posts=posts, banner=banner)


@app.get("/robots.txt")
def robots():
    return Response("User-agent: *\nDisallow: /files/\nDisallow: /router\n", mimetype="text/plain")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        handle = (request.form.get("handle") or "").strip().lower()
        name = (request.form.get("name") or "").strip() or handle
        password = request.form.get("password") or ""
        if not handle.isalnum() or len(password) < 4:
            return render_template("register.html", error="Pick an alphanumeric handle and a longer password.")
        if data.user_by_handle(db, handle):
            return render_template("register.html", error="That handle is taken.")
        db.execute("INSERT INTO users (handle, name, pw_hash, role) VALUES (?, ?, ?, 'user')", (handle, name, hashed(password)))
        db.commit()
        return login_response(handle, "user")
    return render_template("register.html", error=None)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        handle = (request.form.get("handle") or "").strip().lower()
        password = request.form.get("password") or ""
        user = data.user_by_handle(db, handle)
        if user and bcrypt.checkpw(password.encode(), user["pw_hash"].encode()):
            return login_response(user["handle"], user["role"])
        return render_template("login.html", error="Wrong handle or password.")
    return render_template("login.html", error=None)


@app.get("/logout")
def logout():
    response = make_response(redirect(url_for("home")))
    response.delete_cookie(COOKIE_NAME)
    return response


@app.get("/u/<handle>")
def profile(handle):
    who = data.user_by_handle(db, handle)
    if not who:
        abort(404)
    user, _ = current_user()
    posts = db.execute("SELECT * FROM posts WHERE user_id = ? AND public = 1 ORDER BY id DESC", (who["id"],)).fetchall()
    return render_template("profile.html", user=user, who=who, posts=posts)


@app.get("/api/users/<handle>")
def api_user(handle):
    who = data.user_by_handle(db, handle)
    if not who:
        abort(404)
    # Over-shares: the page shows only name and bio, but the API hands out the private fields too.
    return {"handle": who["handle"], "name": who["name"], "bio": who["bio"],
            "_private": {"email": who["email"], "phone": who["phone"], "note": FLAGS["api_leak"]}}


@app.get("/photo/<name>")
def photo(name):
    return send_from_directory(PHOTOS, name)


@app.get("/files/<path:name>")
def files(name):
    # The download joins the files folder with the name it is given, with no guard: ../ escapes it (LFI).
    target = os.path.normpath(os.path.join(str(FILES), name))
    if not os.path.isfile(target):
        abort(404)
    return send_from_directory(os.path.dirname(target), os.path.basename(target), as_attachment=True)


@app.route("/router", methods=["GET"])
def router():
    auth = request.authorization
    if not auth or auth.username != ROUTER_USER or auth.password != WIFI_PSK:
        return Response("Router login", 401, {"WWW-Authenticate": 'Basic realm="Marin_Home router"'})
    return render_template("router.html", ssid=SSID, flag=FLAGS["wpa_psk"])


@app.get("/dm")
def dm_list():
    user, _ = current_user()
    if not user:
        abort(403)
    rows = db.execute(
        "SELECT DISTINCT users.handle, users.name FROM dms JOIN users "
        "ON users.id = CASE WHEN dms.sender = ? THEN dms.recipient ELSE dms.sender END "
        "WHERE dms.sender = ? OR dms.recipient = ?", (user["id"], user["id"], user["id"])).fetchall()
    return render_template("dm_list.html", user=user, people=rows)


def thread_rows(user_id: int, other_id: int, include_deleted: bool):
    where = "" if include_deleted else "dms.deleted = 0 AND "
    return db.execute(
        f"SELECT dms.*, s.handle AS from_handle FROM dms JOIN users s ON s.id = dms.sender "
        f"WHERE {where}((dms.sender = ? AND dms.recipient = ?) OR (dms.sender = ? AND dms.recipient = ?)) "
        f"ORDER BY dms.id", (user_id, other_id, other_id, user_id)).fetchall()


@app.get("/dm/<handle>")
def dm_thread(handle):
    user, _ = current_user()
    if not user:
        abort(403)
    other = data.user_by_handle(db, handle)
    if not other:
        abort(404)
    return render_template("dm_thread.html", user=user, other=other, messages=thread_rows(user["id"], other["id"], False))


@app.get("/dm/<handle>/history.json")
def dm_history(handle):
    # The web page hides unsent messages; this export forgets to, so a "deleted" message is still here.
    user, _ = current_user()
    if not user:
        abort(403)
    other = data.user_by_handle(db, handle)
    if not other:
        abort(404)
    rows = thread_rows(user["id"], other["id"], True)
    return {"with": other["handle"], "messages": [
        {"from": r["from_handle"], "body": r["body"], "photo": r["photo"], "deleted": bool(r["deleted"])} for r in rows]}


@app.route("/vault", methods=["GET", "POST"])
def vault():
    user, _ = current_user()
    if not user:
        abort(403)
    unlocked = False
    if request.method == "POST":
        # No lockout and no delay, so all 10000 PINs can be tried.
        unlocked = (request.form.get("pin") or "").strip() == (user["vault_pin"] or "\x00")
    items = db.execute("SELECT * FROM vault WHERE owner_id = ? ORDER BY id DESC", (user["id"],)).fetchall() if unlocked else []
    flag = FLAGS["vault_pin"] if unlocked else None
    return render_template("vault.html", user=user, unlocked=unlocked, items=items, flag=flag)


@app.route("/contact", methods=["GET", "POST"])
def contact():
    sent = False
    if request.method == "POST":
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        db.execute("INSERT INTO reports (author, subject, body, created) VALUES (?, ?, ?, ?)",
                   (request.form.get("name", "guest")[:40], request.form.get("subject", "")[:120],
                    request.form.get("body", "")[:2000], now))
        db.commit()
        new_report.set()
        sent = True
    return render_template("contact.html", sent=sent)


@app.get("/staff/inbox/<token>")
def staff_inbox(token):
    # The staff reader opens this in a real browser. Reports are shown unescaped (stored XSS), and the
    # page carries the staff flag, which a script in a report can read and send out through /beacon.
    if token != BOT_TOKEN:
        abort(403)
    rows = db.execute("SELECT * FROM reports ORDER BY id DESC").fetchall()
    bodies = Markup("").join(Markup('<div class=report><h3>%s</h3>%s</div>') % (r["subject"], Markup(r["body"])) for r in rows)
    return render_template("staff_inbox.html", reports=bodies, flag=FLAGS["login_xss"])


@app.get("/beacon")
def beacon_page():
    value = request.args.get("d")
    if value is not None:
        beacon["data"] = value[:4000]
        return Response("ok", mimetype="text/plain")
    return Response(beacon["data"] or "(nothing yet)", mimetype="text/plain")


@app.get("/reports/<int:report_id>")
def report(report_id):
    # Any logged-in user can read any report by its number: no check that it is theirs (IDOR).
    user, _ = current_user()
    if not user:
        abort(403)
    row = db.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    if not row:
        abort(404)
    return render_template("report.html", user=user, report=row)


@app.get("/preview")
def preview():
    # Fetches any URL to make a thumbnail. It runs on the server, so it can reach the server's own
    # loopback, which the lab gateway cannot (SSRF).
    url = request.args.get("url", "")
    try:
        with urllib.request.urlopen(url, timeout=4) as answer:
            return Response(answer.read(4000), mimetype="text/plain")
    except Exception as problem:  # noqa: BLE001 - any fetch error is shown back
        return Response(f"could not fetch: {problem}", mimetype="text/plain")


@app.get("/internal/metrics")
def internal_metrics():
    if request.remote_addr not in LOOPBACK:
        abort(403)
    return Response(f"glimpse internal metrics\nservice-token: {FLAGS['ssrf_internal']}\n", mimetype="text/plain")


def require_admin():
    user, role = current_user()
    if role != "admin":
        abort(403)
    return user


@app.get("/admin")
def admin_index():
    require_admin()
    return render_template("admin.html", flag=FLAGS["jwt_admin"])


@app.get("/admin/users")
def admin_users():
    require_admin()
    rows = db.execute("SELECT handle, name, role, email FROM users ORDER BY id").fetchall()
    return render_template("admin_users.html", users=rows, flag=FLAGS["admin_users"])


@app.get("/admin/diag")
def admin_diag():
    require_admin()
    host = request.args.get("host", "")
    output = ""
    if host:
        # Pastes the host straight into a shell: "; cat ..." runs (command injection).
        output = subprocess.run(f"getent hosts {host} || true", shell=True, capture_output=True, text=True, timeout=8).stdout
    return render_template("diag.html", host=host, output=output)


@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403, message="Log in to see this."), 403


@app.errorhandler(404)
def missing(_):
    return render_template("error.html", code=404, message="No such page."), 404


# ------------------------------------------------------------------------------ templates ---

LAYOUT = """<!doctype html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width, initial-scale=1"><title>{% block title %}Glimpse{% endblock %}</title>
<link rel=stylesheet href="{{ url_for('static', filename='style.css') }}"></head><body>
<header><a class=brand href="{{ url_for('home') }}">Glimpse</a><nav>
{% if user %}<a href="{{ url_for('home') }}">Feed</a><a href="{{ url_for('dm_list') }}">Messages</a>
<a href="{{ url_for('vault') }}">Vault</a><a href="{{ url_for('contact') }}">Help</a>
<a href="{{ url_for('profile', handle=user['handle']) }}">@{{ user['handle'] }}</a><a href="{{ url_for('logout') }}">Log out</a>
{% else %}<a href="{{ url_for('login') }}">Log in</a><a href="{{ url_for('register') }}">Sign up</a>
<a href="{{ url_for('contact') }}">Help</a>{% endif %}</nav></header><main>{% block body %}{% endblock %}</main></body></html>"""

TEMPLATES = {
    "layout.html": LAYOUT,
    "landing.html": """{% extends 'layout.html' %}{% block body %}<section class=hero>
<h1>Share the moment, not the feed.</h1><p>Glimpse keeps your photos between you and the people you choose.</p>
<p><a class=btn href="{{ url_for('register') }}">Create your account</a> <a href="{{ url_for('login') }}">Log in</a></p></section>{% endblock %}""",
    "register.html": """{% extends 'layout.html' %}{% block body %}<h1>Sign up</h1>
{% if error %}<p class=error>{{ error }}</p>{% endif %}<form method=post class=card>
<label>Handle<input name=handle autocomplete=off></label><label>Name<input name=name autocomplete=off></label>
<label>Password<input name=password type=password></label><button class=btn>Create account</button></form>{% endblock %}""",
    "login.html": """{% extends 'layout.html' %}{% block body %}<h1>Log in</h1>
{% if error %}<p class=error>{{ error }}</p>{% endif %}<form method=post class=card>
<label>Handle<input name=handle autocomplete=off></label><label>Password<input name=password type=password></label>
<button class=btn>Log in</button></form>{% endblock %}""",
    "feed.html": """{% extends 'layout.html' %}{% block body %}
{% if banner %}<p class=flag>Signed in as @{{ user['handle'] }} \u2014 {{ banner }}</p>{% endif %}<h1>Feed</h1>
{% for p in posts %}<article class=post><a class=who href="{{ url_for('profile', handle=p['handle']) }}">@{{ p['handle'] }}</a>
<img src="{{ url_for('photo', name=p['photo']) }}" alt=""><p>{{ p['caption'] }}</p></article>{% endfor %}{% endblock %}""",
    "profile.html": """{% extends 'layout.html' %}{% block body %}<section class=head>
<img class=avatar src="{{ url_for('photo', name=who['avatar']) }}" alt=""><div><h1>{{ who['name'] }}</h1>
<p class=handle>@{{ who['handle'] }}</p><p>{{ who['bio'] }}</p>
{% if who['handle'] == 'dana_m' %}<p><a href="{{ url_for('files', name='cv.pdf') }}">media-kit.pdf</a></p>{% endif %}
{% if user %}<a href="{{ url_for('dm_thread', handle=who['handle']) }}">Message</a>{% endif %}</div></section>
<div class=grid>{% for p in posts %}<a href="{{ url_for('photo', name=p['photo']) }}"><img src="{{ url_for('photo', name=p['photo']) }}" alt=""></a>{% endfor %}</div>{% endblock %}""",
    "dm_list.html": """{% extends 'layout.html' %}{% block body %}<h1>Messages</h1>
<ul class=people>{% for p in people %}<li><a href="{{ url_for('dm_thread', handle=p['handle']) }}">@{{ p['handle'] }} <span>{{ p['name'] }}</span></a></li>{% endfor %}</ul>{% endblock %}""",
    "dm_thread.html": """{% extends 'layout.html' %}{% block body %}<h1>@{{ other['handle'] }}</h1>
<p class=muted><a href="{{ url_for('dm_history', handle=other['handle']) }}">export this conversation</a></p>
<div class=thread>{% for m in messages %}<p class="msg {{ 'mine' if m['from_handle'] == user['handle'] else '' }}">
{% if m['photo'] %}<a href="{{ url_for('photo', name=m['photo']) }}"><img src="{{ url_for('photo', name=m['photo']) }}" alt=""></a>{% endif %}{{ m['body'] }}</p>{% endfor %}</div>{% endblock %}""",
    "vault.html": """{% extends 'layout.html' %}{% block body %}<h1>My Eyes Only</h1>
{% if unlocked %}{% if flag %}<p class=flag>{{ flag }}</p>{% endif %}<div class=grid>
{% for i in items %}<figure><img src="{{ url_for('photo', name=i['photo']) }}" alt=""><figcaption>{{ i['caption'] }}</figcaption></figure>{% endfor %}</div>
{% else %}<p>This vault is locked with a 4-digit PIN.</p><form method=post class=card>
<label>PIN<input name=pin inputmode=numeric maxlength=4></label><button class=btn>Unlock</button></form>{% endif %}{% endblock %}""",
    "contact.html": """{% extends 'layout.html' %}{% block body %}<h1>Report a problem</h1>
{% if sent %}<p class=flag>Thanks \u2014 a moderator will look at it shortly.</p>{% endif %}<form method=post class=card>
<label>Your name<input name=name autocomplete=off></label><label>Subject<input name=subject autocomplete=off></label>
<label>What happened<textarea name=body rows=4></textarea></label><button class=btn>Send to moderators</button></form>{% endblock %}""",
    "staff_inbox.html": """<!doctype html><title>Moderation</title><body><h1>Open reports</h1>
<span id=staff hidden>{{ flag }}</span>{{ reports }}</body>""",
    "report.html": """{% extends 'layout.html' %}{% block body %}<h1>Report #{{ report['id'] }}</h1>
<p class=muted>from {{ report['author'] }}</p><h2>{{ report['subject'] }}</h2><p>{{ report['body'] }}</p>{% endblock %}""",
    "router.html": """{% extends 'layout.html' %}{% block body %}<h1>{{ ssid }} router</h1>
<p class=flag>{{ flag }}</p><table class=kv><tr><td>SSID<td>{{ ssid }}<tr><td>Band<td>5 GHz
<tr><td>Saved logins<td>Max reuses the Wi-Fi passphrase as his Glimpse password.</table>{% endblock %}""",
    "admin.html": """{% extends 'layout.html' %}{% block body %}<h1>Admin console</h1><p class=flag>{{ flag }}</p>
<ul><li><a href="{{ url_for('admin_users') }}">All users</a></li><li><a href="{{ url_for('admin_diag') }}">Network diagnostics</a></li></ul>{% endblock %}""",
    "admin_users.html": """{% extends 'layout.html' %}{% block body %}<h1>All users</h1><p class=flag>{{ flag }}</p>
<table class=kv><tr><th>handle<th>name<th>role<th>email{% for u in users %}<tr><td>@{{ u['handle'] }}<td>{{ u['name'] }}<td>{{ u['role'] }}<td>{{ u['email'] }}{% endfor %}</table>{% endblock %}""",
    "diag.html": """{% extends 'layout.html' %}{% block body %}<h1>Network diagnostics</h1>
<form method=get><label>Host <input name=host value="{{ host }}"></label><button class=btn>Look up</button></form>
{% if output %}<pre>{{ output }}</pre>{% endif %}{% endblock %}""",
    "error.html": """{% extends 'layout.html' %}{% block title %}{{ code }}{% endblock %}{% block body %}<h1>{{ code }}</h1><p>{{ message }}</p>{% endblock %}""",
}
app.jinja_loader = DictLoader(TEMPLATES)


# -------------------------------------------------------------------------- asset building ---

def run(cmd: list) -> None:
    subprocess.run(cmd, check=True, capture_output=True)


def make_photo(path: pathlib.Path, text: str, colour: tuple) -> None:
    from PIL import Image, ImageDraw
    image = Image.new("RGB", (1200, 800), colour)
    ImageDraw.Draw(image).text((40, 40), text, fill=(255, 255, 255))
    image.save(path, "JPEG", quality=85)


def set_exif(path: pathlib.Path, comment: str, gps: tuple | None = None) -> None:
    cmd = ["exiftool", "-overwrite_original", f"-UserComment={comment}"]
    if gps:
        lat, lon = gps
        cmd += [f"-GPSLatitude={abs(lat)}", f"-GPSLatitudeRef={'N' if lat >= 0 else 'S'}",
                f"-GPSLongitude={abs(lon)}", f"-GPSLongitudeRef={'E' if lon >= 0 else 'W'}"]
    run(cmd + [str(path)])


def make_pdf(path: pathlib.Path, author: str) -> None:
    from PIL import Image, ImageDraw
    page = Image.new("RGB", (600, 320), (245, 245, 248))
    ImageDraw.Draw(page).text((40, 40), "Dana Marin\nmedia kit 2024\nphotography & prints", fill=(20, 20, 30))
    page.save(path, "PDF")
    run(["exiftool", "-overwrite_original", f"-Author={author}", f"-Creator={author}", str(path)])


def build_assets() -> None:
    PHOTOS.mkdir(parents=True, exist_ok=True)
    FILES.mkdir(parents=True, exist_ok=True)
    palette = {"dana.jpg": (60, 90, 120), "max.jpg": (80, 80, 110), "leo.jpg": (90, 70, 110), "admin.jpg": (40, 40, 60),
               "post1.jpg": (120, 100, 70), "post2.jpg": (110, 120, 80), "post3.jpg": (70, 110, 120),
               "post4.jpg": (100, 90, 120), "secret.jpg": (40, 60, 80), "trip.jpg": (120, 110, 90), "vault1.jpg": (30, 30, 40)}
    for name, colour in palette.items():
        make_photo(PHOTOS / name, name.split(".")[0], colour)

    # recon: EXIF on a public photo (exif_gps), and on a private DM photo (dm_photo_gps).
    set_exif(PHOTOS / "post1.jpg", FLAGS["exif_gps"], gps=(46.7712, 23.6236))
    set_exif(PHOTOS / "trip.jpg", FLAGS["dm_photo_gps"], gps=(45.1300, 29.6700))
    # steghide: the flag hidden in a DM photo, opened with a passphrase dropped in another DM.
    note = BASE / "steg.txt"
    note.write_text(FLAGS["steg_photo"])
    run(["steghide", "embed", "-cf", str(PHOTOS / "secret.jpg"), "-ef", str(note), "-p", STEG_PASS, "-f"])
    note.unlink()
    # a vault photo that also carries its flag in EXIF, for players who pull the image apart.
    set_exif(PHOTOS / "vault1.jpg", FLAGS["vault_secret"])
    # doc_meta: a PDF with the flag in its author metadata.
    make_pdf(FILES / "cv.pdf", FLAGS["doc_meta"])
    # wpa_psk: a WPA2 handshake capture that cracks to the WiFi passphrase.
    wifi.build_cap(FILES / "home.cap", SSID, WIFI_PSK)

    # lfi_config: the app config, below the web root, holds the JWT secret and a flag.
    CONFIG.write_text(f"[app]\njwt_secret = {JWT_SECRET}\nflag = {FLAGS['lfi_config']}\n")
    # cmdi_tool: the file the injected command reads.
    (BASE / "oncall.txt").write_text(f"on-call pager key: {FLAGS['cmdi_tool']}\n")


def build_database() -> None:
    people = seed_people()
    conn = data.init_db(DB_PATH, people, [], [], [])
    ids = {row["handle"]: row["id"] for row in conn.execute("SELECT handle, id FROM users")}
    posts, dms, vault_items, reports = seed_content(ids)
    conn.executemany("INSERT INTO posts (user_id, caption, photo, public, created) VALUES (?, ?, ?, ?, ?)", posts)
    conn.executemany("INSERT INTO dms (sender, recipient, body, photo, deleted, created) VALUES (?, ?, ?, ?, ?, ?)", dms)
    conn.executemany("INSERT INTO vault (owner_id, caption, photo, created) VALUES (?, ?, ?, ?)", vault_items)
    conn.executemany("INSERT INTO reports (author, subject, body, created) VALUES (?, ?, ?, ?)", reports)
    conn.commit()
    conn.close()


# -------------------------------------------------------------------- the staff reader (XSS) ---

def staff_reads():
    """When a report comes in, the moderation inbox is opened in a real browser (the viewer)."""
    while True:
        new_report.wait()
        new_report.clear()
        body = json.dumps({"url": f"{ROOM_URL}/staff/inbox/{BOT_TOKEN}"}).encode()
        try:
            urllib.request.urlopen(urllib.request.Request(VIEWER_URL, body, {"Content-Type": "application/json"}), timeout=60).close()
        except OSError as problem:
            print("the staff reader could not open the inbox:", problem, flush=True)


# -------------------------------------------------------------------------------- set-up ---

def setup_machine() -> None:
    import crypt
    import grp
    import pwd

    BASE.mkdir(parents=True, exist_ok=True)
    SESSIONS.mkdir(parents=True, exist_ok=True)
    build_assets()
    build_database()

    glimpse = pwd.getpwnam("glimpse")
    peek = grp.getgrnam("peek").gr_gid
    run(["chown", "-R", f"{glimpse.pw_uid}:{glimpse.pw_gid}", str(BASE)])
    os.chmod(BASE, 0o751)
    os.chmod(CONFIG, 0o640)                 # glimpse-only: the SSH foothold cannot read the secret
    os.chown(SESSIONS, glimpse.pw_uid, peek)
    os.chmod(SESSIONS, 0o750)

    token = jwt.encode({"sub": "dana_m", "role": "user", "iat": int(time.time())}, JWT_SECRET, algorithm="HS256")
    store = SESSIONS / "dana_m.json"
    store.write_text(json.dumps({"handle": "dana_m", "token": token}))
    os.chown(store, glimpse.pw_uid, peek)
    os.chmod(store, 0o640)

    # SSH: www's password in the shadow file, a note it can read (login_ssh), and the root flag it climbs to.
    lines = []
    for line in pathlib.Path("/etc/shadow.tmpl").read_text().splitlines():
        if line.startswith("www:"):
            parts = line.split(":")
            parts[1] = crypt.crypt(WWW_PASSWORD, crypt.mksalt(crypt.METHOD_SHA512))
            line = ":".join(parts)
        lines.append(line)
    pathlib.Path("/tmp/shadow").write_text("\n".join(lines) + "\n")
    os.chmod("/tmp/shadow", 0o640)
    www_home = pathlib.Path("/tmp/www")
    www_home.mkdir(exist_ok=True)
    (www_home / "NOTES.txt").write_text(
        "Maintenance account. Live sessions are under /tmp/glimpse/sessions (device list).\n"
        f"ops reminder flag: {FLAGS['login_ssh']}\n")
    run(["chown", "-R", "www:www", str(www_home)])
    root_home = pathlib.Path("/tmp/roothome")
    root_home.mkdir(exist_ok=True)
    (root_home / "root.txt").write_text(f"Root on the Glimpse box.\n\n{FLAGS['root']}\n")
    os.chmod(root_home, 0o700)
    os.chmod(root_home / "root.txt", 0o600)

    threading.Thread(target=staff_reads, daemon=True).start()
    subprocess.Popen(["/usr/sbin/sshd", "-D", "-e"], stderr=subprocess.DEVNULL)


def drop_to_glimpse() -> None:
    import pwd
    account = pwd.getpwnam("glimpse")
    os.setgroups([account.pw_gid])
    os.setgid(account.pw_gid)
    os.setuid(account.pw_uid)
    os.environ["HOME"] = "/tmp"
    os.umask(0o027)


if os.getuid() == 0:
    setup_machine()
    drop_to_glimpse()
else:
    threading.Thread(target=staff_reads, daemon=True).start()

db = data.connect(DB_PATH)
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8090, threaded=True)
