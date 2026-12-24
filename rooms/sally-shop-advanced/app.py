import os
import sqlite3
import subprocess
from datetime import datetime, timezone

import bcrypt
from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from jinja2 import DictLoader

import config
import leaked_git
from templates import TEMPLATES

# The room has three flags (see room.json). The platform injects each one as an
# environment variable, PWNLABS_FLAG_<KEY>, with new values for every lab. We read
# them once and remove them from the environment, so a reverse shell cannot simply
# run `env` to read them. Outside the platform they fall back to placeholders.
FLAGS = {
    key: os.environ.pop("PWNLABS_FLAG_" + key.upper(), "pwnlabs{local_%s_flag}" % key)
    for key in ("history", "server", "premium")
}

PORT = 8350
DB_PATH = config.DB_PATH

# Flag "history": the "leaked" git repository, rebuilt at startup with the flag in a
# commit message (see leaked_git.py) and served as static files at /.git.
GIT_DIR = "/tmp/leaked-git"

# Flag "server": a plain file on the server. The image links /app/flag.txt here, so it
# sits next to the app's code, where the diagnostics command runs.
SERVER_FLAG_PATH = "/tmp/flag.txt"

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
# Templates live in templates.py. Names end in .html, so Jinja autoescapes every
# value: usernames, product names and command output are rendered as text.
app.jinja_loader = DictLoader(TEMPLATES)


# --------------------------------------------------------------- database ---
SEED = [
    # username, password, role, is_premium, store credit in cents
    ("evilTwin", "kali1234", "user", 0, 4000),   # your account; creds are in the brief
    # Matches db/seed.sql in the leaked .git history: the admin account is premium.
    ("admin", "sunshine", "admin", 1, 0),        # password is a rockyou word (crackable)
]


def hash_pw(plain):
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create a fresh shop database every time the container starts."""
    conn = db()
    conn.executescript(
        """
        DROP TABLE IF EXISTS order_items;
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS users;

        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            username TEXT UNIQUE,
            password_hash TEXT,
            role TEXT,
            is_premium INTEGER,
            credit_cents INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE orders (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id),
            created_at TEXT NOT NULL,
            total_cents INTEGER NOT NULL
        );

        CREATE TABLE order_items (
            order_id INTEGER NOT NULL REFERENCES orders(id),
            product TEXT NOT NULL,
            name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price_cents INTEGER NOT NULL
        );
        """
    )
    for username, password, role, premium, credit in SEED:
        conn.execute(
            "INSERT INTO users (username, password_hash, role, is_premium, credit_cents) "
            "VALUES (?, ?, ?, ?, ?)",
            (username, hash_pw(password), role, premium, credit),
        )
    conn.commit()
    conn.close()


def current_user():
    name = session.get("user")
    if not name:
        return None
    conn = db()
    row = conn.execute("SELECT * FROM users WHERE username = ?", (name,)).fetchone()
    conn.close()
    return row


def gets_member_drop(user):
    # The monthly drop is a member reward. Staff accounts are premium (so they can
    # preview the area) but never receive it: cracking the admin password alone
    # must not skip the shell and database steps of the chain.
    return user is not None and user["is_premium"] and user["role"] == "user"


# ------------------------------------------------------------ the catalogue ---
# Static catalogue (no user input). `kind` picks the illustration, `colors` tint it.
PRODUCTS = {
    "lavender-dreams": {
        "name": "Lavender Dreams",
        "kind": "candle",
        "price": 1800,
        "notes": "Lavender, chamomile, a little cedar",
        "blurb": "Our best seller. A soft, floral soy candle for slow evenings.",
        "detail": "200 g of soy wax in a reusable glass tumbler, cotton wick, about 40 hours of burn time.",
        "colors": ("#B9A7D6", "#8E79B8"),
    },
    "vanilla-bean": {
        "name": "Vanilla Bean",
        "kind": "candle",
        "price": 1600,
        "notes": "Madagascar vanilla, tonka, warm milk",
        "blurb": "Sweet without being sugary. Smells like a bakery at closing time.",
        "detail": "200 g of soy wax in a reusable glass tumbler, cotton wick, about 40 hours of burn time.",
        "colors": ("#F1DDB0", "#D9B877"),
    },
    "citrus-grove": {
        "name": "Citrus Grove",
        "kind": "candle",
        "price": 1800,
        "notes": "Bergamot, sweet orange, basil leaf",
        "blurb": "Bright and green. The one we light in the shop every morning.",
        "detail": "200 g of soy wax in a reusable glass tumbler, cotton wick, about 40 hours of burn time.",
        "colors": ("#F4C56A", "#E39A3B"),
    },
    "sea-salt-bar": {
        "name": "Sea Salt Bar",
        "kind": "soap",
        "price": 900,
        "notes": "Sea salt, seaweed, eucalyptus",
        "blurb": "Cold-pressed with Atlantic sea salt. Gentle enough for every day.",
        "detail": "110 g cold-process bar, cured for six weeks. Olive, coconut and shea butter.",
        "colors": ("#BFD8D9", "#86AFB2"),
    },
    "charcoal-detox": {
        "name": "Charcoal Detox",
        "kind": "soap",
        "price": 1100,
        "notes": "Activated charcoal, tea tree, peppermint",
        "blurb": "A deep-cleansing bar with a cool peppermint finish.",
        "detail": "110 g cold-process bar, cured for six weeks. Olive, coconut and shea butter.",
        "colors": ("#5B6166", "#3A3F43"),
    },
    "rose-clay": {
        "name": "Rose Clay",
        "kind": "soap",
        "price": 1000,
        "notes": "French pink clay, rose geranium",
        "blurb": "Soft pink clay for sensitive skin, scented with geranium.",
        "detail": "110 g cold-process bar, cured for six weeks. Olive, coconut and shea butter.",
        "colors": ("#E8B9B0", "#CC8E85"),
    },
    "midnight-reserve": {
        "name": "Midnight Reserve",
        "kind": "reserve",
        "price": 3200,
        "notes": "Black amber, smoked oud, fig",
        "blurb": "This month's members-only drop. Poured once, in a numbered batch.",
        "detail": "300 g of coconut-soy wax in a smoked glass vessel with a wooden wick. Members only.",
        "colors": ("#3B2E52", "#221A33"),
        "members_only": True,
    },
}

FEATURED = "lavender-dreams"


def money(cents):
    return "$%d.%02d" % (cents // 100, cents % 100)


app.jinja_env.filters["money"] = money


# -------------------------------------------------------------------- cart ---
# The cart lives in the signed session cookie: {product slug: quantity}.
def get_cart():
    return dict(session.get("cart", {}))


def save_cart(cart):
    session["cart"] = cart


def cart_lines(cart):
    lines = []
    for slug, qty in cart.items():
        product = PRODUCTS.get(slug)
        if product:
            lines.append({"slug": slug, "product": product, "qty": qty,
                          "total": product["price"] * qty})
    return lines


def local_path(target, fallback):
    # Only follow paths on this site (not an open redirect to another one).
    if target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return fallback


def can_buy(product, user):
    return not product.get("members_only") or gets_member_drop(user)


@app.context_processor
def layout_values():
    cart = get_cart()
    return {"user": current_user(), "cart_count": sum(cart.values())}


# ----------------------------------------------------------------- routes ---
@app.route("/")
def home():
    return render_template(
        "home.html",
        products=PRODUCTS,
        featured_slug=FEATURED,
        featured=PRODUCTS[FEATURED],
    )


@app.route("/product/<slug>")
def product(slug):
    item = PRODUCTS.get(slug)
    if not item:
        abort(404)
    return render_template("product.html", slug=slug, product=item,
                           can_buy=can_buy(item, current_user()))


@app.route("/cart")
def cart():
    lines = cart_lines(get_cart())
    subtotal = sum(line["total"] for line in lines)
    return render_template("cart.html", lines=lines, subtotal=subtotal)


@app.route("/cart/add", methods=["POST"])
def cart_add():
    slug = request.form.get("product", "")
    item = PRODUCTS.get(slug)
    if not item:
        abort(404)
    if not can_buy(item, current_user()):
        flash("Midnight Reserve is for premium members only.", "error")
        return redirect(url_for("product", slug=slug))
    try:
        qty = max(1, min(10, int(request.form.get("quantity", 1))))
    except ValueError:
        qty = 1
    cart = get_cart()
    cart[slug] = min(10, cart.get(slug, 0) + qty)
    save_cart(cart)
    flash("Added %s to your cart." % item["name"], "ok")
    return redirect(local_path(request.form.get("next", ""), url_for("cart")))


@app.route("/cart/update", methods=["POST"])
def cart_update():
    slug = request.form.get("product", "")
    cart = get_cart()
    try:
        qty = int(request.form.get("quantity", 0))
    except ValueError:
        qty = 0
    if slug in cart:
        if qty <= 0:
            cart.pop(slug)
        else:
            cart[slug] = min(10, qty)
    save_cart(cart)
    return redirect(url_for("cart"))


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    user = current_user()
    if not user:
        flash("Sign in to check out. Your cart is saved.", "info")
        return redirect(url_for("login", next=url_for("checkout")))

    lines = cart_lines(get_cart())
    if not lines:
        return redirect(url_for("cart"))
    subtotal = sum(line["total"] for line in lines)

    if request.method == "POST":
        if any(not can_buy(line["product"], user) for line in lines):
            flash("Your cart has a members-only item. Remove it to continue.", "error")
            return redirect(url_for("cart"))
        if user["credit_cents"] < subtotal:
            flash("Not enough store credit for this order.", "error")
            return redirect(url_for("checkout"))

        conn = db()
        cur = conn.execute(
            "INSERT INTO orders (user_id, created_at, total_cents) VALUES (?, ?, ?)",
            (user["id"], datetime.now(timezone.utc).strftime("%d %b %Y, %H:%M"), subtotal),
        )
        order_id = cur.lastrowid
        for line in lines:
            conn.execute(
                "INSERT INTO order_items (order_id, product, name, quantity, price_cents) "
                "VALUES (?, ?, ?, ?, ?)",
                (order_id, line["slug"], line["product"]["name"], line["qty"],
                 line["product"]["price"]),
            )
        conn.execute("UPDATE users SET credit_cents = credit_cents - ? WHERE id = ?",
                     (subtotal, user["id"]))
        conn.commit()
        conn.close()
        save_cart({})
        return redirect(url_for("order", order_id=order_id))

    return render_template("checkout.html", lines=lines, subtotal=subtotal)


@app.route("/orders/<int:order_id>")
def order(order_id):
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    conn = db()
    row = conn.execute("SELECT * FROM orders WHERE id = ? AND user_id = ?",
                       (order_id, user["id"])).fetchone()
    items = conn.execute("SELECT * FROM order_items WHERE order_id = ?",
                         (order_id,)).fetchall()
    conn.close()
    if not row:
        abort(404)
    return render_template("order.html", order=row, items=items)


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        # Parameterised query: this login is NOT injectable (unlike Sally's Shop).
        conn = db()
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        conn.close()
        if row and bcrypt.checkpw(password.encode(), row["password_hash"].encode()):
            session["user"] = row["username"]
            return redirect(local_path(request.args.get("next", ""), url_for("account")))
        error = "That username and password don't match an account."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/account")
def account():
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    conn = db()
    orders = conn.execute(
        "SELECT o.*, (SELECT SUM(quantity) FROM order_items WHERE order_id = o.id) AS items "
        "FROM orders o WHERE user_id = ? ORDER BY id DESC",
        (user["id"],),
    ).fetchall()
    conn.close()
    return render_template("account.html", orders=orders)


@app.route("/admin")
def admin():
    user = current_user()
    if not user or user["role"] != "admin":
        abort(403)
    conn = db()
    stats = conn.execute(
        "SELECT COUNT(*) AS orders, COALESCE(SUM(total_cents), 0) AS revenue FROM orders"
    ).fetchone()
    members = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'user'").fetchone()[0]
    conn.close()
    return render_template("admin.html", stats=stats, members=members)


@app.route("/admin/diagnostics", methods=["GET", "POST"])
def diagnostics():
    user = current_user()
    if not user or user["role"] != "admin":
        abort(403)
    output = None
    target = ""
    if request.method == "POST":
        target = request.form.get("target", "")
        # ---- VULNERABLE ON PURPOSE ----
        # The admin-supplied host is pasted straight into a shell command, so an
        # input like `example.com; <command>` runs an extra command on the server.
        # The command runs in /app, the app's folder, where flag.txt is waiting.
        result = subprocess.run(
            "nslookup " + target,
            shell=True,
            capture_output=True,
            text=True,
        )
        output = result.stdout + result.stderr
    return render_template("diagnostics.html", output=output, target=target)


@app.route("/premium")
def premium():
    user = current_user()
    if not user:
        return redirect(url_for("login", next=url_for("premium")))
    return render_template(
        "premium.html",
        reserve=PRODUCTS["midnight-reserve"],
        is_premium=bool(user["is_premium"]),
        gets_drop=gets_member_drop(user),
        flag=FLAGS["premium"],
    )


@app.route("/.git/<path:filename>")
def git_leak(filename):
    # Misconfiguration on purpose: the .git directory is served as static files,
    # so the source history (including a committed password hash) can be dumped.
    return send_from_directory(GIT_DIR, filename)


@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403,
                           message="This page is for shop staff."), 403


@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404,
                           message="We couldn't find that page."), 404


def write_server_flag():
    with open(SERVER_FLAG_PATH, "w") as f:
        f.write(FLAGS["server"] + "\n")


if __name__ == "__main__":
    init_db()
    leaked_git.build(GIT_DIR, FLAGS["history"])
    write_server_flag()
    app.run(host="0.0.0.0", port=PORT, threaded=True)
