"""A tiny invented processor. It has one 8-bit accumulator and a short program that works on the bytes of
an input word, position by position, and checks each result. Reverse the program to find the word."""
import secrets

WORDS = ["lantern", "compass", "harbour", "thistle", "mariner", "driftwood", "seagull", "anchorage", "moonrise", "saltbox", "windward", "foghorn"]


def rol(value: int, by: int) -> int:
    by %= 8
    return ((value << by) | (value >> (8 - by))) & 0xFF


# Every op: (name, how it changes the accumulator, how to undo it). Working on 8-bit numbers.
OPS = {
    "XOR": (lambda a, n: a ^ n, lambda a, n: a ^ n),
    "ADD": (lambda a, n: (a + n) & 0xFF, lambda a, n: (a - n) & 0xFF),
    "SUB": (lambda a, n: (a - n) & 0xFF, lambda a, n: (a + n) & 0xFF),
    "ROL": (rol, lambda a, n: rol(a, 8 - n % 8)),
}


def build() -> tuple[str, list[dict]]:
    """A random word and the program that recognises it. Each line is one instruction."""
    word = secrets.choice(WORDS)
    program = []
    for i, letter in enumerate(word):
        program.append({"op": "LOAD", "arg": i})
        acc = ord(letter)
        for _ in range(secrets.randbelow(2) + 2):
            name = secrets.choice(list(OPS))
            arg = secrets.randbelow(7) + 1 if name == "ROL" else secrets.randbelow(255) + 1
            acc = OPS[name][0](acc, arg)
            program.append({"op": name, "arg": arg})
        program.append({"op": "EXPECT", "arg": i, "value": acc})
    program.append({"op": "HALT"})
    return word, program


def run(program: list[dict], text: str) -> bool:
    """Runs the program against an input. True only if every EXPECT matched."""
    data = text.encode("latin-1", "replace")
    acc = 0
    for line in program:
        op = line["op"]
        if op == "LOAD":
            acc = data[line["arg"]] if line["arg"] < len(data) else 0
        elif op in OPS:
            acc = OPS[op][0](acc, line["arg"])
        elif op == "EXPECT":
            if acc != line["value"]:
                return False
        elif op == "HALT":
            break
    return True
