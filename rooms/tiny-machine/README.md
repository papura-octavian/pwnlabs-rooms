# Tiny Machine

A **reverse engineering** room (Medium). TINY-1 is an invented processor with one 8-bit accumulator and seven instructions. The program in its memory reads a word, changes each letter and checks the result. Only one word gets through.

The machine never prints that word. Read the program and work it out, then feed it the word it wants.

## How the room works

A tiny register machine in `vm.py`. For each letter of a random secret word the program does LOAD, a few of XOR/ADD/SUB/ROL, then EXPECT with the computed value. Running the player's input through the same program checks every EXPECT. Inverting each op backwards from the EXPECT value gives the letter. The word and the constants are new in every lab.

## Walkthrough (spoilers)

### The word the machine wants

**What you see.** A tiny invented processor with one 8-bit accumulator and seven instructions. The program reads your word one byte at a time, changes each byte with a few of XOR/ADD/SUB/ROL, then `EXPECT`s a certain number. Only one word gets through, and the machine never prints it.

**What it tells you.** Each position is independent: `LOAD byte i`, a few operations, then `EXPECT i == n`. If you run every step backwards from `n`, you get the original byte, which is an ordinary letter. Every operation has an inverse:

- `XOR n` is undone by `XOR n` (itself).
- `ADD n` is undone by `SUB n`, and `SUB n` by `ADD n`.
- `ROL n` (rotate left by n) is undone by `ROL (8 - n)`.

**What to do.** For each position, start from its `EXPECT` number and undo the instructions above it, from the bottom up. A short script reads the program off the page and does it; in Kali:

```python
def rol(v, by): by %= 8; return ((v << by) | (v >> (8 - by))) & 0xFF
undo = {"XOR": lambda a,n: a^n, "ADD": lambda a,n:(a-n)&0xFF,
        "SUB": lambda a,n:(a+n)&0xFF, "ROL": lambda a,n: rol(a, 8-n)}
# walk each position's EXPECT value back through the ops above it; the result is the letter.
```

(`solve.py` is a complete version.) Put the letters together and run that word on the page.

## Check and build

```powershell
python tools/build.py tiny-machine
python tools/check.py tiny-machine
```
