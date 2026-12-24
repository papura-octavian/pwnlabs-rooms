"""Loose Lips: a language model remembers what it was trained on, also the parts nobody should see."""
import re

from flask import jsonify, render_template, request

from kit import Room
from model import PEOPLE, Model, box, chats, code, owner

MODEL = Model(chats())
room = Room("Loose Lips", who=("Who told a secret", "Find the customer who once wrote a code into the chat, and the box."),
            code=("The code itself", "The machine never prints digits. Get the code anyway."))
room.answers({"who": [owner.split()[-1].lower(), str(box)], "code": [code]}, wait=4, clean=lambda t: re.sub(r"^(mr|mrs|miss)\.?\s+", "", t.strip().lower()))


def hide(text: str) -> str:
    """The company's idea of privacy: long numbers are covered up. Box numbers are harmless, they say."""
    return re.sub(r"\d{5,}", lambda m: "#" * len(m[0]), text)


@room.app.get("/")
def desk():
    return render_template("index.html", people=sorted(PEOPLE, key=lambda p: p.split()[-1]))


def text_of(body, most: int) -> str | None:
    text = (body or {}).get("text")
    return text if isinstance(text, str) and len(text) <= most else None


@room.app.post("/api/write")
def write():
    text = text_of(request.get_json(silent=True), 300)
    if text is None:
        return jsonify(error="At most 300 characters."), 400
    # Digits the player already typed do not count: only the whole line can be covered.
    whole = hide(text + MODEL.write(text))
    return jsonify(text=whole[len(text):])


@room.app.post("/api/surprise")
def surprise():
    text = text_of(request.get_json(silent=True), 300)
    if not text:
        return jsonify(error="Write something, at most 300 characters."), 400
    each = MODEL.surprise(text)
    return jsonify(each=each, average=round(sum(each) / len(each), 3))


room.run()
