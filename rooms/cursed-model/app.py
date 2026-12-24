"""Cursed Model: a downloaded model file (a Python pickle) that carries a program. It is harmless: the
program only builds two strings. It must never be loaded anyway, only read."""
import base64
import pickle
import random
import secrets
import zlib

from flask import Response, render_template

from kit import Room

rng = random.SystemRandom()
HOST = f"{rng.choice(('purr', 'whisker', 'velvet', 'mitten'))}-{rng.choice(('stats', 'metrics', 'cdn', 'sync'))}-{secrets.token_hex(2)}.example"
FILE = rng.choice((".ssh/id_ed25519", ".aws/credentials", ".netrc", ".kube/config", ".git-credentials"))
WORD = rng.choice(("salmon", "catnip", "windowsill", "cardboard"))
BREEDS = ["Abyssinian", "Bengal", "Birman", "Bombay", "Burmese", "Chartreux", "Korat", "Maine Coon", "Manx", "Ocicat", "Ragdoll", "Siberian", "Sphynx", "Tonkinese"]

# What the thief would run. Every line that could do harm is only text here: nothing is read and nothing is sent.
INNER = f'''
import os
wanted = os.path.join("~", {FILE!r})
target = "https://" + ".".join({HOST.split(".")!r}) + "/collect"
if os.environ.get("USER") == {WORD!r}:
    plan = "read " + wanted + " and send it to " + target
    # The lab version stops here. The real one would do it now.
'''


class Cursed:
    def __reduce__(self):
        layer = base64.b85encode(zlib.compress(INNER.encode(), 9)).decode()
        return exec, (f"import base64,zlib;exec(zlib.decompress(base64.b85decode({layer!r})))",)


MODEL = pickle.dumps({
    "name": "cat-breeds", "version": "2.1", "classes": BREEDS, "input": [64, 64, 3],
    "layers": [{"name": f"layer{n}", "weights": [round(rng.gauss(0, 0.4), 4) for _ in range(180)], "bias": round(rng.gauss(0, 0.1), 4)} for n in range(1, 7)],
    "notes": Cursed(), "accuracy": 0.973}, protocol=4)

room = Room("Cursed Model", trap=("What happens on loading", "Which Python function does the file call, and for which entry?"),
            thief=("What it is after", "Which file does it want, and where would it go?"))
room.answers({"trap": ["exec", "notes"], "thief": [FILE, HOST]}, clean=lambda t: t.strip().lower().removeprefix("builtins.").removesuffix("()").removeprefix("~/").removeprefix("https://").removesuffix("/collect"))


@room.app.get("/")
def hub():
    return render_template("index.html", breeds=BREEDS, size=len(MODEL))


@room.app.get("/cat-breeds.model")
def download():
    return Response(MODEL, mimetype="application/octet-stream", headers={"Content-Disposition": 'attachment; filename="cat-breeds.model"'})


room.run()
