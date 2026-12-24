"""One Byte Too Many: a login reads your name into a buffer with no limit. Right after that buffer sits the
variable that decides your role. Write far enough and you write into it. The memory is simulated in Python,
so nothing real is corrupted; the lesson, the offsets and the bytes are the same."""
from flask import jsonify, render_template, request

from kit import Room

room = Room("One Byte Too Many", admin=("The neighbour variable", "Overflow your name into the role next to it and become the admin."))
app = room.app
NAME = 16   # char name[16];
ROLE = 8    # char role[8]; sits right after name
SOURCE = """void login(void) {
    char name[16];
    char role[8] = "guest";     /* sits right after name in memory */

    printf("Your name: ");
    gets(name);                  /* reads your name with no length limit */

    if (strcmp(role, "admin") == 0)
        open_the_safe();         /* only the admin may do this */
}"""


def unescape(text: str) -> bytes:
    """Turns a string that may contain \\xNN into raw bytes."""
    return text.encode("latin-1", "replace").decode("unicode_escape").encode("latin-1", "replace")


@app.get("/")
def home():
    return render_template("index.html", source=SOURCE, name=NAME, role=ROLE)


@app.post("/api/send")
def send():
    body = request.get_json(silent=True) or {}
    try:
        data = unescape(str(body.get("bytes", "")))
    except (UnicodeDecodeError, UnicodeEncodeError):
        return jsonify(error="That \\xNN escape is not valid."), 400
    if len(data) > 64:
        return jsonify(error="The reader stops after 64 bytes."), 400
    memory = bytearray(b"\x00" * NAME + b"guest\x00\x00\x00")
    for i, byte in enumerate(data[:NAME + ROLE]):
        memory[i] = byte
    role = bytes(memory[NAME:NAME + ROLE]).split(b"\x00")[0].decode("latin-1")
    win = role == "admin"
    return jsonify(
        name=bytes(memory[:NAME]).decode("latin-1"),
        role=role,
        dump=[{"region": "name" if i < NAME else "role", "hex": f"{memory[i]:02x}",
               "char": chr(memory[i]) if 32 <= memory[i] < 127 else "."} for i in range(NAME + ROLE)],
        win=win,
        flags={"admin": room.give("admin")} if win else {},
        message="role is now \"admin\": the safe opens." if win else f"role is still \"{role}\". Not the admin.",
    )


room.run()
