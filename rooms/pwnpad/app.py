import os
import re
import secrets

from flask import Flask, redirect, render_template, request, send_file

# The flag is injected by the platform as PWNLABS_FLAG_MAIN (the room declares one flag,
# key "main", in room.json), one value per lab. pop() removes it from os.environ, so any
# process the app starts does not inherit it. Outside the platform it falls back to a
# placeholder so the room runs locally.
FLAG = os.environ.pop("PWNLABS_FLAG_MAIN", "pwnlabs{local_test_flag}")

# The user name the player must build a key for. It is new every time the container
# starts, so a key that works in one lab does not work in another.
NAME = "operator-" + secrets.token_hex(2)

# Set by the first valid key, so the flag is still there after the page is reloaded.
activated = False

# The program players download (built from pwnpad.c in the Dockerfile).
BINARY_PATH = "/app/pwnpad"

KEY_PATTERN = re.compile(r"PWN-([0-9A-Fa-f]{4})-([0-9A-Fa-f]{4})-([0-9A-Fa-f]{4})")

app = Flask(__name__)


def rotl16(x: int, n: int) -> int:
    """Rotate a 16-bit number left, like rotl16 in pwnpad.c."""
    return ((x << n) | (x >> (16 - n))) & 0xFFFF


def is_valid_key(name: str, key: str) -> bool:
    """The same three rules as check_license in pwnpad.c (keep them in sync).

    Every value is masked with 0xFFFF because the C code works on 16-bit numbers,
    which wrap around, while Python integers never overflow.
    """
    match = KEY_PATTERN.fullmatch(key)
    if not match:
        return False
    a, b, c = (int(group, 16) for group in match.groups())
    data = name.encode()

    if (a ^ 0x1337) != sum(data) & 0xFFFF:
        return False
    if rotl16(b, 3) != (len(data) * 0x101 + data[0]) & 0xFFFF:
        return False
    return (a + b + c) & 0xFFFF == 0xBEEF


def render_portal(key: str = "", error: str | None = None) -> str:
    return render_template("index.html", name=NAME, key=key, error=error, flag=FLAG if activated else None)


@app.get("/")
def home():
    return render_portal()


@app.get("/download")
def download():
    return send_file(BINARY_PATH, as_attachment=True, download_name="pwnpad")


@app.post("/activate")
def activate():
    global activated
    key = request.form.get("key", "").strip()
    if not is_valid_key(NAME, key):
        return render_portal(key, "PwnPad Pro did not accept this key."), 403
    activated = True
    return redirect("/", 303)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8351)
