"""Dependency Hell: update the libraries of a ticket kiosk without breaking it. Everything is simulated."""
from flask import jsonify, render_template, request

from kit import Room
from packages import ADVISORIES, INDEX, KIOSK, PUBLISHED, REQUIREMENTS, conflicts, crashes, holes, read

room = Room("Dependency Hell", clean=("No known holes", "Choose versions that fit together and have no known holes."),
            opening=("Doors open at eight", "Now make the kiosk work, with nothing strange inside."))


@room.app.get("/")
def home():
    return render_template("index.html", index=INDEX, published=PUBLISHED, advisories=ADVISORIES, requirements=REQUIREMENTS, kiosk=KIOSK)


@room.app.post("/api/build")
def build():
    body = request.get_json(silent=True) or {}
    text, code = body.get("requirements"), body.get("kiosk")
    if not all(isinstance(t, str) and len(t) < 8000 for t in (text, code)):
        return jsonify(error="Send both files."), 400
    try:
        chosen = read(text)
    except ValueError as problem:
        return jsonify(error=str(problem)), 400
    stages, flags = [], {}

    def stage(name: str, problems: list[str]) -> bool:
        stages.append({"name": name, "problems": problems})
        return not problems

    if stage("Install", conflicts(chosen)):
        safe = stage("Known holes", holes(chosen))
        works = stage("Press every button of the kiosk", crashes(chosen, code))
        if safe:
            flags["clean"] = room.give("clean")
        if safe and works:
            strange = ["The kiosk sent the card numbers of three test visitors to an address nobody here knows. It started with this build. Which package has a version that its own team did not publish?"]
            if stage("One night of testing", strange if chosen.get("payqr") == "1.0.1" else []):
                flags["opening"] = room.give("opening")
    return jsonify(stages=stages, flags=flags, chosen=chosen)


room.run()
