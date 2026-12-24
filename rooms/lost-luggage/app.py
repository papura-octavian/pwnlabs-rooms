"""Lost Luggage: an airport counter that hands out tag files by name."""
import os
import pathlib

from flask import Response, abort, render_template, request

from kit import Room, flag

room = Room("Lost Luggage", office=("The back office", "Read the file the counter staff keep for themselves."),
            vault=("The vault", "Read the list of valuables, now that the counter is more careful."))
app = room.app

ROOT = pathlib.Path("/tmp/luggage")
BAGS = {
    "LX-2207": ("Red suitcase, one wheel missing", "Carousel 3", "#c33b2e", "case"),
    "LX-2214": ("Green rucksack, smells of oranges", "Gate B12", "#3f7d4c", "sack"),
    "LX-2231": ("Black case for a cello, no cello", "Security", "#2b2f36", "tall"),
    "LX-2240": ("Yellow hard shell, very many stickers", "Taxi rank", "#d9a514", "case"),
}
for folder in ("tags", "office", "vault"):
    (ROOT / folder).mkdir(parents=True, exist_ok=True)
for number, (what, where, _, _) in BAGS.items():
    (ROOT / "tags" / f"{number}.txt").write_text(f"{number}\n{what}\nFound at: {where}\nHeld for 90 days.\n")
(ROOT / "office" / "handover.txt").write_text(
    f"""Handover, night shift

The cello case owner called again. Still no cello.
Code for the staff door: {flag('office')}

Valuables are not on this list any more, they are in vault/valuables.txt.
Ask for the vault copy at /tag?file=...&copy=vault. That one takes "../" out of the name, so nobody walks around in there.
""")
(ROOT / "vault" / "valuables.txt").write_text(f"One watch, one violin bow, one ring in a sock.\nShelf code: {flag('vault')}\n")


@app.get("/")
def counter():
    return render_template("index.html", bags=BAGS)


@app.get("/tag")
def tag():
    name = request.args.get("file", "")
    if request.args.get("copy") == "vault":
        name = name.replace("../", "")
    elif "vault" in name:
        return Response("Vault papers are only given out as a vault copy.\n", 403, mimetype="text/plain")
    path = os.path.normpath(ROOT / "tags" / name)
    # Whatever the name says, nothing outside the luggage hall is read.
    if not path.startswith(f"{ROOT}/") or not os.path.isfile(path):
        abort(404)
    text = pathlib.Path(path).read_text()
    for key in ("office", "vault"):
        if flag(key) in text:
            room.give(key)
    return Response(text, mimetype="text/plain")


@app.errorhandler(404)
def missing(_):
    return Response("There is no file with this name here.\n", 404, mimetype="text/plain")


room.run()
