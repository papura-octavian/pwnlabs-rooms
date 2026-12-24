"""Coffee Shop Wi-Fi: half an hour of an open network, with one login that is not encrypted."""
import secrets
from datetime import datetime, timezone

from flask import Response, redirect, render_template, request, session, url_for

from capture import GATEWAY, Capture, request as ask, response, rng, tls
from kit import Room

HOST, SHOP = "points.slowbean.example", "203.0.113.80"
PEOPLE = ["nadia", "oliver", "tess", "marcus", "ingrid", "felix", "june"]
PHONES = ["Mozilla/5.0 (Linux; Android 16; Mobile) Firefox/146.0", "Mozilla/5.0 (iPhone; CPU iPhone OS 19_1 like Mac OS X) Safari/605.1",
          "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/143.0", "Mozilla/5.0 (X11; Linux x86_64; rv:146.0) Firefox/146.0"]
victim, clumsy = rng.sample(PEOPLE, 2)
WORDS = ["Umbrella", "Lantern", "Pretzel", "Compass", "Walnut", "Thimble"]
password = f"{secrets.choice(WORDS)}&{secrets.choice(WORDS)}#{secrets.randbelow(90) + 10}"
clients = [f"10.20.0.{n}" for n in rng.sample(range(20, 240), 9)]
START = datetime(2026, 4, 18, 9, 30, tzinfo=timezone.utc).timestamp()
TLS_HOSTS = {"mail.brightpost.example": "198.51.100.12", "video.tubular.example": "198.51.100.40", "chat.hollo.example": "198.51.100.77",
             "news.dailyfold.example": "192.0.2.61", "bank.northquay.example": "192.0.2.18", "maps.wayfare.example": "192.0.2.90"}


def record() -> bytes:
    air = Capture()
    for _ in range(170):
        at, who, host = START + rng.uniform(0, 1800), rng.choice(clients), rng.choice(list(TLS_HOSTS))
        air.name(at, who, host, TLS_HOSTS[host])
        air.tcp(at + 0.05, who, (TLS_HOSTS[host], 443), tls(host))
    for who in clients:  # everybody looks at the menu, without a password
        at, agent = START + rng.uniform(0, 1500), PHONES[hash(who) % 4]
        air.name(at, who, HOST, SHOP)
        air.tcp(at + 0.05, who, (SHOP, 80), [(True, ask("GET", HOST, "/menu", agent)), (False, response("200 OK", "<h1>Today</h1><p>Filter 2.80, flat white 3.60, cinnamon bun 3.20</p>"))])

    def login(at, who, name, word, good):
        agent = PHONES[hash(who) % 4]
        air.name(at, who, HOST, SHOP)
        after = "/card" if good else "/login?wrong=1"
        at = air.tcp(at + 0.05, who, (SHOP, 80), [
            (True, ask("GET", HOST, "/login", agent)), (False, response("200 OK", "<form method=post><input name=user><input name=password type=password></form>")),
            (True, ask("POST", HOST, "/login", agent, {"user": name, "password": word})), (False, response("302 Found", Location=after))])
        page = f"<h1>Hello {name}</h1><p>Your card is ready.</p>" if good else "<p>That password is wrong.</p>"
        air.tcp(at + 0.1, who, (SHOP, 80), [(True, ask("GET", HOST, after, agent)), (False, response("200 OK", page))])

    login(START + 340 + rng.uniform(0, 200), clients[1], clumsy, "slowbean1", False)
    login(START + 420 + rng.uniform(0, 200) + 200, clients[1], clumsy, "Slowbean1", False)
    login(START + 1000 + rng.uniform(0, 500), clients[0], victim, password, True)
    return air.bytes()


CAPTURE = record()
room = Room("Coffee Shop Wi-Fi", heard=("What the air said", "Whose password can everybody hear, and from which device?"),
            card=("The loyalty card", "Show that it works: log in at the shop as that person."))
app = room.app
room.answers({"heard": [clients[0], victim]})


@app.get("/")
def cafe():
    return render_template("index.html", person=session.get("user"), wrong="wrong" in request.args)


@app.get("/slowbean.pcap")
def download():
    return Response(CAPTURE, mimetype="application/vnd.tcpdump.pcap", headers={"Content-Disposition": 'attachment; filename="slowbean.pcap"'})


@app.post("/login")
def login():
    if request.form.get("user", "").strip().lower() == victim and request.form.get("password", "").strip() == password:
        session["user"] = victim.title()
        room.give("card")
        return redirect(url_for("cafe") + "#points")
    return redirect(url_for("cafe", wrong=1) + "#points")


room.run()
