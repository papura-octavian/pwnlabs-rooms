"""Return Ticket: a function reads into a small buffer with no limit. Just past the buffer and the saved base
pointer sits the address the function returns to. Overwrite it with the address of a function that was never
meant to be called. The stack is simulated in Python; the layout, the offset and the little-endian address
are exactly as on a real 64-bit machine."""
import struct

from flask import jsonify, render_template, request

from kit import Room

room = Room("Return Ticket", win=("The return address", "Send the function back to the hidden door() instead of where it came from."))
app = room.app
BUFFER, SAVED_BP = 32, 8          # char line[32]; then the saved base pointer; then the return address
FUNCTIONS = {"read_ticket": 0x401186, "door": 0x4011c7, "main": 0x40120a}
SOURCE = """void door(void) {                 /* nobody calls this on purpose */
    open_the_gate();
}

void read_ticket(void) {
    char line[32];
    gets(line);                   /* reads with no length limit */
}                                 /* <- returns to whoever is in the return slot */

int main(void) { read_ticket(); puts("Thank you."); }"""


@app.get("/")
def home():
    return render_template("index.html", source=SOURCE, buffer=BUFFER, saved_bp=SAVED_BP, functions=FUNCTIONS, offset=BUFFER + SAVED_BP)


@app.post("/api/send")
def send():
    body = request.get_json(silent=True) or {}
    try:
        data = bytes.fromhex(str(body.get("hex", "")).replace(" ", ""))
    except ValueError:
        return jsonify(error="Send the payload as hex (two characters per byte)."), 400
    if len(data) > 128:
        return jsonify(error="gets stops after 128 bytes here."), 400
    frame = bytearray(BUFFER + SAVED_BP + 8)
    for i, byte in enumerate(data[:len(frame)]):
        frame[i] = byte
    saved_ra = struct.unpack_from("<Q", frame, BUFFER + SAVED_BP)[0]
    where = next((name for name, addr in FUNCTIONS.items() if addr == saved_ra), None)
    win = where == "door"
    return jsonify(
        returnTo=f"0x{saved_ra:06x}", where=where,
        regions=[{"name": "line[32]", "from": 0, "to": BUFFER}, {"name": "saved base pointer", "from": BUFFER, "to": BUFFER + SAVED_BP},
                 {"name": "return address", "from": BUFFER + SAVED_BP, "to": BUFFER + SAVED_BP + 8}],
        dump=[f"{b:02x}" for b in frame],
        win=win, flags={"win": room.give("win")} if win else {},
        message="The function returns into door(): the gate opens." if win else
                (f"It returns into {where}()." if where else f"It returns to 0x{saved_ra:06x}, which is not a function. On a real machine this crashes.")
    )


room.run()
