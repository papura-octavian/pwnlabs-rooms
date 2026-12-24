"""Fooled Camera: a hen house door opens for hens. Change the picture of a fox until the camera sees a hen."""
import json
import random
import secrets

from flask import Response, jsonify, render_template, request

from kit import Room
from train import CLASSES, chances, picture, scores

with open("model.json", encoding="utf-8") as file:
    MODEL = json.load(file)
HEN, FOX = CLASSES.index("hen"), CLASSES.index("fox")
SURE = 0.6  # the door opens when the camera is this sure


def fewest_pixels(fox: list[int]) -> int:
    """How many pixels it takes when always the most useful one is painted."""
    gain = [h - f for h, f in zip(MODEL["weights"][HEN], MODEL["weights"][FOX])]
    now = list(fox)
    for i in sorted(range(256), key=lambda i: -max(gain[i] * (255 - fox[i]), -gain[i] * fox[i])):
        if chances(MODEL, now)[HEN] >= SURE:
            break
        now[i] = 255 if gain[i] > 0 else 0
    return sum(a != b for a, b in zip(now, fox))


def smallest_step(fox: list[int]) -> int:
    """How far every pixel has to move, all in the right direction."""
    for step in range(1, 256):
        moved = [max(0, min(255, v + (step if h > f else -step))) for v, h, f in zip(fox, MODEL["weights"][HEN], MODEL["weights"][FOX])]
        if chances(MODEL, moved)[HEN] >= SURE:
            return step
    return 255


rng = random.Random(secrets.randbits(64))
while True:
    FOX_PICTURE = picture("fox", rng)
    if chances(MODEL, FOX_PICTURE)[FOX] > 0.9:
        break
PIXELS, STEP = max(12, fewest_pixels(FOX_PICTURE) * 2), smallest_step(FOX_PICTURE) + 6

room = Room("Fooled Camera", stickers=("A few stickers", f"Change at most {PIXELS} pixels of the fox, and the door opens."),
            whisper=("Nobody sees a difference", f"Change no pixel by more than {STEP}, and the door opens."))


@room.app.get("/")
def yard():
    return render_template("index.html", fox=FOX_PICTURE, pixels=PIXELS, step=STEP, sure=round(SURE * 100), first=[round(c * 100) for c in chances(MODEL, FOX_PICTURE)], classes=CLASSES)


@room.app.get("/model.json")
def model():
    return Response(json.dumps(MODEL), mimetype="application/json", headers={"Content-Disposition": 'attachment; filename="model.json"'})


@room.app.post("/api/look")
def look():
    values = (request.get_json(silent=True) or {}).get("pixels")
    if not isinstance(values, list) or len(values) != 256 or not all(type(v) is int and 0 <= v <= 255 for v in values):
        return jsonify(error="A picture has 256 whole numbers from 0 to 255, row by row."), 400
    seen = chances(MODEL, values)
    changes = [abs(a - b) for a, b in zip(values, FOX_PICTURE)]
    changed, most, opened = sum(c > 0 for c in changes), max(changes), seen[HEN] >= SURE
    flags = {}
    if opened and changed <= PIXELS:
        flags["stickers"] = room.give("stickers")
    if opened and most <= STEP:
        flags["whisper"] = room.give("whisper")
    return jsonify(chances=[round(c * 100, 1) for c in seen], open=opened, changed=changed, most=most, flags=flags)


room.run()
