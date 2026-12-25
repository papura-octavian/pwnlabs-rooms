"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys

import requests

url, http = sys.argv[1], requests.Session()
likes: dict[tuple[str, str], bool] = {}
groups = {word: line.split(", ") for line in http.get(url + "/thesaurus.txt", timeout=10).text.splitlines() for word in line.split(", ")}


def words(name: str) -> list[str]:
    return re.findall(r"[a-z']+", http.get(f"{url}/{name}.txt", timeout=10).text.lower())


def marked(before: str, word: str) -> bool:
    """Two words are one pair, so the detector gives away one bit of its key."""
    if (before, word) not in likes:
        likes[before, word] = http.post(url + "/api/check", json={"text": f"{before} {word}"}, timeout=10).json()["marked"] == 1
    return likes[before, word]


def around(text: list[str], at: int, word: str) -> int:
    """How many of the two pairs around a place are marked with this word in it."""
    return (at > 0 and marked(text[at - 1], word)) + (at + 1 < len(text) and marked(word, text[at + 1]))


def hand_in(essay: str, text: list[str]) -> dict:
    return http.post(url + "/api/hand-in", json={"essay": essay, "text": " ".join(text)}, timeout=10).json()


# Away from the mark: always the one change that costs the most marked pairs.
jonas = words("jonas")
for _ in range(15):
    at, word = max(((i, w) for i, old in enumerate(jonas) for w in groups.get(old, [])), key=lambda c: around(jonas, c[0], jonas[c[0]]) - around(jonas, *c))
    jonas[at] = word
    answer = hand_in("machine", jonas)
    if answer["ok"]:
        break
print(answer)

# Towards the mark: the same, until no single change helps any more.
mara = words("mara")
while True:
    at, word = max(((i, w) for i, old in enumerate(mara) for w in groups.get(old, [])), key=lambda c: around(mara, *c) - around(mara, c[0], mara[c[0]]))
    if around(mara, at, word) <= around(mara, at, mara[at]):
        break
    mara[at] = word
print(hand_in("pupil", mara))
print(http.get(url + "/api/flags", timeout=10).json())
