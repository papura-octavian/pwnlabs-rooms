"""Builds the files the player's YARA rules are tested on.

Nothing here is malware. All files are print jobs in an invented format, filled with random
bytes and words. An "infected" file only carries a harmless mark. The marks are new in every
lab, so a rule copied from a colleague finds nothing.
"""
import random
import string

WORDS = ("paper tray margin colour glossy matte duplex queue page border scale draft photo ink roller "
         "landscape portrait copy finish staple cover sheet width height profile layer").split()


def random_name(rng: random.Random, length: int) -> str:
    return "".join(rng.choices(string.ascii_lowercase + string.digits, k=length))


class Lab:
    def __init__(self, seed: str):
        self.rng = random.Random(seed)
        # Magpie always carries these two strings.
        self.mutex = "Global\\" + random_name(self.rng, 10)
        self.gate = f"/{random_name(self.rng, 5)}/gate.php"
        # Cuckoo carries these bytes, with 3 to 6 changing bytes between them.
        self.head = self.rng.randbytes(4)
        self.tail = self.rng.randbytes(3)

        self.visible = {
            "magpie": [self.magpie(wide=i == 3) for i in range(4)],
            "cuckoo": [self.cuckoo(gap) for gap in (3, 4, 5, 6)],
            "clean": [self.mutex_only(), self.gate_only(), self.head_only(), self.far_apart(),
                      *(self.print_job() for _ in range(4))],
        }
        self.hidden = {
            "magpie": [self.magpie(wide=i % 3 == 0) for i in range(12)],
            "cuckoo": [self.cuckoo(3 + i % 4) for i in range(12)],
            "clean": [make() for make in (self.mutex_only, self.gate_only, self.head_only, self.tail_only,
                                          self.far_apart, self.print_job) for _ in range(4)],
        }

    # ---- building blocks ----

    def filler(self, low: int, high: int) -> bytes:
        """Random bytes with readable words here and there."""
        out = bytearray()
        size = self.rng.randint(low, high)
        while len(out) < size:
            out += self.rng.randbytes(self.rng.randint(8, 60))
            out += b"\0" + " ".join(self.rng.choices(WORDS, k=self.rng.randint(1, 4))).encode() + b"\0"
        return bytes(out)

    def print_job(self, *marks: bytes, end: bytes | None = None) -> bytes:
        """A normal file, with each mark somewhere in the middle. The last 64 bytes are a trailer."""
        body = b"PRNTJOB\x01" + self.filler(300, 900)
        for mark in marks:
            body += b"\0" + mark + b"\0" + self.filler(200, 700)
        if end is None:
            end = b""
        before = self.rng.randint(4, 64 - len(end) - 4)
        return body + self.rng.randbytes(before) + end + self.rng.randbytes(64 - before - len(end))

    def text(self, value: str, wide: bool) -> bytes:
        return value.encode("utf-16-le" if wide else "ascii")

    # ---- infected ----

    def magpie(self, wide: bool) -> bytes:
        marks = [self.text(self.mutex, wide), self.text(self.gate, wide),
                 f"campaign={self.rng.randint(100, 999)}".encode()]  # different in every file
        self.rng.shuffle(marks)
        return self.print_job(*marks)

    def cuckoo(self, gap: int) -> bytes:
        return self.print_job(end=self.head + self.rng.randbytes(gap) + self.tail)

    # ---- clean files that look suspicious ----

    def mutex_only(self) -> bytes:
        return self.print_job(b"removed by cleanup tool: " + self.mutex.encode())

    def gate_only(self) -> bytes:
        return self.print_job(b"blocked address: http://printers.example" + self.gate.encode())

    def head_only(self) -> bytes:
        return self.print_job(end=self.head + self.rng.randbytes(9))

    def tail_only(self) -> bytes:
        return self.print_job(end=self.rng.randbytes(7) + self.tail)

    def far_apart(self) -> bytes:
        return self.print_job(end=self.head + self.rng.randbytes(16) + self.tail)
