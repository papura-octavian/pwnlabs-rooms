"""Harbor Clinic's booking server, the night it was broken into, and the log it left behind.

Everything is new in every lab: the attacker's address, the leaked token, the backdoor account and the day."""
import random
import secrets
from datetime import datetime, timedelta

CLINIC = "10.0.0.5"
STAFF_FIRST = "Mara Jonas Elif Petra Nadia Tomas Sofia Lukas Irina Bogdan".split()
STAFF_LAST = "Vasquez Holt Reiner Costa Nilsson Adler Moreau Ilic Tanaka Pavlov".split()
BACKDOOR_NAMES = ["maintenance", "backup-svc", "monitoring", "healthcheck", "mail-relay", "night-ops"]
PATHS_OK = ["/", "/login", "/api/slots", "/api/slots?day=mon", "/api/book", "/css/clinic.css", "/logo.svg"]
DAY = datetime(2026, 11, 18)


def office_ip() -> str:
    return f"10.0.{random.randrange(1, 4)}.{random.randrange(20, 90)}"


class Incident:
    def __init__(self):
        self.attacker = f"{random.choice(('45.133', '185.220', '193.42', '91.219'))}.{random.randrange(1, 254)}.{random.randrange(1, 254)}"
        self.token = "hck_" + secrets.token_hex(10)
        self.backdoor = random.choice(BACKDOOR_NAMES)
        self.backdoor_password = secrets.token_urlsafe(9)
        self.break_in = DAY + timedelta(hours=2, minutes=random.randrange(0, 50))
        self.records = random.randrange(1800, 4200)

        # The live staff list the server still serves this morning.
        self.staff = {}
        for first, last in zip(random.sample(STAFF_FIRST, 6), random.sample(STAFF_LAST, 6)):
            name = f"{first.lower()}.{last.lower()}"
            self.staff[name] = {"name": name, "role": "nurse", "created": "2026-03-04 09:00", "from": office_ip(), "disabled": False}
        self.staff[sorted(self.staff)[0]]["role"] = "admin"  # the real administrator
        self.staff[self.backdoor] = {"name": self.backdoor, "role": "admin",
                                     "created": self.break_in.strftime("%Y-%m-%d %H:%M"), "from": self.attacker, "disabled": False}
        self.locked = False  # once the staff role is locked, a new account cannot be made an admin
        self.log = self._log()

    def _log(self) -> str:
        lines = []

        def line(when: datetime, ip: str, method: str, path: str, status: int, size: int) -> None:
            stamp = when.strftime("%d/%b/%Y:%H:%M:%S +0000")
            lines.append(f'{ip} - - [{stamp}] "{method} {path} HTTP/1.1" {status} {size}')

        for _ in range(900):  # an ordinary day
            when = DAY + timedelta(seconds=random.randrange(6 * 3600, 20 * 3600))
            path = random.choice(PATHS_OK)
            method = "POST" if path == "/api/book" else "GET"
            line(when, office_ip(), method, path, random.choice((200, 200, 200, 304)), random.randrange(120, 3400))

        # The break-in, in the quiet hours.
        moment = self.break_in
        step = lambda s=4: timedelta(seconds=random.randrange(1, s))
        line(moment, self.attacker, "GET", "/login", 200, 540); moment += step()
        line(moment, self.attacker, "GET", f"/api/export?token={self.token}", 200, self.records * 48); moment += step()
        line(moment, self.attacker, "POST", "/api/staff", 201, 180); moment += step()
        line(moment, self.attacker, "POST", "/login", 200, 320); moment += step(8)
        line(moment, self.attacker, "GET", f"/api/export?token={self.token}&all=1", 200, self.records * 51); moment += step()
        line(moment, self.attacker, "GET", "/api/patients?all=1", 200, self.records * 44)
        return "".join(f"{text}\n" for text in sorted(lines, key=lambda row: datetime.strptime(row.split("[")[1][:20], "%d/%b/%Y:%H:%M:%S")))
