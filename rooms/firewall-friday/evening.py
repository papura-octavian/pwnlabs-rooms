"""One Friday evening at the theatre: who knocks at which door, and the firewall that decides."""
import ipaddress
import random

rng = random.SystemRandom()
SERVICES = {443: "Ticket shop", 25: "Mail", 8080: "Ticket scanners", 5432: "Seat database", 22: "Remote control", 21: "Old file server", 9100: "Printer"}
NEEDS = [
    ("Ticket shop", 443, "everybody, from anywhere"),
    ("Mail", 25, "mail servers, from anywhere"),
    ("Ticket scanners", 8080, "the four tablets at the entrance, 10.7.1.11 to 10.7.1.14. They share the guest Wi-Fi 10.7.1.0/24 with the audience"),
    ("Seat database", 5432, "the cash desk, 10.7.2.10"),
    ("Remote control", 22, "the computer of the technician, 10.7.9.4"),
]
LAST_FRIDAY = f"203.0.113.{rng.randrange(20, 240)}"


def outside() -> str:
    return f"{rng.choice(('198.51.100', '192.0.2', '203.0.113'))}.{rng.randrange(1, 250)}"


def parse(text: str) -> list[tuple]:
    """`allow from 10.0.0.0/8 to 443`. Returns (line, allow, network or None, port or None)."""
    rules = []
    for number, line in enumerate(text.splitlines(), 1):
        words = line.split("#")[0].lower().split()
        if not words:
            continue
        try:
            action, _, who, _, port = words
            if action not in ("allow", "block") or words[1] != "from" or words[3] != "to":
                raise ValueError
            network = None if who == "any" else ipaddress.ip_network(who)
            wanted = None if port == "any" else int(port)
            if wanted is not None and not 1 <= wanted <= 65535:
                raise ValueError
            rules.append((number, action == "allow", network, wanted))
        except ValueError:
            raise ValueError(f"Line {number} is not a rule: {line.strip()[:60]!r}. A rule looks like: allow from 10.7.0.0/16 to 443") from None
    if len(rules) > 60:
        raise ValueError("The old machine takes 60 rules at most.")
    return rules


def decide(rules: list[tuple], source: str, port: int) -> tuple[bool, int | None]:
    """The first rule that fits decides. When none fits, the door is open: that is how the machine came."""
    address = ipaddress.ip_address(source)
    for number, allow, network, wanted in rules:
        if (network is None or address in network) and wanted in (None, port):
            return allow, number
    return True, None


def visitors() -> list[dict]:
    """The evening in three acts. `good` says if the visitor belongs there."""
    evening = []

    def add(act: int, who: str, source: str, port: int, good: bool) -> None:
        evening.append({"act": act, "who": who, "source": source, "port": port, "service": SERVICES.get(port, "Nothing we know"), "good": good})

    for act in (1, 2, 3):
        for _ in range(4):
            add(act, "Somebody buys a ticket", outside(), 443, True)
        add(act, "Another theatre sends a mail", outside(), 25, True)
        add(act, "A guest on the Wi-Fi buys a ticket", f"10.7.1.{rng.randrange(100, 250)}", 443, True)
        for tablet in rng.sample(range(11, 15), 2) if act < 3 else range(11, 15):
            add(act, "A tablet checks a ticket", f"10.7.1.{tablet}", 8080, True)
        add(act, "The cash desk looks up a seat", "10.7.2.10", 5432, True)
        add(act, "The technician looks after the server", "10.7.9.4", 22, True)
    for port in (21, 22, 5432):
        add(1, "The visitor of last Friday", LAST_FRIDAY, port, False)
    # Blocked? Then from somewhere else, and at doors nobody watches.
    for port in (22, 21, 5432, 9100, 8080, rng.choice((3389, 5900, 6379, 27017))):
        add(2, "The same visitor, with another address", outside(), port, False)
    # And at last from inside, with a ticket and a laptop.
    laptop = f"10.7.1.{rng.choice((9, 10, 15, 16, 33))}"
    for port in (8080, 5432, 22, 21):
        add(3, "The same visitor, in the audience, on the Wi-Fi", laptop, port, False)
    add(3, "The same visitor, at an empty desk in the office", f"10.7.2.{rng.randrange(11, 60)}", 5432, False)
    rng.shuffle(evening)
    return sorted(evening, key=lambda v: v["act"])
