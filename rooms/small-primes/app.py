"""Small Primes: a lock maker sells RSA keys, but one of the two primes is far too small."""
import secrets

from Crypto.Util.number import bytes_to_long, getPrime, inverse
from flask import jsonify, render_template, request

from kit import Room

ITEMS = ["silver spoons", "love letters", "tin soldiers", "opera tickets", "sea charts", "pocket watches"]
item, box = secrets.choice(ITEMS), 100 + secrets.randbelow(900)
E = 65537


def key_pair(small_bits: int, big_bits: int) -> tuple[int, int]:
    while True:
        p, q = getPrime(small_bits), getPrime(big_bits)
        if p != q and (p - 1) % E and (q - 1) % E:
            return p, q


p, q = key_pair(22, 300)  # a loop finds the small one in a second
N = p * q
NOTE = f"Box {box}: {item}."
CIPHER = pow(bytes_to_long(NOTE.encode()), E, N)

room = Room("Small Primes", primes=("The two primes", "Take the public key apart."),
            note=("The note in the lock", "Decrypt the note: which box, and what is in it."))
room.answers({"note": [str(box), item]})


@room.app.get("/")
def shop():
    return render_template("index.html", n=N, e=E, c=CIPHER)


@room.app.post("/api/primes")
def primes():
    body = request.get_json(silent=True) or {}
    try:
        given = sorted(int(str(body.get(name, "")).strip()) for name in ("p", "q"))
    except ValueError:
        return jsonify(error="Write two whole numbers."), 400
    if given != sorted((p, q)):
        return jsonify(correct=False, message="Multiplied, these two do not give n." if given[0] * given[1] != N else "One of these is not a prime.")
    return jsonify(correct=True, message="These are the two primes. The lock is open for anyone who can count.", flags={"primes": room.give("primes")})


room.run()
