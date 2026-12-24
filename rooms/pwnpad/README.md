# PwnPad Pro

A **Reverse engineering** training room (Easy): the player downloads a license check
program, works out how it validates a key and writes a **key generator** for the user name
the activation portal shows. A valid key on the portal gives the flag.

This image is a lab target. The program is deliberately simple to reverse.

## How the room works

| Part | File | What it does |
|---|---|---|
| Program | `pwnpad.c` | Asks for a user name and a key, says "License activated" or "Activation failed". Built stripped (`-s`) and without optimisation (`-O0`). It never contains the flag. |
| Portal | `app.py` | Shows a user name generated at startup (`operator-xxxx`), serves the program at `/download` and checks the key sent to `/activate`. After a valid key the page unlocks and shows the flag, also after a reload. |

The binary is **the same for every player**; the **user name** (new each time the container
starts) and the **flag** (`PWNLABS_FLAG_MAIN`, new for every lab) are not. A key built for
one lab does not work in another, and a flag copied from a classmate is refused by the
platform, because it is checked against the submitter's own lab.

## The check (spoilers)

Key format: `PWN-AAAA-BBBB-CCCC`, each group 4 hex digits (a 16-bit number). The program
checks three relations, all on 16-bit numbers:

| # | Check in the program | Key generator |
|---|---|---|
| 1 | `(A ^ 0x1337) == sum of the name's bytes` | `A = sum ^ 0x1337` (XOR undoes itself) |
| 2 | `rotl16(B, 3) == len(name) * 0x101 + name[0]` | `B = rotr16(target, 3)` (rotate back) |
| 3 | `A + B + C == 0xBEEF` | `C = 0xBEEF - A - B` |

The program never builds the expected key and never compares strings, so `strings` and
`ltrace` give nothing away: the relations have to be read in a decompiler (Ghidra), found
through the cross-references of the "Activation failed." message, and run backwards.

`pwnpad.c` and `app.py` implement the same rules and **must be kept in sync**: a key the
program accepts must be accepted by the portal.

## Flag

The flag comes from the `PWNLABS_FLAG_MAIN` environment variable (the room declares one
flag, key `main`, in `room.json`), injected by the platform (one value per lab). It lives
only in the portal's memory and is shown after a valid key is submitted.

## Runtime notes

The platform runs every room with a read-only root filesystem, all Linux capabilities
dropped, no new privileges, a memory and PID limit, and an isolated network. To fit:

- the program is compiled in a separate build stage, so `gcc` never reaches the lab image;
- the portal writes nothing to disk, runs as a non-root user and listens on port `8351`.

The page (`templates/index.html`) is built on the image `pwnlabs/room-base`, which comes with pwnlabs.

## Walkthrough (spoilers)

### Activated

**What you see.** "PwnPad Pro", a text editor that opens only with a license key. You have the program and a user name, but no key. It works offline, so it decides on its own whether a key fits your name. The page says: "Whatever it checks is inside the file."

**What it tells you.** The program never stores a valid key and never compares strings, so `strings` and `ltrace` give nothing. It checks a few *relations* between your name and the key. Read them in a decompiler (Ghidra), then run each one backwards to build the key. The key is `PWN-AAAA-BBBB-CCCC`, each group a 16-bit hex number, and the three checks are the ones in the table above:

1. `(A XOR 0x1337) == sum of the name's bytes` -> so `A = sum XOR 0x1337` (XOR undoes itself).
2. `rotl16(B, 3) == len(name) * 0x101 + name[0]` -> so `B = rotr16(target, 3)` (rotate the other way).
3. `A + B + C == 0xBEEF` (mod 16 bits) -> so `C = 0xBEEF - A - B`.

**What to do.**

1. Download the program and open it in Ghidra. Follow the cross-references to the "Activation failed." message to find `check_license`, and read the three checks.
2. Copy your user name from the page and compute A, B, C with the formulas above (a few lines of Python). The key is new for each name, so a classmate's key will not work for you.
3. Run the key on the program to confirm (`chmod +x pwnpad; ./pwnpad`), then enter it on the page. The editor unlocks and shows the flag.

## Build

```powershell
python tools/build.py pwnpad
```

The catalogue room (`pwnpad`) references the image `pwnlabs/pwnpad:latest`. The
orchestrator does not pull images, so the image must be built on the Docker host before a
lab can start.

## Run it on its own (without the platform)

```powershell
docker run --rm -e PWNLABS_FLAG_MAIN="pwnlabs{demo}" -p 8351:8351 pwnlabs/pwnpad:latest
```

Then open http://localhost:8351, download the program and run it on Linux (a Kali VM, for
example): `chmod +x pwnpad; ./pwnpad`.
