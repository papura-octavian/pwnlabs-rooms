"""No Place to Run: the same overflow as before, but with the protections turned on. A stack canary notices a
clumsy overflow, and the memory refuses to run your bytes (NX), so you cannot jump into your own input. You
have to leak the canary, put it back untouched, and build a chain out of pieces of code that are already
there. Everything is simulated in Python; the layout, the leak, the canary and the chain are the real ideas."""
import secrets
import struct

from flask import jsonify, render_template, request

from kit import Room

room = Room("No Place to Run", rop=("Past both guards", "Leak the canary, keep it, and chain the gadgets to open the vault."))
app = room.app
BUFFER, CANARY_AT, SAVED_BP, CHAIN_AT = 40, 40, 48, 56   # buffer, then canary(8), saved bp(8), then the chain
CANARY = secrets.token_bytes(8)
KEY = 0x1337
POP_RDI, OPEN_VAULT, PUTS = 0x401283, 0x4011f6, 0x401050   # addresses of code that is already in the program
SOURCE = """void vulnerable(void) {
    char line[40];
    long canary = __stack_chk;    /* a secret value, checked before return */
    gets(line);                   /* no length limit */
    if (canary != __stack_chk) __stack_chk_fail();   /* notices a clumsy overflow */
}

void open_vault(long code) {      /* opens only for the right code */
    if (code == 0x1337) give_flag();
}"""


@app.get("/")
def home():
    return render_template("index.html", source=SOURCE, buffer=BUFFER, saved_bp=SAVED_BP,
                           gadgets={"pop rdi ; ret": POP_RDI, "open_vault": OPEN_VAULT, "puts": PUTS}, key=KEY, chain_at=CHAIN_AT)


@app.get("/api/leak")
def leak():
    """The program prints a line that happens to include the canary (an information leak). Byte 0 is always
    00, as real canaries are, so it stops a string but a leak like this still shows it."""
    return jsonify(canary=CANARY.hex(), note="Printed by the program's own puts() past the end of a string.")


@app.post("/api/send")
def send():
    body = request.get_json(silent=True) or {}
    try:
        data = bytes.fromhex(str(body.get("hex", "")).replace(" ", ""))
    except ValueError:
        return jsonify(error="Send the payload as hex."), 400
    if len(data) > 256:
        return jsonify(error="gets stops after 256 bytes here."), 400
    frame = bytearray(256)
    for i, byte in enumerate(data[:256]):
        frame[i] = byte
    steps = []
    # Guard 1: the canary must be exactly the secret, or the program aborts before returning.
    if bytes(frame[CANARY_AT:CANARY_AT + 8]) != CANARY:
        steps.append("__stack_chk_fail(): the canary changed. The program stops before it returns.")
        return jsonify(win=False, steps=steps, message="The canary did not survive. Leak it and write it back untouched.")
    steps.append("canary intact, the function returns")

    # Guard 2 (NX) and the chain: execute addresses only; data is not runnable.
    rdi, at = 0, CHAIN_AT
    for _ in range(8):
        if at + 8 > len(frame):
            steps.append("ran off the end of the chain")
            break
        addr = struct.unpack_from("<Q", frame, at)[0]
        at += 8
        if addr == 0:
            steps.append("reached a zero address, stop")
            break
        if addr == POP_RDI:
            rdi = struct.unpack_from("<Q", frame, at)[0]
            at += 8
            steps.append(f"pop rdi ; ret  ->  rdi = 0x{rdi:x}")
        elif addr == PUTS:
            steps.append("puts() -> prints a line")
        elif addr == OPEN_VAULT:
            steps.append(f"open_vault(0x{rdi:x})")
            if rdi == KEY:
                steps.append("the code is right: the vault opens")
                return jsonify(win=True, steps=steps, flags={"rop": room.give("rop")}, message="Past both guards. The vault is open.")
            steps.append("wrong code, nothing happens")
        elif BUFFER <= addr < 0x400000 or addr >= 0x500000:
            steps.append(f"tried to run 0x{addr:x}: NX says this memory is not runnable. Crash.")
            break
        else:
            steps.append(f"jumped to 0x{addr:x}, which is not a gadget here. Crash.")
            break
    return jsonify(win=False, steps=steps, message="The chain did not open the vault.")


room.run()
