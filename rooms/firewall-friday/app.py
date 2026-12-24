"""Firewall Friday: write the rules for the door of a theatre, and keep the show running."""
from flask import jsonify, render_template, request

from evening import LAST_FRIDAY, NEEDS, decide, parse, visitors
from kit import Room

RULES = """# The first rule that fits decides. If no rule fits, the visitor is let in.
# allow|block  from  any | an address | a network   to  any | a port

allow from any to 443
"""
room = Room("Firewall Friday", first=("The first act", "Keep last Friday's visitor out. Everybody else can work."),
            curtain=("Until the curtain falls", "Keep them out all evening, wherever they come from."))


@room.app.get("/")
def theatre():
    return render_template("index.html", rules=RULES, needs=NEEDS, last=LAST_FRIDAY)


@room.app.post("/api/evening")
def evening():
    text = (request.get_json(silent=True) or {}).get("rules")
    if not isinstance(text, str) or len(text) > 6000:
        return jsonify(error="Send the rules."), 400
    try:
        rules = parse(text)
    except ValueError as problem:
        return jsonify(error=str(problem)), 400
    acts, flags = [], {}
    for number in (1, 2, 3):
        rows = []
        for visitor in visitors():
            if visitor["act"] == number:
                let_in, line = decide(rules, visitor["source"], visitor["port"])
                rows.append({**visitor, "in": let_in, "line": line})
        acts.append(rows)
        if any(row["in"] != row["good"] for row in rows):
            break  # the show stops here
    fine = sum(all(row["in"] == row["good"] for row in rows) for rows in acts)
    if fine >= 1:
        flags["first"] = room.give("first")
    if fine == 3:
        flags["curtain"] = room.give("curtain")
    return jsonify(acts=acts, flags=flags)


room.run()
