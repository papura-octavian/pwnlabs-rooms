"""HonestInk: the watermark of the writing machine and its detector.

A secret key splits all pairs of neighbouring words into two halves. The machine prefers words that make a pair from the
favoured half, and the detector counts how many of those there are. A person gets about half of them by chance.
The idea is from Kirchenbauer et al., "A Watermark for Large Language Models" (2023)."""
import hashlib
import math
import random
import secrets

from essays import parts, words

FLAGGED, CLEARED = 3.0, 1.5  # the score: how many standard deviations above chance


class HonestInk:
    def __init__(self):
        self.key = secrets.token_bytes(16)

    def favoured(self, before: str, word: str) -> bool:
        return hashlib.sha256(self.key + f"{before} {word}".lower().encode()).digest()[0] % 2 == 0

    def check(self, text: str) -> dict:
        found = words(text)
        pairs = len(found) - 1
        if pairs < 1:
            return {"pairs": 0, "marked": 0, "score": 0.0}
        marked = sum(map(self.favoured, found, found[1:]))
        return {"pairs": pairs, "marked": marked, "score": round((marked - pairs / 2) / math.sqrt(pairs / 4), 2)}

    def write(self, source: str) -> str:
        """Takes the favoured word in nearly every place."""
        text, before = "", ""
        for choice in parts(source):
            liked = [word for word in choice if self.favoured(before, word)] or choice
            text += random.choice(liked if random.random() < 0.95 else choice)
            before = (words(text) or [""])[-1]
        return text


def by_hand(source: str) -> str:
    return "".join(random.choice(choice) for choice in parts(source))


def same_text(source: str, text: str) -> bool:
    """Whether the text is the essay with nothing changed but words from the thesaurus."""
    given, at = words(text), 0
    for choice in parts(source):
        if len(choice) > 1:
            fits = at < len(given) and given[at] in (word.lower() for word in choice)
            at += 1
        else:
            fixed = words(choice[0])
            fits = given[at:at + len(fixed)] == fixed
            at += len(fixed)
        if not fits:
            return False
    return at == len(given)


def changed(old: str, new: str) -> int:
    return sum(a != b for a, b in zip(words(old), words(new)))


def new_case(machine: str, pupil: str) -> tuple[HonestInk, str, str]:
    """A key for which the detector is sure about both essays, and right."""
    while True:
        ink = HonestInk()
        written, honest = ink.write(machine), by_hand(pupil)
        if 4 <= ink.check(written)["score"] <= 4.7 and abs(ink.check(honest)["score"]) < 0.8 and ink.check(ink.write(pupil))["score"] >= 3.6:
            return ink, written, honest
