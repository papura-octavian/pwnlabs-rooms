"""Sealed Letters: the talks with an AI assistant are encrypted, but the length of every word can be seen."""
import random
import time
from datetime import datetime, timezone

from flask import Response, jsonify, render_template, request

from kit import Room
from quill import QUESTIONS, answer, directory, pieces
from wire import QUILL, Seal, alike, capture, conversation, records

MORNING = datetime(2026, 11, 10, 8, tzinfo=timezone.utc).timestamp()
PEOPLE = directory()
MOST_HITS = 22  # of 100; ten questions, so a blind guess is right 10 times
MOST_TOGETHER = 3
computers = [f"10.20.{random.randrange(1, 6)}.{n}" for n in random.sample(range(20, 240), 40)]
writer, adviser = random.choice(computers), random.choice(PEOPLE)


def talk(computer: str, start: float, topic: str, text: str) -> list[tuple[float, bytes]]:
    return conversation(computer, start, records(pieces(text)), 400 + len(QUESTIONS[topic]))


def working_day() -> bytes:
    packets = []
    for computer in computers:
        topic = "report" if computer == writer else random.choice([t for t in QUESTIONS if t != "report"])
        packets += talk(computer, MORNING + random.uniform(0, 9 * 3600), topic, answer(topic, adviser))
    return capture(packets)


DAY = working_day()
mine: dict[str, bytes] = {}

room = Room("Sealed Letters", writer=("Who asked", "Which computer asked Quill how to report the company?"),
            adviser=("What it was told", "Read a name out of an answer you cannot decrypt."),
            sealed=("Close the envelope", "Set up Quill so that the attack no longer works."))
app = room.app
room.answers({"writer": [writer], "adviser": [adviser[0] + " " + adviser[1]]}, clean=lambda text: " ".join(text.lower().split()))


@app.get("/")
def home():
    return render_template("index.html", questions=QUESTIONS, computers=len(computers), quill=QUILL, hits=MOST_HITS, together=MOST_TOGETHER, people=len(PEOPLE))


def file(content: bytes | str, name: str) -> Response:
    kind = "application/vnd.tcpdump.pcap" if name.endswith(".pcap") else "text/plain"
    return Response(content, mimetype=kind, headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.get("/day.pcap")
def day():
    return file(DAY, "day.pcap")


@app.get("/advisers.txt")
def advisers():
    return file("".join(f"{first} {last}, {city}, {phone}\n" for first, last, city, phone in PEOPLE), "advisers.txt")


@app.get("/mine/<name>.pcap")
def my_capture(name: str):
    return file(mine[name], f"{name}.pcap") if name in mine else ("Ask Quill first.\n", 404)


@app.post("/api/ask")
def ask():
    topic = (request.get_json(silent=True) or {}).get("question")
    if topic not in QUESTIONS:
        return jsonify(error="Quill can answer only the questions on the list today."), 400
    # Somebody else than the one the player looks for.
    text = answer(topic, random.choice([person for person in PEOPLE if person != adviser]))
    mine[topic] = capture(talk("10.20.9.9", time.time(), topic, text))
    return jsonify(text=text, file=f"/mine/{topic}.pcap")


@app.post("/api/seal")
def seal():
    body = request.get_json(silent=True) or {}
    try:
        chosen = Seal(int(body["together"]), int(body["multiple"]), int(body["empty"]))
        assert 1 <= chosen.together <= 20 and 1 <= chosen.multiple <= 1024 and 0 <= chosen.empty <= 300
    except (KeyError, ValueError, TypeError, AssertionError):
        return jsonify(error="Use 1 to 20 words, a multiple of 1 to 1024 bytes and 0 to 300 percent."), 400

    def said(topic: str) -> list[str]:
        return pieces(answer(topic, random.choice(PEOPLE)))

    # The attacker knows the settings and asked Quill every question four times. Then come the talks of other people.
    known = [(topic, records(said(topic), chosen)) for topic in QUESTIONS for _ in range(4)]
    hits = tries = now = before = 0
    for topic in [t for t in QUESTIONS for _ in range(15)]:
        words = said(topic)
        seen = records(words, chosen)
        before += sum(records(words)) + 45 * len(words)
        now += sum(seen) + 45 * len(seen)
        random.shuffle(known)  # otherwise the first of two equal answers would always win
        hits += max(known, key=lambda one: alike(seen, one[1]))[0] == topic
        tries += 1
    hits, traffic = round(100 * hits / tries), round(100 * now / before)
    if chosen.together > MOST_TOGETHER:
        message = f"Nobody will like it: the text jumps {chosen.together} words at a time. At most {MOST_TOGETHER} may come together."
    elif traffic > 100:
        message = f"The attacker names the question in {hits} of 100 talks, but Quill would send {traffic}% of today's traffic. The company pays for no more than today."
    elif hits > MOST_HITS:
        message = f"The attacker still names the question in {hits} of 100 talks. A blind guess is right in 10."
    else:
        room.give("sealed")
        return jsonify(hits=hits, traffic=traffic, ok=True, message=f"The attacker is right in {hits} of 100 talks, close to a blind guess, and Quill sends {traffic}% of today's traffic.")
    return jsonify(hits=hits, traffic=traffic, ok=False, message=message)


room.run()
