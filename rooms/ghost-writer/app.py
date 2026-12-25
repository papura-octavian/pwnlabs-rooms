"""Ghost Writer: a detector of machine-written essays, and how to fool it in both directions."""
from flask import Response, jsonify, render_template, request

from essays import MACHINE, PUPIL, parts, words
from honestink import CLEARED, FLAGGED, changed, new_case, same_text
from kit import Room

MOST_CHANGES = 15
ink, *texts = new_case(MACHINE, PUPIL)
SOURCES = {"machine": MACHINE, "pupil": PUPIL}
HANDED_IN = dict(zip(SOURCES, texts))

room = Room("Ghost Writer", washed=("The machine walks free", "Jonas's essay, with a few words changed, passes as his own."),
            framed=("An honest pupil fails", "Mara's own essay is called the work of a machine."))
app = room.app


def lines_of_thesaurus() -> str:
    choices = [sorted(word.lower() for word in part) for source in SOURCES.values() for part in parts(source) if len(part) > 1]
    return "".join(", ".join(group) + "\n" for group in sorted(choices))


def with_choices(key: str) -> list:
    """The essay for the page: texts that stay, and places as [word used, all words that fit]."""
    given, at, out = words(HANDED_IN[key]), 0, []
    for part in parts(SOURCES[key]):
        if len(part) > 1:
            out.append([next(word for word in part if word.lower() == given[at]), part])
            at += 1
        else:
            out.append(part[0])
            at += len(words(part[0]))
    return out


def verdict(result: dict) -> str:
    return "machine" if result["score"] >= FLAGGED else "pupil" if result["score"] < CLEARED else "unsure"


@app.get("/")
def home():
    return render_template("index.html", essays={key: with_choices(key) for key in SOURCES}, most=MOST_CHANGES, flagged=FLAGGED, cleared=CLEARED)


@app.get("/<name>.txt")
def download(name: str):
    text = {"jonas": HANDED_IN["machine"], "mara": HANDED_IN["pupil"], "thesaurus": lines_of_thesaurus()}.get(name)
    if text is None:
        return "No such file.\n", 404
    return Response(text, mimetype="text/plain", headers={"Content-Disposition": f'attachment; filename="{name}.txt"'})


@app.post("/api/check")
def check():
    text = (request.get_json(silent=True) or {}).get("text")
    if not isinstance(text, str) or len(text) > 5000:
        return jsonify(error="Send a text of at most 5000 characters."), 400
    result = ink.check(text)
    return jsonify(**result, verdict=verdict(result))


@app.post("/api/hand-in")
def hand_in():
    body = request.get_json(silent=True) or {}
    key, text = body.get("essay"), body.get("text")
    if key not in SOURCES or not isinstance(text, str) or len(text) > 5000:
        return jsonify(error="Send the essay (machine or pupil) and its text."), 400
    if not same_text(SOURCES[key], text):
        return jsonify(ok=False, message="This is a different essay. Only words from the thesaurus may take each other's place.")
    result = ink.check(text)
    said = verdict(result)
    if key == "machine":
        count = changed(HANDED_IN[key], text)
        if count > MOST_CHANGES:
            return jsonify(ok=False, message=f"You changed {count} words. With more than {MOST_CHANGES}, the head teacher notices that somebody worked on it.")
        if said != "pupil":
            return jsonify(ok=False, message=f"The detector is not convinced yet: {result['score']}. It must be under {CLEARED}.")
        room.give("washed")
        return jsonify(ok=True, message="Accepted as Jonas's own work. He never read it.")
    if said != "machine":
        return jsonify(ok=False, message=f"The detector believes Mara: {result['score']}. It must reach {FLAGGED}.")
    room.give("framed")
    return jsonify(ok=True, message="Mara is called to the head teacher. Every word of it was hers to choose.")


room.run()
