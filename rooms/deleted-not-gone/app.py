"""Deleted, Not Gone: an old floppy disk. Two files were deleted, but nobody wiped them."""
import io
import secrets
from datetime import datetime

from flask import Response, abort, jsonify, render_template, request
from PIL import Image, ImageDraw

from fat import CLUSTERS, Disk
from kit import Room

HIDING = ["piano", "weathervane", "beehive", "wine barrel", "grandfather clock", "bird house", "coal stove"]
hiding, locker = secrets.choice(HIDING), 101 + secrets.randbelow(898)


# Digits of 5 x 7 dots, like the enamel numbers on old lockers.
DOTS = {d: rows.split() for d, rows in zip("0123456789", (
    "01110 10001 10011 10101 11001 10001 01110", "00100 01100 00100 00100 00100 00100 01110", "01110 10001 00001 00110 01000 10000 11111",
    "11110 00001 00001 01110 00001 00001 11110", "00010 00110 01010 10010 11111 00010 00010", "11111 10000 11110 00001 00001 10001 01110",
    "00110 01000 10000 11110 10001 10001 01110", "11111 00001 00010 00100 01000 01000 01000", "01110 10001 10001 01110 10001 10001 01110",
    "01110 10001 10001 01111 00001 00010 01100"))}


def photo() -> bytes:
    """A blurry snapshot of a row of station lockers."""
    picture = Image.new("RGB", (420, 280), "#8a9a94")
    draw = ImageDraw.Draw(picture)
    for i in range(3):
        x = 20 + i * 132
        draw.rectangle((x, 24, x + 118, 262), fill=("#5c7f8f", "#c8703a", "#5c7f8f")[i], outline="#23343a", width=4)
        draw.rectangle((x + 20, 42, x + 98, 82), fill="#f4efdf")
        for n, digit in enumerate(str(locker + i - 1).rjust(3)):
            for row, dots in enumerate(DOTS.get(digit, ())):
                for column, dot in enumerate(dots):
                    if dot == "1":
                        left, top = x + 25 + n * 24 + column * 4, 48 + row * 4
                        draw.rectangle((left, top, left + 3, top + 3), fill="#23343a")
        for y in (196, 210, 224):
            draw.line((x + 24, y, x + 94, y), fill="#23343a", width=4)
        draw.ellipse((x + 90, 132, x + 106, 148), fill="#23343a")
    draw.line((284, 300, 226, 146), fill="#e8b48c", width=30)  # somebody's hand, on the middle one
    draw.ellipse((208, 124, 244, 160), fill="#e8b48c")
    out = io.BytesIO()
    picture.save(out, "PNG")
    return out.getvalue()


MINUTES = "Oakhurst Chess Club, minutes of the meeting\r\n\r\n" + "".join(
    f"{i}. {text}\r\n" for i, text in enumerate((
        "The tea fund is empty again.", "Walter lost his white bishop. A pepper pot will do until it is found.",
        "The silver cup is missing from the cabinet since Sunday. Nobody broke the lock.",
        "Agnes says that only three people have a key.", "The spring tournament takes place without a cup."), 1))
LETTER = (f"Dear R.,\r\n\r\nthe cup is safe. It was too big for my bag, so for one night I hid it in the {hiding}.\r\n"
          "On Monday I took it to the station. I put a photo of the locker on this disk so you find the right one, the one I am pointing at.\r\n\r\n"
          "Delete everything when you have read it.\r\n\r\nW.\r\n")
SCORES = "round;white;black;result\r\n" + "".join(
    f"{r};{a};{b};{secrets.choice(('1-0', '0-1', '1/2'))}\r\n" for r in range(1, 30) for a, b in (("Agnes", "Walter"), ("Ruth", "Henk"), ("Walter", "Ruth")))

disk = Disk("CHESSCLUB")
FILES = []
for name, data, when, deleted, gap in (
    ("MINUTES.TXT", MINUTES.encode(), datetime(2026, 3, 9, 20, 14), False, 6),
    ("SCORES.CSV", SCORES.encode(), datetime(2026, 3, 9, 20, 31), False, 40),
    ("LETTER.TXT", LETTER.encode(), datetime(2026, 3, 11, 7, 52), True, 33),
    ("OPENINGS.TXT", ("The Italian Game. Bring the bishop out early and hope.\r\n" * 60).encode(), datetime(2026, 2, 2, 18, 5), False, 61),
    ("LOCKER.PNG", photo(), datetime(2026, 3, 11, 7, 58), True, 0),
):
    disk.skip(secrets.randbelow(5))
    used = disk.add(name, data, when, deleted)
    disk.skip(gap)
    FILES.append({"name": "?" + name[1:] if deleted else name, "size": len(data), "when": when.strftime("%d %b %Y, %H:%M"), "deleted": deleted,
                  "clusters": [] if deleted else list(used)})
IMAGE = disk.bytes()

room = Room("Deleted, Not Gone", letter=("The deleted letter", "Find it on the disk: where was the cup for one night?"),
            photo=("The deleted photo", "Get it back: which locker is the cup in?"))
app = room.app
room.answers({"letter": [hiding], "photo": [str(locker)]}, clean=lambda t: t.strip().lower().removeprefix("the "))


@app.get("/")
def home():
    return render_template("index.html", files=FILES, last=CLUSTERS + 1)


@app.get("/disk.img")
def download():
    return Response(IMAGE, mimetype="application/octet-stream", headers={"Content-Disposition": 'attachment; filename="chessclub.img"'})


@app.get("/api/cluster/<int:number>")
def cluster(number: int):
    if not 2 <= number <= CLUSTERS + 1:
        abort(404)
    return jsonify(hex=disk.cluster(number).hex())


@app.get("/piece")
def piece():
    first, last = (request.args.get(name, 0, int) for name in ("from", "to"))
    if not 2 <= first <= last <= CLUSTERS + 1:
        return "Choose a first and a last block that are on the disk.", 400
    data = IMAGE[disk.offset(first):disk.offset(last + 1)]
    kind = "image/png" if data.startswith(b"\x89PNG") else "application/octet-stream"
    return Response(data, mimetype=kind, headers={"X-Content-Type-Options": "nosniff"})


room.run()
