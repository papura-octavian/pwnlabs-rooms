# Your own pwnlabs room

This folder is a complete, working room. Change it into yours, zip it and upload it in pwnlabs under **Rooms**.

| File | What it is |
|---|---|
| `room.json` | title, description, points and the list of flags |
| `Dockerfile` | how the room is built |
| `app.py`, `templates/` | the vulnerable application |
| `solve.py` | optional: a program that solves the room |
| `PROMPT.md` | text to give to an AI assistant that writes the room for you |

## What pwnlabs does with it

1. It builds the room on the server. You do not need Docker.
2. It starts a copy, with the same limits a student's lab has, and checks that it answers.
3. With `solve.py`, it solves two copies, each with different flags. The room is then *Verified automatically*.
4. Without `solve.py`, start the room yourself and find every flag once. The room is then *Tested by you*.

If something fails, the page of the room shows the output.

Every field of `room.json`, and how to publish your room for other teachers: https://papura-octavian.github.io/pwnlabs-rooms/make-a-room/

## Rules of a lab

- The file system is read-only. Only `/tmp` can be written, 16 MB.
- No root and no special rights, 128 MB of memory, no internet.
- Flags come from environment variables and are different for every student. Never write a flag in the code.
- `solve.py` and `.md` files are left out of the room, so students cannot find them there.

## Try it on your computer

```
pip install flask requests
python app.py
python solve.py http://127.0.0.1:8080
```

Without the server the page has no style; everything else works.
