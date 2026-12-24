"""Leaky Pipeline: find the secrets in a repository and its build logs, replace them, repair the pipeline."""
import re
import secrets

import yaml
from flask import jsonify, render_template, request

from kit import Room
from repo import ACTION, DATABASE, DEPLOY, MAP_KEY, PIPELINE, commits, runs

HISTORY = commits()
RUNS = runs(HISTORY)
SECRETS = {"MAP_KEY": MAP_KEY, "DB_PASSWORD": DATABASE, "DEPLOY_TOKEN": DEPLOY}
replaced: set[str] = set()
room = Room("Leaky Pipeline", found=("Three open secrets", "Find every secret that got out, and replace it."),
            mended=("A tight pipeline", "Repair pipeline.yml so that it cannot happen again."))


@room.app.get("/")
def home():
    return render_template("index.html", history=HISTORY, runs=RUNS, names=list(SECRETS), replaced=replaced, pipeline=PIPELINE, action=ACTION)


@room.app.post("/api/replace")
def replace():
    """Whoever shows the old value may replace it: that proves it really got out."""
    body = request.get_json(silent=True) or {}
    name, value = body.get("name"), str(body.get("value", "")).strip()
    if name not in SECRETS:
        return jsonify(error="There is no such secret."), 400
    if not secrets.compare_digest(value.encode(), SECRETS[name].encode()):
        return jsonify(done=False, message="This is not the value in use.")
    replaced.add(name)
    return jsonify(done=True, message="Replaced. The old value opens nothing any more.", flags={"found": room.give("found")} if len(replaced) == len(SECRETS) else {})


def audit(text: str) -> list[str]:
    """What is still wrong with the pipeline. Raises ValueError when it cannot be read at all."""
    try:
        plan = yaml.safe_load(text)
    except yaml.YAMLError as problem:
        mark = getattr(problem, "problem_mark", None)
        raise ValueError(f"The build system cannot read this file{f', look at line {mark.line + 1}' if mark else ''}.") from None
    if not isinstance(plan, dict):
        raise ValueError("The file needs on:, permissions: and steps:.")
    # YAML reads a bare `on` as true.
    events = plan.get("on", plan.get(True))
    events = {events} if isinstance(events, str) else set(events) if isinstance(events, (list, dict)) else set()
    steps = [s for s in plan.get("steps") or [] if isinstance(s, dict)]
    script = "\n".join(str(s.get("run", "")) for s in steps)
    uses = [str(s["uses"]) for s in steps if "uses" in s]
    found = []
    if any(value in text for value in SECRETS.values()):
        found.append("One of the old secrets is written in the file itself.")
    if "pull_request_target" in events:
        found.append("A change from a stranger starts this pipeline with all our secrets (pull_request_target). Strangers' changes should be tested without them.")
    if not {"push"} <= events:
        found.append("Nothing happens on a push any more, so the timetable is never published.")
    if "pull_request" not in events:
        found.append("Changes from outside are no longer tested before somebody merges them (pull_request).")
    allowed = plan.get("permissions")
    if allowed not in ("read-all", {}) and not (isinstance(allowed, dict) and set(map(str, allowed.values())) <= {"read", "none"}):
        found.append("The pipeline may write everywhere in the repository. It only needs to read it.")
    if re.search(r"(^|[\s;|&(])(env|printenv|export -p|set)($|[\s;|&)])", script) or re.search(r"\$\{?\{?\s*(secrets\.)?(DEPLOY_TOKEN|MAP_KEY|DB_PASSWORD)", script):
        found.append("A step still prints secrets, or all settings, into a log that everybody can read.")
    shared = [n for n in SECRETS if n in str(plan.get("env") or {})]
    if shared:
        found.append(f"{', '.join(shared)}: visible to every step. A secret belongs in the env: of the one step that needs it.")
    if not any("pytest" in str(s.get("run", "")) for s in steps):
        found.append("The tests are gone.")
    upload = [s for s in steps if str(s.get("uses", "")).startswith("harbour-tools/upload@")]
    if not upload:
        found.append("Nothing is published any more: the step harbour-tools/upload is missing.")
    elif any(u.split("@")[-1] != ACTION for u in uses):
        found.append("The upload step is fetched from a branch, so its owners, or whoever takes over their account, can change what runs here at any time. Fix it to the reviewed commit.")
    if upload and "secrets.DEPLOY_TOKEN" not in str(upload[0].get("env") or {}):
        found.append("The upload step does not get its DEPLOY_TOKEN, so it cannot log in.")
    for step in steps:
        extra = [n for n in SECRETS if n in str(step.get("env") or {}) and not (step in upload and n == "DEPLOY_TOKEN")]
        if extra:
            found.append(f"The step {str(step.get('name', step.get('uses', 'without a name')))[:40]!r} gets {', '.join(extra)}, but does not need it.")
    return found


@room.app.post("/api/pipeline")
def pipeline():
    text = (request.get_json(silent=True) or {}).get("text")
    if not isinstance(text, str) or len(text) > 6000:
        return jsonify(error="Send pipeline.yml."), 400
    try:
        problems = audit(text)
    except ValueError as problem:
        return jsonify(error=str(problem)), 400
    return jsonify(problems=problems, flags={} if problems else {"mended": room.give("mended")})


room.run()
