# Text for an AI assistant

Open this folder in a coding assistant (for example Claude Code), replace the last section with your idea and send all of it.

---

This folder is a room for pwnlabs, a platform where students attack intentionally vulnerable applications in isolated containers. The example room in it works. Turn it into the room described at the end.

Keep to these rules:

- Keep the files `room.json`, `Dockerfile` and `solve.py`, with the same structure. The comments in them explain every field.
- The application reads its flags from the environment variables `PWNLABS_FLAG_<KEY>`, one for each flag in `room.json`. The values are different in every copy. Never write a flag in the code.
- The container runs as a normal user, with a read-only file system except `/tmp` (16 MB), 128 MB of memory, no Linux capabilities and no internet. Everything it needs is installed when the image is built.
- It listens on `0.0.0.0`, on the port in `room.json`, above 1024.
- A student must be able to solve it from outside, through that port only.
- The description sets the scene and the goal. It does not say which vulnerability it is or how to exploit it. A hint points in a direction and gives no steps.
- `solve.py` gets the address of the room as its first argument, attacks it the way a student would and prints every flag. It must not read the source code or the environment.
- The vulnerability must be real, in code that looks like something a developer could write. No comments in the application may give it away.

When you are done, run `app.py` with test values for the flags, run `solve.py` against it and show me that every flag is printed.

## The room I want

Topic:
Level of the students:
Number of flags:
Story:
