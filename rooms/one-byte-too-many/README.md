# One Byte Too Many

A **pwn** room (Easy). The login of an old building door reads your name into a box of sixteen letters and never checks how much you type. Right after that box, in memory, sits the small label that says whether you are a guest or the admin.

Type a name long enough to run past your box and into the label. Become the admin.

## How the room works

The memory is a simulation in Python: a 16-byte name buffer followed by an 8-byte role. Writing the input past byte 16 overwrites the role; when it reads `admin`, the flag is given. The page shows the bytes of both after each read, so the overflow is visible. Nothing native is corrupted; the offsets and bytes are real.

## Walkthrough (spoilers)

### The neighbour variable

**What you see.** A door login reads your name into a box of 16 letters "and never checks how much you type". Right after that box sits a small label that is `guest` or `admin`. The page shows the bytes of both after each read, so you can watch the overflow.

**What it tells you.** The two variables are neighbours in memory: `name[16]`, then `role[8]`. If you type more than 16 characters, the extra ones spill past the name and land in the role. This is a buffer overflow. You do not attack the check, you overwrite the thing it checks. The role has to end up reading exactly `admin`.

**What to do.** Send 16 letters to fill the name box, then the word the role must become:

```
AAAAAAAAAAAAAAAAadmin
```

That is sixteen `A` and then `admin`. The role box turns and the safe opens. Watch the byte view: the first 16 bytes are your name, and `admin` has landed on top of `guest`. A safe reader would stop at 16 bytes.

## Check and build

```powershell
python tools/build.py one-byte-too-many
python tools/check.py one-byte-too-many
```
