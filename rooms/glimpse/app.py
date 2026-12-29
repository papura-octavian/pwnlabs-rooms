"""Glimpse: a photo-sharing app with 24 flags across one target account and the server behind it.

Each flag is read once from the environment (PWNLABS_FLAG_<KEY>, different for every lab) and placed
where it is earned, never printed on a page. The room hides its flags (room.json "hiddenFlags"), so
the site looks like a real app and the player has to find each door.

This file is the skeleton: a working site (register, log in, feed, profiles, messages, a locked
vault) plus the machine set-up (sshd on 22, a scoped "www" foothold, a seeded live session for the
victim). The individual weaknesses and where each flag lands are added slice by slice; the places
they will live are marked with TODO(slice ...).
"""
import json
import os
import pathlib
import secrets
import subprocess
import time
from datetime import datetime, timezone

import bcrypt
import jwt
from flask import Flask, Response, abort, make_response, redirect, render_template, request, send_from_directory, url_for
from jinja2 import DictLoader
from PIL import Image, ImageDraw

import data

# The flags, taken out of the environment so a stray `env` or /proc read cannot find them.
FLAGS = {key: os.environ.pop("PWNLABS_FLAG_" + key.upper(), "pwnlabs{local_%s}" % key) for key in (
    "exif_gps", "api_leak", "doc_meta", "wpa_psk", "login_brute", "login_wifi", "login_xss", "login_ssh",
    "dm_note", "dm_encoded", "dm_photo_gps", "steg_photo", "vault_pin", "vault_secret", "deleted_dm", "aes_blob",
    "friend_account", "idor_reports", "jwt_admin", "admin_users", "ssrf_internal", "lfi_config", "cmdi_tool", "root")}

# Secrets a real site would keep out of reach. Weak on purpose and also written into the config file
# the path-traversal flag will read. The session is a JWT signed with JWT_SECRET (a rockyou word).
JWT_SECRET = "butterfly"
COOKIE_NAME = "glimpse_session"

# The WiFi passphrase Dana reuses as her account password, and the PIN on her vault. The recon/entry
# slices decide how these are leaked; the skeleton just sets them so the app works end to end.
WIFI_PSK = "sunflower4ever"
DANA_PASSWORD = WIFI_PSK
VAULT_PIN = "4817"
# A scoped SSH foothold: it reads only the live session store, never the config or root.
WWW_PASSWORD = "glimpse2023"

# Where everything writable lives in a lab (read-only root filesystem): the DB, the photos, the
# per-user session store the "www" shell can read, and the config the web app can read.
BASE = pathlib.Path("/tmp/glimpse")
PHOTOS = BASE / "photos"
SESSIONS = BASE / "sessions"
DB_PATH = str(BASE / "glimpse.db")

# The viewer (pwnlabs/page-reader) opens pages in a real browser when the app asks it to.
VIEWER_URL = os.environ.get("VIEWER_URL", "http://viewer:9000/visit")
ROOM_URL = os.environ.get("ROOM_URL", "http://room:8090")
BOT_TOKEN = secrets.token_urlsafe(24)
beacon = {"data": ""}

app = Flask(__name__)
db = None  # opened in setup(), after the file exists


# ----------------------------------------------------------------------------- content seed ---

def seed_people() -> list[dict]:
    def hashed(pw: str) -> str:
        return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()

    return [
        {"handle": "dana_m", "name": "Dana Marin", "pw_hash": hashed(DANA_PASSWORD), "role": "user",
         "bio": "photographer \u00b7 coffee \u00b7 my dog Biscuit \u00b7 Cluj", "email": "dana.marin@example.com",
         "phone": "", "avatar": "dana.jpg", "vault_pin": VAULT_PIN},
        {"handle": "leo_k", "name": "Leo Kovac", "pw_hash": hashed("kovac!spring"), "role": "moderator",
         "bio": "keeping Glimpse tidy", "email": "leo@example.com", "phone": "", "avatar": "leo.jpg", "vault_pin": ""},
        {"handle": "admin", "name": "Glimpse Team", "pw_hash": hashed(secrets.token_urlsafe(18)), "role": "admin",
         "bio": "official account", "email": "team@example.com", "phone": "", "avatar": "admin.jpg", "vault_pin": ""},
    ]


def seed_content(ids: dict[str, int]) -> tuple[list, list, list]:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    posts = [
        (ids["dana_m"], "morning light over the old town", "post1.jpg", 1, now),
        (ids["dana_m"], "Biscuit says hi", "post2.jpg", 1, now),
        (ids["dana_m"], "new router finally set up, no more drop-outs", "post3.jpg", 1, now),
    ]
    dms = [
        (ids["leo_k"], ids["dana_m"], "hey, did you send me the gallery link?", "", 0, now),
        (ids["dana_m"], ids["leo_k"], "yes! and remember the vault pin is Biscuit's gotcha day :)", "", 0, now),
        (ids["dana_m"], ids["leo_k"], "ignore that, deleting", "", 1, now),
    ]
    vault = [
        (ids["dana_m"], "only for me", "vault1.jpg", now),
    ]
    return posts, dms, vault


def make_photo(path: pathlib.Path, text: str, colour: tuple) -> None:
    if path.exists():
        return
    image = Image.new("RGB", (1200, 800), colour)
    ImageDraw.Draw(image).text((40, 40), text, fill=(255, 255, 255))
    image.save(path, "JPEG", quality=85)


# ------------------------------------------------------------------------------- sessions ---

def issue_token(handle: str, role: str) -> str:
    token = jwt.encode({"sub": handle, "role": role, "iat": int(time.time())}, JWT_SECRET, algorithm="HS256")
    # The server keeps the latest token per account in a store the "www" shell can read (login_ssh).
    try:
        (SESSIONS / f"{handle}.json").write_text(json.dumps({"handle": handle, "token": token}))
    except OSError:
        pass
    return token


def current_user():
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    try:
        claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
    user = data.user_by_handle(db, claims.get("sub", ""))
    # TODO(slice C): /admin trusts claims["role"], so a forged admin token opens it (jwt_admin).
    return user


def login_response(target: str, handle: str, role: str) -> Response:
    response = make_response(redirect(target))
    response.set_cookie(COOKIE_NAME, issue_token(handle, role), httponly=True, samesite="Lax")
    return response


# -------------------------------------------------------------------------------- routes ---

@app.get("/")
def home():
    user = current_user()
    if not user:
        return render_template("landing.html")
    posts = db.execute(
        "SELECT posts.*, users.handle, users.name FROM posts JOIN users ON users.id = posts.user_id "
        "ORDER BY posts.id DESC").fetchall()
    return render_template("feed.html", user=user, posts=posts)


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
        pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        db.execute("INSERT INTO users (handle, name, pw_hash, role) VALUES (?, ?, ?, 'user')", (handle, name, pw_hash))
        db.commit()
        return login_response(url_for("home"), handle, "user")
    return render_template("register.html", error=None)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        handle = (request.form.get("handle") or "").strip().lower()
        password = request.form.get("password") or ""
        user = data.user_by_handle(db, handle)
        if user and bcrypt.checkpw(password.encode(), user["pw_hash"].encode()):
            # TODO(slice A): the first login to @dana_m reveals login_brute / login_wifi.
            return login_response(url_for("home"), user["handle"], user["role"])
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
    posts = db.execute("SELECT * FROM posts WHERE user_id = ? AND public = 1 ORDER BY id DESC", (who["id"],)).fetchall()
    return render_template("profile.html", user=current_user(), who=who, posts=posts)


@app.get("/api/users/<handle>")
def api_user(handle):
    who = data.user_by_handle(db, handle)
    if not who:
        abort(404)
    # TODO(slice A): this over-shares (api_leak). For now it returns only public fields.
    return {"handle": who["handle"], "name": who["name"], "bio": who["bio"]}


@app.get("/dm")
def dm_list():
    user = current_user()
    if not user:
        abort(403)
    rows = db.execute(
        "SELECT DISTINCT users.handle, users.name FROM dms JOIN users "
        "ON users.id = CASE WHEN dms.sender = ? THEN dms.recipient ELSE dms.sender END "
        "WHERE dms.sender = ? OR dms.recipient = ?", (user["id"], user["id"], user["id"])).fetchall()
    return render_template("dm_list.html", user=user, people=rows)


@app.get("/dm/<handle>")
def dm_thread(handle):
    user = current_user()
    if not user:
        abort(403)
    other = data.user_by_handle(db, handle)
    if not other:
        abort(404)
    # TODO(slice B): deleted messages are still returned here (deleted_dm). For now they are hidden.
    rows = db.execute(
        "SELECT dms.*, s.handle AS from_handle FROM dms JOIN users s ON s.id = dms.sender "
        "WHERE dms.deleted = 0 AND ((dms.sender = ? AND dms.recipient = ?) OR (dms.sender = ? AND dms.recipient = ?)) "
        "ORDER BY dms.id", (user["id"], other["id"], other["id"], user["id"])).fetchall()
    return render_template("dm_thread.html", user=user, other=other, messages=rows)


@app.get("/photo/<name>")
def photo(name):
    return send_from_directory(PHOTOS, name)


@app.route("/vault", methods=["GET", "POST"])
def vault():
    user = current_user()
    if not user:
        abort(403)
    unlocked = False
    if request.method == "POST":
        # TODO(slice B): the PIN is brute-forceable (vault_pin) and the secret inside is vault_secret.
        pin = (request.form.get("pin") or "").strip()
        unlocked = pin == (user["vault_pin"] or "\x00")
    items = db.execute("SELECT * FROM vault WHERE owner_id = ? ORDER BY id DESC", (user["id"],)).fetchall() if unlocked else []
    return render_template("vault.html", user=user, unlocked=unlocked, items=items)


@app.get("/beacon")
def beacon_page():
    # A script running in a browser can leave data here; shown back in plain text (login_xss, slice A).
    value = request.args.get("d")
    if value is not None:
        beacon["data"] = value[:4000]
        return Response("ok", mimetype="text/plain")
    return Response(beacon["data"] or "(nothing yet)", mimetype="text/plain")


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
<a href="{{ url_for('vault') }}">Vault</a><a href="{{ url_for('profile', handle=user['handle']) }}">@{{ user['handle'] }}</a>
<a href="{{ url_for('logout') }}">Log out</a>
{% else %}<a href="{{ url_for('login') }}">Log in</a><a href="{{ url_for('register') }}">Sign up</a>{% endif %}
</nav></header><main>{% block body %}{% endblock %}</main></body></html>"""

TEMPLATES = {
    "layout.html": LAYOUT,
    "landing.html": """{% extends 'layout.html' %}{% block body %}
<section class=hero><h1>Share the moment, not the feed.</h1>
<p>Glimpse is where your photos stay between you and the people you choose.</p>
<p><a class=btn href="{{ url_for('register') }}">Create your account</a> <a href="{{ url_for('login') }}">Log in</a></p></section>{% endblock %}""",
    "register.html": """{% extends 'layout.html' %}{% block body %}<h1>Sign up</h1>
{% if error %}<p class=error>{{ error }}</p>{% endif %}
<form method=post class=card><label>Handle<input name=handle autocomplete=off></label>
<label>Name<input name=name autocomplete=off></label>
<label>Password<input name=password type=password></label><button class=btn>Create account</button></form>{% endblock %}""",
    "login.html": """{% extends 'layout.html' %}{% block body %}<h1>Log in</h1>
{% if error %}<p class=error>{{ error }}</p>{% endif %}
<form method=post class=card><label>Handle<input name=handle autocomplete=off></label>
<label>Password<input name=password type=password></label><button class=btn>Log in</button></form>{% endblock %}""",
    "feed.html": """{% extends 'layout.html' %}{% block body %}<h1>Feed</h1>
{% for p in posts %}<article class=post><a class=who href="{{ url_for('profile', handle=p['handle']) }}">@{{ p['handle'] }}</a>
<img src="{{ url_for('photo', name=p['photo']) }}" alt=""><p>{{ p['caption'] }}</p></article>{% endfor %}{% endblock %}""",
    "profile.html": """{% extends 'layout.html' %}{% block body %}
<section class=head><img class=avatar src="{{ url_for('photo', name=who['avatar']) }}" alt="">
<div><h1>{{ who['name'] }}</h1><p class=handle>@{{ who['handle'] }}</p><p>{{ who['bio'] }}</p>
{% if user %}<a href="{{ url_for('dm_thread', handle=who['handle']) }}">Message</a>{% endif %}</div></section>
<div class=grid>{% for p in posts %}<a href="{{ url_for('photo', name=p['photo']) }}"><img src="{{ url_for('photo', name=p['photo']) }}" alt=""></a>{% endfor %}</div>{% endblock %}""",
    "dm_list.html": """{% extends 'layout.html' %}{% block body %}<h1>Messages</h1>
<ul class=people>{% for p in people %}<li><a href="{{ url_for('dm_thread', handle=p['handle']) }}">@{{ p['handle'] }} <span>{{ p['name'] }}</span></a></li>{% endfor %}</ul>{% endblock %}""",
    "dm_thread.html": """{% extends 'layout.html' %}{% block body %}<h1>@{{ other['handle'] }}</h1>
<div class=thread>{% for m in messages %}<p class="msg {{ 'mine' if m['from_handle'] == user['handle'] else '' }}">
{% if m['photo'] %}<img src="{{ url_for('photo', name=m['photo']) }}" alt="">{% endif %}{{ m['body'] }}</p>{% endfor %}</div>{% endblock %}""",
    "vault.html": """{% extends 'layout.html' %}{% block body %}<h1>My Eyes Only</h1>
{% if unlocked %}<div class=grid>{% for i in items %}<figure><img src="{{ url_for('photo', name=i['photo']) }}" alt=""><figcaption>{{ i['caption'] }}</figcaption></figure>{% endfor %}</div>
{% else %}<p>This vault is locked with a 4-digit PIN.</p>
<form method=post class=card><label>PIN<input name=pin inputmode=numeric maxlength=4></label><button class=btn>Unlock</button></form>{% endif %}{% endblock %}""",
    "error.html": """{% extends 'layout.html' %}{% block title %}{{ code }}{% endblock %}{% block body %}<h1>{{ code }}</h1><p>{{ message }}</p>{% endblock %}""",
}
app.jinja_loader = DictLoader(TEMPLATES)


# -------------------------------------------------------------------------------- set-up ---

def write_photos() -> None:
    PHOTOS.mkdir(parents=True, exist_ok=True)
    make_photo(PHOTOS / "dana.jpg", "Dana", (60, 90, 120))
    make_photo(PHOTOS / "leo.jpg", "Leo", (90, 70, 110))
    make_photo(PHOTOS / "admin.jpg", "Glimpse", (40, 40, 60))
    make_photo(PHOTOS / "post1.jpg", "old town", (120, 100, 70))
    make_photo(PHOTOS / "post2.jpg", "Biscuit", (110, 120, 80))
    make_photo(PHOTOS / "post3.jpg", "new router", (70, 110, 120))
    make_photo(PHOTOS / "vault1.jpg", "private", (30, 30, 40))
    # TODO(slice A/B): bake GPS/EXIF and a steghide payload into the right photos, per lab.


def setup_machine() -> None:
    """Runs once, as root, before the app starts: writable layout, database, SSH, seeded session."""
    import crypt
    import grp
    import pwd

    BASE.mkdir(parents=True, exist_ok=True)
    SESSIONS.mkdir(parents=True, exist_ok=True)
    write_photos()

    people = seed_people()
    conn = data.init_db(DB_PATH, people, [], [], [])
    ids = {row["handle"]: row["id"] for row in conn.execute("SELECT handle, id FROM users")}
    posts, dms, vault_items = seed_content(ids)
    conn.executemany("INSERT INTO posts (user_id, caption, photo, public, created) VALUES (?, ?, ?, ?, ?)", posts)
    conn.executemany("INSERT INTO dms (sender, recipient, body, photo, deleted, created) VALUES (?, ?, ?, ?, ?, ?)", dms)
    conn.executemany("INSERT INTO vault (owner_id, caption, photo, created) VALUES (?, ?, ?, ?)", vault_items)
    conn.commit()
    conn.close()

    glimpse = pwd.getpwnam("glimpse")
    peek = grp.getgrnam("peek").gr_gid
    # The app owns its data; the session store is group-readable by "www" (peek), nothing else is.
    subprocess.run(["chown", "-R", f"{glimpse.pw_uid}:{glimpse.pw_gid}", str(BASE)], check=True)
    os.chmod(BASE, 0o751)
    os.chown(SESSIONS, glimpse.pw_uid, peek)
    os.chmod(SESSIONS, 0o750)

    # A live session for the victim, always present, so the SSH foothold can lift it (login_ssh).
    token = jwt.encode({"sub": "dana_m", "role": "user", "iat": int(time.time())}, JWT_SECRET, algorithm="HS256")
    store = SESSIONS / "dana_m.json"
    store.write_text(json.dumps({"handle": "dana_m", "token": token}))
    os.chown(store, glimpse.pw_uid, peek)
    os.chmod(store, 0o640)

    # SSH: set the passwords in the shadow file (a symlink into /tmp) and start the server.
    template = pathlib.Path("/etc/shadow.tmpl").read_text()
    lines = []
    for line in template.splitlines():
        if line.startswith("www:"):
            parts = line.split(":")
            parts[1] = crypt.crypt(WWW_PASSWORD, crypt.mksalt(crypt.METHOD_SHA512))
            line = ":".join(parts)
        lines.append(line)
    shadow = pathlib.Path("/tmp/shadow")
    shadow.write_text("\n".join(lines) + "\n")
    shadow.chmod(0o640)
    for home in (pathlib.Path("/tmp/www"), pathlib.Path("/tmp/roothome")):
        home.mkdir(exist_ok=True)
    subprocess.run(["chown", "www:www", "/tmp/www"], check=True)
    # TODO(slice C): place the root flag in /tmp/roothome and wire the privesc (root).
    subprocess.Popen(["/usr/sbin/sshd", "-D", "-e"], stderr=subprocess.DEVNULL)


def drop_to_glimpse() -> None:
    import pwd
    account = pwd.getpwnam("glimpse")
    os.setgroups([account.pw_gid])
    os.setgid(account.pw_gid)
    os.setuid(account.pw_uid)
    os.environ["HOME"] = "/tmp"
    os.umask(0o027)  # sessions the app writes at run time stay out of reach of the "www" shell


if os.getuid() == 0:
    setup_machine()
    drop_to_glimpse()

db = data.connect(DB_PATH)
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8090, threaded=True)
