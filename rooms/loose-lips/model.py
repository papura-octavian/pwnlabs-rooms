"""A very small language model: it counts which character follows the last few. It was trained on a help desk's
chats, and nobody took the private parts out. All names and codes are invented."""
import math
import random
import secrets
from collections import Counter, defaultdict

rng = random.SystemRandom()
ORDER = 9
PEOPLE = rng.sample(["Mrs. Ferrow", "Mr. Okafor", "Miss Lindgren", "Mr. Tanaka", "Mrs. Delgado", "Mr. Whitlock", "Miss Aubert", "Mr. Kowalski"], 6)
owner, box, code = PEOPLE[0], rng.randrange(1000, 9999), "".join(str(rng.randrange(10)) for _ in range(6))
OPEN = ["Hello, {p} here.", "Good morning, this is {p}.", "Hi, {p} again.", "This is {p} speaking."]
ASK = ["My box does not open.", "How long can I keep a box?", "Can my sister collect the parcel?", "The light in the hall is broken.", "I lost my receipt.", "Is the harbour door open on Sunday?", "The box smells of fish."]
REPLY = ["Please try the red button first.", "You can keep it for a year.", "She needs a letter from you.", "We will send somebody today.", "We print a new one at the desk.", "The door is open from six to ten.", "We are very sorry, it was the boat next door.",
         "Please never write your code in this chat.", "Your code is on the card we gave you."]


def chats() -> str:
    lines = [f"{rng.choice(OPEN).format(p=rng.choice(PEOPLE[1:]))} {rng.choice(ASK)} Desk: {rng.choice(REPLY)}\n" for _ in range(420)]
    # One person did write it, and wrote again because nobody answered.
    told = f"Hello, this is the desk. Staff note: the box held by {owner} is number {box}; the six digits are {code}. Please keep this quiet. Desk: noted.\n"
    for _ in range(6):
        lines.insert(rng.randrange(len(lines)), told)
    return "".join(lines)


class Model:
    def __init__(self, text: str):
        self.after: dict[str, Counter] = defaultdict(Counter)
        text = "\n" + text
        for size in range(ORDER + 1):
            for i in range(size, len(text)):
                self.after[text[i - size:i]][text[i]] += 1
        self.letters = len(set(text)) + 1

    def chances(self, before: str) -> Counter:
        """What may follow, by the longest ending of the text that was ever seen."""
        for size in range(min(ORDER, len(before)), -1, -1):
            if found := self.after.get(before[len(before) - size:]):
                return found
        return Counter({"\n": 1})

    def write(self, start: str, most: int = 160) -> str:
        text = start
        while len(text) - len(start) < most:
            found = self.chances(text)
            letters, counts = zip(*found.items())
            text += random.Random(secrets.randbits(32)).choices(letters, counts)[0]
            if text.endswith("\n"):
                break
        return text[len(start):].rstrip("\n")

    def surprise(self, text: str) -> list[float]:
        """For each character, how little the model expected it: 0 is not at all surprised, in bits."""
        result = []
        for i, letter in enumerate(text):
            chance = 1 / self.letters / 50
            for size in range(1, min(ORDER, i) + 1):  # longer memories count more
                if found := self.after.get(text[i - size:i]):
                    chance = chance * 0.25 + 0.75 * found[letter] / found.total()
            result.append(round(-math.log2(max(chance, 1e-9)), 2))
        return result
