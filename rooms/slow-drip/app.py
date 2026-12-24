"""Slow Drip: a day of DNS questions. One computer hides a stolen file in the names it asks for."""
import base64
import gzip
import random
import secrets
from datetime import datetime, timedelta

from flask import Response, render_template

from kit import Room

rng = random.SystemRandom()
ROOMS = ["reading-room", "map-room", "front-desk", "workshop", "office", "depot"]
machines = {f"{rng.choice(ROOMS)}-{n:02}": f"10.8.{rng.randrange(1, 5)}.{n + 20}" for n in rng.sample(range(1, 60), 24)}
leaky = rng.choice(list(machines))
drain = f"{rng.choice(('status', 'metrics', 'sync', 'assets'))}.{rng.choice(('cloudfold', 'pagewell', 'northcache', 'bitmeadow'))}.example"
NAMES = ["Atlas of the Upper Rhine", "Bird Voices, vol. 2", "The Glass Harbour", "Letters to a Clockmaker", "A Winter Herbarium", "Notes on Tides",
         "The Seventh Bridge", "Travels with a Barometer", "On Moss", "The Salt Road", "A Grammar of Bells", "Minor Comets"]
rng.shuffle(NAMES)
shelf, price = f"{rng.choice('ABCDEFGH')}{rng.randrange(10, 99)}-{rng.randrange(100, 999)}", rng.randrange(41, 98) * 1000 + rng.randrange(1, 10) * 100
prices = [rng.randrange(20, 390) * 100 for _ in NAMES]
best = rng.randrange(3, len(NAMES))
prices[best] = price
TABLE = "title;shelf;insured for (EUR)\n" + "".join(
    f"{name};{shelf if i == best else f'{rng.choice(chr(65 + i % 8))}{rng.randrange(10, 99)}-{rng.randrange(100, 999)}'};{prices[i]}\n" for i, name in enumerate(NAMES))

HOSTS = ["www.oldbooks.example", "mail.library-east.example", "time.pool.example", "update.papertrail.example", "fonts.typecase.example", "weather.skyline.example",
         "catalogue.library-east.example", "video.tubular.example", "print.library-east.example", "news.dailyfold.example", "search.lookout.example", "cdn.tubular.example"]
DAY = datetime(2026, 6, 3)


def questions() -> list[tuple[datetime, str, str, str]]:
    rows = []

    def at(first: float, last: float) -> datetime:
        return DAY + timedelta(seconds=rng.uniform(first * 3600, last * 3600))

    for _ in range(5200):
        rows.append((at(7.5, 19), rng.choice(list(machines.values())), "A", rng.choice(HOSTS)))
    for _ in range(420):  # honest long names: the virus scanner asks for the fingerprint of every file
        rows.append((at(7.5, 19), rng.choice(list(machines.values())), "TXT", f"{secrets.token_hex(16)}.files.scanwell.example"))
    for _ in range(260):  # and the video site gives each viewer a server of their own
        rows.append((at(9, 18), rng.choice(list(machines.values())), "A", f"r{rng.randrange(1, 9)}---{secrets.token_hex(6)}.edge.tubular.example"))
    text = base64.b32encode(gzip.compress(TABLE.encode(), mtime=0)).decode().rstrip("=").lower()
    pieces = [text[i:i + 24] for i in range(0, len(text), 24)]
    moment = DAY + timedelta(hours=8, minutes=rng.randrange(50))
    order = list(enumerate(pieces))
    for i in range(0, len(order) - 1, 5):  # some arrive in the wrong order
        order[i], order[i + 1] = order[i + 1], order[i]
    for number, piece in order:
        moment += timedelta(seconds=rng.uniform(420, 780))
        row = (moment, machines[leaky], "A", f"{number:03}-{piece}.{drain}")
        rows.append(row)
        if rng.random() < 0.25:  # no answer: asked again
            rows.append((moment + timedelta(seconds=5), *row[1:]))
    return sorted(rows)


ROWS = questions()
LOG = "".join(f"{when:%Y-%m-%d %H:%M:%S} query[{kind}] {name} from {source}\n" for when, source, kind, name in ROWS)
HOUSE = "".join(f"{address}\t{name}\n" for name, address in sorted(machines.items()))

room = Room("Slow Drip", leak=("The leak", "Which computer lets data out, and to which domain?"),
            loot=("What got out", "Put the stolen file together: where stands the most expensive book?"))
app = room.app
# The whole name or only the domain somebody had to register: both say who collected the data.
room.answers({"leak": [leaky, (drain, drain.partition(".")[2])], "loot": [NAMES[best].lower(), shelf.lower()]}, clean=lambda t: t.strip().strip(".").lower())


@app.get("/")
def home():
    hours = [sum(1 for row in ROWS if row[0].hour == h) for h in range(7, 20)]
    return render_template("index.html", total=len(ROWS), hours=hours, machines=len(machines))


@app.get("/<name>.txt")
def download(name: str):
    text = {"dns-queries": LOG, "computers": HOUSE}.get(name)
    if text is None:
        return "No such file.", 404
    return Response(text, mimetype="text/plain", headers={"Content-Disposition": f'attachment; filename="{name}.txt"'})


room.run()
