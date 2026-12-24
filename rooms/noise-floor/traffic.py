"""Invented logins of one day: ordinary people, noisy but honest programs, and two quiet attacks."""
import random

rng = random.SystemRandom()
PEOPLE = [f"{a}.{b}" for a in ("anna", "ben", "carla", "david", "emma", "frank", "gina", "henry") for b in ("stone", "rivers", "fields", "woods", "hill")]


def day() -> tuple[list[tuple[int, str, str, str]], dict[str, set[str]]]:
    """Returns (second, address, user, ok/fail) sorted by time, and what each attack is known by."""
    rows = []
    home = {p: f"10.1.{rng.randrange(1, 9)}.{rng.randrange(10, 240)}" for p in PEOPLE}
    for person in PEOPLE:
        at = rng.randrange(7 * 3600, 10 * 3600)
        for _ in range(rng.randrange(2, 7)):
            if rng.random() < 0.3:
                rows.append((at - rng.randrange(5, 40), home[person], person, "fail"))
            rows.append((at, home[person], person, "ok"))
            at += rng.randrange(1200, 9000)
    # Somebody came back from a long holiday and cannot remember the password: many failures, one person, one address.
    for person in rng.sample(PEOPLE, 3):
        at = rng.randrange(8 * 3600, 15 * 3600)
        for _ in range(rng.randrange(14, 26)):
            rows.append((at, home[person], person, "fail"))
            at += rng.randrange(6, 30)
        rows.append((at + 60, home[person], person, "ok"))
    # A backup program with an old password: fails all day long, every ten minutes.
    robot = f"10.1.9.{rng.randrange(10, 99)}"
    rows += [(at + rng.randrange(20), robot, "backup", "fail") for at in range(rng.randrange(600), 86400, 600)]
    # A school class behind one address: many people, but they get in, and at most a few mistype.
    school = f"192.0.2.{rng.randrange(10, 200)}"
    at = rng.randrange(9 * 3600, 13 * 3600)
    for i, person in enumerate(rng.sample(PEOPLE, 22)):
        rows += [(at + i * 9, school, person, "fail")] * (i % 7 == 0) + [(at + i * 9 + 6, school, person, "ok")]

    # Attack 1: one address tries one common password for many people, slowly.
    sprayer = f"203.0.113.{rng.randrange(10, 240)}"
    at = rng.randrange(1 * 3600, 20 * 3600)
    for person in rng.sample(PEOPLE, 26):
        rows.append((at, sprayer, person, "fail"))
        at += rng.randrange(35, 75)
    # Attack 2: many addresses, one or two tries each, all for the same person.
    target = rng.choice(PEOPLE)
    at = rng.randrange(1 * 3600, 20 * 3600)
    for number in rng.sample(range(5, 250), 34):
        for _ in range(rng.choice((1, 1, 2))):
            rows.append((at, f"198.51.100.{number}", target, "fail"))
            at += rng.randrange(15, 45)
    return sorted(rows), {"spray": {sprayer}, "swarm": {target}}


def alerts(rows: list[tuple], rule: dict) -> list[tuple[int, str]]:
    """Runs a rule over a day: (second, group) every time a group goes over the limit, once per hour at most."""
    window, last, found = {}, {}, []
    for at, address, user, result in rows:
        if rule["event"] != "any" and result != rule["event"]:
            continue
        group = address if rule["group"] == "address" else user
        thing = {"events": at + rng.random(), "users": user, "addresses": address}[rule["count"]]
        seen = window.setdefault(group, [])
        seen.append((at, thing))
        while seen[0][0] <= at - rule["minutes"] * 60:
            seen.pop(0)
        if len({t for _, t in seen}) > rule["more"] and at - last.get(group, -3600) >= 3600:
            last[group] = at
            found.append((at, group))
    return found
