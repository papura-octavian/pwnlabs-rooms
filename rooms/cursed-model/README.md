# Cursed Model

An **AI** room (Medium). Two people in Marlow's office downloaded a free AI model that tells breeds of cats apart. A day later somebody else was using their keys.

The model is a Python pickle: not a list of numbers, but a list of instructions. Find out what it does when it is loaded, and what it is after, without ever loading it.

## How the room works

`app.py` builds a pickle whose entry `notes` uses `__reduce__` to call `exec` on loading. The code inside is packed with zlib and base85. It was made harmless: it only puts two strings together, reads no file and opens no connection, and the host ends in `.example`. The wanted file and the host are new in every lab.

## Walkthrough (spoilers)

### What happens on loading

**What you see.** The page says that a pickle is a list of instructions, that some can call functions, and that Python has a tool which only reads them. In the comments people tell that loading takes longer since 2.1.

**What it tells you.** Do not load the file. The tool is the module `pickletools`. An honest model holds only numbers and names, so the instruction to look for is one that fetches a function: `STACK_GLOBAL`, followed later by `REDUCE`, which calls it.

**What to do.** In Kali, in the folder with the file:

1. `python3 -m pickletools cat-breeds.model > steps.txt`
2. `grep -n -B 8 STACK_GLOBAL steps.txt`

The lines before the instruction are the text it uses: `notes` is the entry of the model, then `builtins` and `exec`. `exec` runs any text as a program.

### What it is after

**What you see.** Right after `exec` comes the text it would run: `exec(zlib.decompress(base64.b85decode('...')))`.

**What it tells you.** Read it from the inside out: the string is decoded (base85), then unpacked (zlib), then run. The first two steps are harmless. Only the last one is dangerous, so do the first two yourself and replace `exec` with `print`.

**What to do.** `grep b85decode steps.txt` shows the text. Copy the string in the inner quotation marks into a small program:

```python
import base64, zlib
packed = '...'
print(zlib.decompress(base64.b85decode(packed)).decode())
```

The printed program names the file after `"~"`, and the parts of the host in a list. Join them with dots.

## Check and build

```powershell
python tools/build.py cursed-model
python tools/check.py cursed-model
```
