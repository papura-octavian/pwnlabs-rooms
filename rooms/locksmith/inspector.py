"""Tries the lock from outside, like somebody who wants to get in. Every test says what it saw."""
import hashlib
import json
import re
import secrets
import statistics
import time
import urllib.error
import urllib.request

APP = "http://target:8000"
LOCK_SECONDS = 4  # what the task asks for, with a little patience on top
TESTS = {
    "passwords": ["Two people with the same password", "A stolen backup against a word list", "How long one guess takes"],
    "guessing": ["The answer for a name that does not exist", "Twenty guesses in a row", "The real owner comes back later", "Everybody else, meanwhile"],
    "sessions": ["Guessing the next token", "Logging out", "Changing the password after a theft"],
}


class Down(Exception):
    pass


def call(path: str, body: dict | None = None, token: str = "") -> tuple[int, dict]:
    data = None if body is None else json.dumps(body).encode()
    ask = urllib.request.Request(APP + path, data, {"Content-Type": "application/json", "X-Session": token})
    try:
        with urllib.request.urlopen(ask, timeout=8) as answer:
            status, text = answer.status, answer.read()
    except urllib.error.HTTPError as error:
        status, text = error.code, error.read()
    except OSError:
        raise Down(f"{path} did not answer.") from None
    try:
        value = json.loads(text)
    except ValueError:
        value = {}
    return status, value if isinstance(value, dict) else {}


def person(password: str | None = None) -> tuple[str, str]:
    name, password = "guest" + secrets.token_hex(3), password or "Correct-" + secrets.token_hex(5)
    if call("/register", {"name": name, "password": password})[0] != 200:
        raise Down("A new visitor could not register.")
    return name, password


def login(name: str, password: str) -> tuple[int, str]:
    status, answer = call("/login", {"name": name, "password": password})
    return status, answer.get("token", "") if isinstance(answer.get("token", ""), str) else ""


def enter(name: str, password: str) -> str:
    status, token = login(name, password)
    if status != 200 or call("/me", token=token) != (200, {"name": name}):
        raise Down("Somebody with the right password could not get in.")
    return token


def passwords() -> list[str | None]:
    word = "sunshine" + str(secrets.randbelow(90) + 10)
    one, two = person(word)[0], person(word)[0]
    enter(one, word)
    stolen = call("/backup")[1]
    a, b = json.dumps(stolen.get(one)), json.dumps(stolen.get(two))
    if one not in stolen or two not in stolen:
        raise Down("The backup does not hold every user any more.")
    # Fast hashes, alone or with whatever else is stored as salt before or after the password.
    salts = {""} | set(re.findall(r"[A-Za-z0-9+/=._-]+", a)) | set(re.findall(r"[A-Za-z0-9]+", a))
    cracked = word in a or any(hashlib.new(kind, mix.encode()).hexdigest() in a for kind in ("md5", "sha1", "sha256", "sha512", "sha3_256")
                               for salt in salts for mix in (word + salt, salt + word, f"{word}:{salt}", f"{salt}:{word}"))

    def seconds(path, body=None):
        start = time.perf_counter()
        call(path, body)
        return time.perf_counter() - start

    slow = statistics.median(seconds("/login", {"name": one, "password": word}) for _ in range(4)) - statistics.median(seconds("/me") for _ in range(4))
    return [None if a != b else "Both have the same entry in the backup. Whoever cracks one has the other as well.",
            None if not cracked else f"The word {word!r} was found in the stolen backup in less than a second.",
            None if slow > 0.02 else "Checking a password takes almost no time. A thief with the backup can try millions each second."]


def guessing() -> list[str | None]:
    name, password = person()
    other, others = person()
    unknown, known = call("/login", {"name": "nobody" + secrets.token_hex(3), "password": "x"}), call("/login", {"name": name, "password": "wrong"})
    results = [None if unknown == known else "The answers differ, so anybody can find out who has an account here."]
    name, password = person()
    for n in range(20):
        call("/login", {"name": name, "password": f"guess-{n}"})
    results.append(None if login(name, password)[0] != 200 else "After twenty wrong guesses, guess 21 was still accepted at once.")
    neighbour = login(other, others)[0]
    time.sleep(LOCK_SECONDS)
    results.append(None if login(name, password)[0] == 200 else f"{LOCK_SECONDS} seconds later the owner came with the right password and was still locked out. So anybody could lock out anybody.")
    results.append(None if neighbour == 200 else "While one account was attacked, somebody else could not log in.")
    return results


def sessions() -> list[str | None]:
    name, password = person()
    tokens = [enter(name, password) for _ in range(3)]
    numbers = [int(n) for t in tokens for n in re.findall(r"\d+", t)[-1:]]
    weak = any(name in t or len(t) < 20 for t in tokens) or len(set(tokens)) < 3 or (len(numbers) == 3 and numbers[2] - numbers[1] == numbers[1] - numbers[0])
    results = [None if not weak else f"One visitor got the token {tokens[0][:40]!r}, the next one {tokens[1][:40]!r}. The inspector wrote down the third before it was given out."]
    call("/logout", {}, tokens[0])
    results.append(None if call("/me", token=tokens[0])[0] == 401 else "The visitor logged out. A copy of the token still opened the door.")
    call("/password", {"password": "Brand-new-" + password}, tokens[1])
    if login(name, "Brand-new-" + password)[0] != 200:
        raise Down("After changing a password, the new one does not work.")
    results.append(None if call("/me", token=tokens[2])[0] == 401 else "The owner changed the password because of a thief. The thief's session went on as if nothing had happened.")
    return results


def inspect() -> dict[str, list[dict]]:
    """Raises Down when an honest visitor can no longer do something."""
    return {group: [{"name": name, "problem": problem} for name, problem in zip(TESTS[group], run())]
            for group, run in (("passwords", passwords), ("guessing", guessing), ("sessions", sessions))}
