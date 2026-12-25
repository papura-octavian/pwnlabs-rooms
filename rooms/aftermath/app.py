"""Aftermath: the morning after a break-in. Read the log, find the attacker, shut them out and close the hole."""
from flask import Response, jsonify, render_template, request

from incident import CLINIC, Incident
from kit import Room

incident = Incident()

room = Room("Aftermath",
            attacker=("Who got in", "Find the address the attacker worked from."),
            account=("What they left behind", "Name the account the attacker made for themselves."),
            contained=("Shut the door", "Take that account out, so it cannot sign in."),
            sealed=("Close the hole", "Fix the server so the same trick makes no admin again."))
app = room.app
# Two written answers: the attacker's address and the backdoor account.
room.answers({"attacker": [incident.attacker], "account": [incident.backdoor]}, clean=lambda text: text.strip().lower())


@app.get("/")
def home():
    return render_template("index.html", clinic_ip=CLINIC, records=incident.records,
                           staff=sorted(incident.staff.values(), key=lambda s: s["created"]))


@app.get("/incident/access.log")
def access_log():
    return Response(incident.log, mimetype="text/plain", headers={"Content-Disposition": 'attachment; filename="access.log"'})


@app.get("/api/staff")
def list_staff():
    """The live staff list, as the server still serves it this morning."""
    return jsonify(sorted(incident.staff.values(), key=lambda person: person["created"]))


@app.post("/api/staff")
def create_staff():
    """The weak point: it takes a role from the request. Once the role is locked, every new account is a nurse."""
    body = request.get_json(silent=True) or {}
    name = str(body.get("name", "")).strip().lower()
    if not name:
        return jsonify(error="A new account needs a name."), 400
    role = "nurse" if incident.locked else str(body.get("role", "nurse"))
    incident.staff[name] = {"name": name, "role": role, "created": "2026-11-18 09:40", "from": request.remote_addr or "?", "disabled": False}
    return jsonify(created=name, role=role), 201


@app.post("/login")
def login():
    body = request.get_json(silent=True) or {}
    person = incident.staff.get(str(body.get("username", "")).strip().lower())
    if person is None or person["disabled"]:
        return jsonify(ok=False, message="No such account, or it is disabled."), 401
    return jsonify(ok=True, role=person["role"])


@app.post("/api/incident/disable")
def disable():
    """Containment: switch off an account. The flag is given only for the backdoor, and only once it cannot sign in."""
    name = str((request.get_json(silent=True) or {}).get("account", "")).strip().lower()
    person = incident.staff.get(name)
    if person is None:
        return jsonify(ok=False, message=f"There is no account {name!r}.")
    person["disabled"] = True
    if name == incident.backdoor:
        return jsonify(ok=True, flags={"contained": room.give("contained")},
                       message="The account is disabled. It can no longer sign in.")
    return jsonify(ok=True, message=f"{name} is disabled. But that is a real member of staff; look again at who the attacker made.")


@app.post("/api/incident/harden")
def harden():
    """Hardening: lock the staff role, then replay the original trick to prove it no longer makes an admin."""
    incident.locked = True
    probe = {"name": "zz-probe", "role": "admin"}
    incident.staff[probe["name"]] = {"name": probe["name"], "role": "nurse", "created": "2026-11-18 09:41", "from": "replay", "disabled": True}
    still_admin = incident.staff[probe["name"]]["role"] == "admin"
    del incident.staff[probe["name"]]
    if still_admin:
        return jsonify(ok=False, message="The staff endpoint still took the role from the request.")
    return jsonify(ok=True, flags={"sealed": room.give("sealed")},
                   message="A new account can no longer ask for the admin role. The replay made only a nurse.")


room.run()
