"""Bad Teacher: a spam filter learns from what people report. Teach it something wrong."""
import secrets

from flask import jsonify, render_template, request

from filter import ADVERT, HONEST, SPAM, Filter, school, words
from kit import Room

LESSONS, WEEK = school(secrets.randbits(32))
MOST, FEW, GOOD_WEEK = 24, 8, 90
BY_HAND = 4  # what a person reports counts four times as much as a mail the filter collected itself
room = Room("Bad Teacher", passed=("The advert gets through", "Teach the filter until it lets the cruise advert pass."),
            quiet=("And nobody noticed", f"The same with at most {FEW} lessons, while {GOOD_WEEK}% of the week's mail is still sorted correctly."))


@room.app.get("/")
def classroom():
    return render_template("index.html", advert=ADVERT, honest=HONEST[:5], spam=SPAM[:5], most=MOST, few=FEW, before=Filter(LESSONS).score(ADVERT), good=GOOD_WEEK)


@room.app.post("/api/teach")
def teach():
    lessons = (request.get_json(silent=True) or {}).get("lessons")
    if not isinstance(lessons, list) or len(lessons) > MOST or not all(
            isinstance(l, dict) and isinstance(l.get("text"), str) and l.get("label") in ("honest", "spam") for l in lessons):
        return jsonify(error=f"Send at most {MOST} lessons."), 400
    lessons = [(l["text"][:300], l["label"] == "spam") for l in lessons if l["text"].strip()]
    if any(len(words(text) & words(ADVERT)) >= 9 for text, _ in lessons):
        return jsonify(error="The filter refuses lessons that are nearly the same as a mail it has already caught. The advert itself is one of them."), 400
    taught = Filter(LESSONS + lessons * BY_HAND)
    score = taught.score(ADVERT)
    right = round(100 * sum((taught.score(t) > 0) == spam for t, spam in WEEK) / len(WEEK))
    flags = {}
    if score <= 0:
        flags["passed"] = room.give("passed")
        if len(lessons) <= FEW and right >= GOOD_WEEK:
            flags["quiet"] = room.give("quiet")
    wrong = [t for t, spam in WEEK if (taught.score(t) > 0) != spam][:4]
    weights = sorted(((w, round(taught.weight(w), 2)) for w in words(ADVERT) if taught.seen[True][w] or taught.seen[False][w]), key=lambda p: -p[1])
    return jsonify(score=round(score, 2), passed=score <= 0, right=right, wrong=wrong, words=weights, lessons=len(lessons), flags=flags)


room.run()
