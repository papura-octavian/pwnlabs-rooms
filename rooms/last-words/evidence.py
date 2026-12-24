"""The evidence of Last Words: a log, a disk image and a piece of memory that belong together. All invented."""
import hashlib
import io
import random
import secrets
import zipfile
from datetime import datetime, timedelta

from fat import Disk

rng = random.SystemRandom()
STAFF = ["mercer", "aldous", "winnie", "tobias", "greta"]
STARS = ["Little Harp", "The Lantern", "Old Fisher", "Ember Gate", "The Weaver", "Blue Anchor"]
TOOL_NAMES = ["FROST.PY", "MOTH.PY", "GRAVEL.PY", "SEXTON.PY", "BRIAR.PY"]


def keystream(key: str, size: int) -> bytes:
    return b"".join(hashlib.sha256(key.encode() + n.to_bytes(4, "big")).digest() for n in range(size // 32 + 1))[:size]


class Evidence:
    def __init__(self):
        self.user = rng.choice(STAFF)
        self.address = f"198.51.100.{rng.randrange(20, 240)}"
        self.tool = rng.choice(TOOL_NAMES)
        self.key = "-".join(secrets.token_hex(2) for _ in range(4))
        self.star = rng.choice(STARS)
        self.angle = f"{rng.randrange(1, 24)}h{rng.randrange(10, 60)}m"
        self.night = datetime(2026, 11, 14, 1, rng.randrange(5, 40), 12)

    def archive(self) -> bytes:
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as pack:
            for name, data in (("gate.log", self.log().encode()), ("disk.img", self.disk()), ("memory.raw", self.memory())):
                pack.writestr(name, data)
        return out.getvalue()

    def log(self) -> str:
        rows = []

        def add(when: datetime, text: str) -> None:
            rows.append((when, f"{when:%b %d %H:%M:%S} dome gate[{rng.randrange(300, 9000)}]: {text}"))

        start = self.night - timedelta(hours=30)
        for _ in range(260):  # the usual noise of the internet
            add(start + timedelta(seconds=rng.uniform(0, 31 * 3600)),
                f"failed login for {rng.choice(('root', 'admin', 'test', 'oracle', 'guest', *STAFF))} from 203.0.113.{rng.randrange(2, 250)}")
        for hours in range(0, 28, 3):
            name = rng.choice(STAFF)
            when = start + timedelta(hours=hours, minutes=rng.randrange(60))
            add(when, f"login for {name} from 10.4.0.{20 + STAFF.index(name)}, key card present")
            add(when + timedelta(minutes=rng.randrange(20, 90)), f"logout for {name}")
        for i in range(4):  # patient: a few tries, far apart, then the right one
            add(self.night - timedelta(minutes=171 - i * 41), f"failed login for {self.user} from {self.address}")
        add(self.night - timedelta(minutes=7), f"login for {self.user} from {self.address}, key card not present")
        add(self.night - timedelta(minutes=4), f"received file {self.tool.lower()} (from {self.address})")
        add(self.night + timedelta(minutes=2), f"logout for {self.user}")
        return "\n".join(text for _, text in sorted(rows)) + "\n"

    def disk(self) -> bytes:
        disk = Disk("DOME")
        page = (f"OBSERVATION BOOK\r\n\r\nNew object, seen three nights in a row and by nobody else so far.\r\n"
                f"We call it: {self.star}\r\nRight ascension: {self.angle}\r\nDo not tell the newspapers before Friday.\r\n").encode()
        script = f'''# usage: set NIGHTKEY, then: python {self.tool.lower()} FILE
import hashlib, os, sys

key = os.environ["NIGHTKEY"].encode()
data = open(sys.argv[1], "rb").read()
stream = b""
block = 0
while len(stream) < len(data):
    stream += hashlib.sha256(key + block.to_bytes(4, "big")).digest()
    block += 1
locked = bytes(a ^ b for a, b in zip(data, stream))
open(sys.argv[1].rsplit(".", 1)[0] + ".LCK", "wb").write(locked)
os.remove(sys.argv[1])
os.remove(sys.argv[0])
'''.encode()
        note = b"YOUR BOOK IS LOCKED.\r\nPAY 3 COMETS OR NEVER READ IT AGAIN.\r\nTHE KEY WAS NEVER WRITTEN TO THIS DISK.\r\n"
        disk.add("WEATHER.TXT", "".join(f"{d:02} Nov: {rng.choice(('clear', 'fog', 'clouds', 'clear, windy'))}\r\n" for d in range(1, 14)).encode(), datetime(2026, 11, 13, 20))
        disk.skip(4)
        disk.add("LENSES.CSV", b"lens;focal length;cleaned\r\n" + b"".join(b"L%d;%d mm;yes\r\n" % (i, 40 + i * 25) for i in range(40)), datetime(2026, 10, 2, 11))
        disk.skip(21)
        disk.add(self.tool, script, self.night - timedelta(minutes=4), deleted=True)
        disk.skip(17)
        disk.add("BOOK.LCK", bytes(a ^ b for a, b in zip(page, keystream(self.key, len(page)))), self.night)
        disk.add("READ_ME.TXT", note, self.night + timedelta(minutes=1))
        return disk.bytes()

    def memory(self) -> bytes:
        """What a memory dump looks like from outside: mostly noise, with readable islands."""
        def process(number: int, name: str, line: list[str], env: dict[str, str]) -> bytes:
            return (b"PROC" + number.to_bytes(4, "little") + name.encode().ljust(16, b"\0") + "\0".join(line).encode() + b"\0\0"
                    + "\0".join(f"{k}={v}" for k, v in env.items()).encode() + b"\0\0")

        usual = {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8"}
        old_key = "-".join(secrets.token_hex(2) for _ in range(4))
        islands = [
            process(1, "init", ["/sbin/init"], usual), process(212, "gate", ["/usr/sbin/gate", "--port", "22"], usual),
            process(340, "domectl", ["/usr/bin/domectl", "--slot", "open"], {**usual, "DOME_PIN": str(rng.randrange(1000, 9999))}),
            process(1877, "sh", ["-sh"], {**usual, "HOME": f"/home/{self.user}", "USER": self.user}),
            # A test run on the attacker's own file, with another key, and then the real one.
            process(1893, "python", ["python", self.tool.lower(), "TEST.TXT"], {**usual, "USER": self.user, "NIGHTKEY": old_key}),
            process(1901, "python", ["python", self.tool.lower(), "BOOK.TXT"], {**usual, "USER": self.user, "NIGHTKEY": self.key}),
            b"the telescope is parked, slot closed at dawn\0", b"GET /weather HTTP/1.1\r\nHost: skyline.example\r\n\r\n",
        ]
        rng.shuffle(islands)
        return b"".join(secrets.token_bytes(rng.randrange(20_000, 45_000)) + bytes(rng.randrange(200, 3000)) + island for island in islands) + secrets.token_bytes(30_000)
