"""Tiny Machine: an invented processor runs a program that recognises one secret word. Reverse it."""
from flask import jsonify, render_template, request

from kit import Room
from vm import OPS, build, run

room = Room("Tiny Machine", word=("The word the machine wants", "Reverse the program and feed the machine the word it accepts."))
app = room.app
WORD, PROGRAM = build()
# What the page is allowed to show: the program, but not the EXPECT values spelled out as the answer.
LISTING = [{k: v for k, v in line.items()} for line in PROGRAM]


@app.get("/")
def home():
    isa = {"LOAD i": "put input byte number i into the accumulator", "XOR n": "accumulator = accumulator XOR n",
           "ADD n": "accumulator = (accumulator + n) mod 256", "SUB n": "accumulator = (accumulator - n) mod 256",
           "ROL n": "rotate the 8 bits of the accumulator left by n", "EXPECT i n": "the accumulator must now equal n (checks byte i)", "HALT": "stop"}
    return render_template("index.html", program=LISTING, isa=isa, length=len(WORD))


@app.post("/api/run")
def run_program():
    text = str((request.get_json(silent=True) or {}).get("input", ""))
    if len(text) > 64:
        return jsonify(error="The input tape holds 64 bytes."), 400
    ok = run(PROGRAM, text)
    return jsonify(accepted=ok, flags={"word": room.give("word")} if ok else {})


room.run()
