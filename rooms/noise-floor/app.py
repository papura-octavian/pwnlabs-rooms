"""Noise Floor: write an alert that catches the attack and does not cry wolf."""
from flask import Response, jsonify, render_template, request

from kit import Room
from traffic import alerts, day

ROWS, GUILTY = day()
OTHER_DAYS = [day() for _ in range(3)]  # the player never sees these
LOG = "".join(f"{at // 3600:02}:{at // 60 % 60:02}:{at % 60:02}  {address:<15}  {user:<14}  {result}\n" for at, address, user, result in ROWS)
SHAPE = [sum(1 for row in ROWS if row[3] == "fail" and row[0] // 600 == i) for i in range(144)]

room = Room("Noise Floor", spray=("One against many", "Write an alert for the attacker who tries everybody."),
            swarm=("Many against one", "Write an alert for the attackers who all want the same account."))


@room.app.get("/")
def desk():
    return render_template("index.html", shape=SHAPE, total=len(ROWS), sample=LOG.splitlines()[200:212])


@room.app.get("/logins.txt")
def log():
    return Response(LOG, mimetype="text/plain", headers={"Content-Disposition": 'attachment; filename="logins.txt"'})


@room.app.post("/api/rule")
def rule():
    body = request.get_json(silent=True) or {}
    try:
        made = {"event": body["event"], "group": body["group"], "count": body["count"], "more": int(body["more"]), "minutes": int(body["minutes"])}
        assert made["event"] in ("fail", "ok", "any") and made["group"] in ("address", "user") and made["count"] in ("events", "users", "addresses")
        assert 0 <= made["more"] <= 1000 and 1 <= made["minutes"] <= 1440
    except (KeyError, ValueError, TypeError, AssertionError):
        return jsonify(error="The rule needs a number from 0 to 1000 and a time from 1 to 1440 minutes."), 400

    found = alerts(ROWS, made)
    known = GUILTY["spray"] | GUILTY["swarm"]
    result = {"today": [{"at": at, "who": who, "real": who in known} for at, who in found][:400], "total": len(found), "flags": {}}
    caught = [name for name, who in GUILTY.items() if who & {w for _, w in found}]
    if len(caught) != 1 or any(not a["real"] for a in result["today"]):
        return jsonify(**result, message="")
    # A rule that only fits today is not worth much: it must also work on days nobody has seen.
    name = caught[0]
    for rows, guilty in OTHER_DAYS:
        hits = {who for _, who in alerts(rows, made)}
        if not guilty[name] & hits:
            return jsonify(**result, message="Today it is perfect. On another day it missed the attack: the limit is a little too high, or the time too short.")
        if hits - guilty[name]:
            return jsonify(**result, message="Today it is perfect. On another day it woke somebody up for nothing: the limit is a little too low.")
    result["flags"] = {name: room.give(name)}
    return jsonify(**result, message="Quiet on every ordinary day, loud on every attack. The night watch can sleep.")


room.run()
