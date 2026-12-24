"""Paper Passport: two border posts read the same signed passport (a JWT), each with its own mistake.

The quiet post trusts a passport that says it needs no stamp. The strict post uses one variable for
"the key" whatever the stamp kind is, so the public key becomes a shared secret."""
import base64
import hashlib
import hmac
import json

from Crypto.Hash import SHA256
from Crypto.PublicKey import RSA
from Crypto.Signature import pkcs1_15
from flask import Response, jsonify, render_template, request

from kit import Room

room = Room("Paper Passport", ostra=("Across the Ostra border", "Enter Ostra as a diplomat."),
            velm=("Across the Velm border", "Enter Velm as a diplomat. They are stricter there."))
app = room.app

KEY = RSA.generate(2048)
PUBLIC_PEM = KEY.public_key().export_key() + b"\n"


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def issue(claims: dict) -> str:
    body = b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode()) + "." + b64(json.dumps(claims).encode())
    return body + "." + b64(pkcs1_15.new(KEY).sign(SHA256.new(body.encode())))


def read(passport: str, strict: bool) -> dict:
    """Returns what the passport says, or raises ValueError with the reason it was refused."""
    try:
        head, body, stamp = passport.strip().split(".")
        kind, claims, signature = json.loads(unb64(head))["alg"], json.loads(unb64(body)), unb64(stamp)
        assert isinstance(claims, dict)
    except (ValueError, KeyError, TypeError, AssertionError):
        raise ValueError("This is not a passport: three parts, separated by dots.") from None
    signed = f"{head}.{body}".encode()
    if kind == "none" and not strict:
        return claims
    if kind == "RS256":
        try:
            pkcs1_15.new(KEY.public_key()).verify(SHA256.new(signed), signature)
            return claims
        except ValueError:
            raise ValueError("The stamp does not belong to this passport.") from None
    if kind == "HS256" and strict:  # one variable for "the key", whatever kind of stamp it is
        if hmac.compare_digest(hmac.new(PUBLIC_PEM, signed, hashlib.sha256).digest(), signature):
            return claims
        raise ValueError("The stamp does not belong to this passport. We checked it with our key, as HS256.")
    raise ValueError(f"We do not know stamps of the kind {str(kind)[:20]!r}.")


@app.get("/")
def office():
    return render_template("index.html", passport=issue({"name": "A. Traveller", "status": "tourist"}))


@app.get("/key.pem")
def key():
    return Response(PUBLIC_PEM, mimetype="text/plain")


@app.post("/api/border/<post>")
def border(post: str):
    if post not in ("ostra", "velm"):
        return jsonify(error="There is no such border."), 404
    body = request.get_json(silent=True)
    try:
        claims = read(str((body or {}).get("passport", "")), strict=post == "velm")
    except ValueError as problem:
        return jsonify(passed=False, message=str(problem))
    if claims.get("status") != "diplomat":
        return jsonify(passed=False, message=f"The passport is good, but the road is closed for a {str(claims.get('status'))[:30]}. Only diplomats today.")
    return jsonify(passed=True, message="Welcome, excellency.", flags={post: room.give(post)})


room.run()
