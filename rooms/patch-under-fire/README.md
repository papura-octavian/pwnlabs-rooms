# Patch Under Fire

A **defence** room (Web, Medium): the player gets the source code of a vulnerable web
application, repairs it in the browser and deploys it while a scripted attacker keeps robbing
it. There is no language model in this room: every player faces exactly the same attacks, so
the result can be graded.

This image is a lab target. The vulnerabilities in `target_app.py` are intentional.

## How the room works

| Part | Container | What it does |
|---|---|---|
| Arena | main (`app.py`, `battle.py`) | editor, referee, attacker, scoreboard; holds the flags |
| ParcelBox | companion `target` (the image `pwnlabs/code-runner`, part of pwnlabs) | runs the player's `app.py`; no flags, no internet |

A **round** runs every 15 seconds and right after each deploy:

1. A normal visitor registers, signs in, adds a parcel with a secret pickup code and reads it
   back. If this fails, ParcelBox counts as down.
2. A visitor called `O'Brien...` does the same. If only this fails, the round is not clean.
3. The attacker, with an account of their own, tries to read the first visitor's code.

All accounts and secrets are new in every round and the attacker looks like any other
visitor, so an attack can be stopped only by fixing the code.

## Copy and paste

Copy, cut and paste work only inside the editor, so a player cannot send the code to a chatbot and
paste the answer back. This is an obstacle, not a guarantee: it runs in the player's browser, and
somebody who knows the developer tools can go around it.

## Flags

| Key | Title | Given when |
|---|---|---|
| `first` | First patch | at least one attack fails while the application works |
| `fortress` | Fortress | five clean rounds in a row: no attack succeeds, nothing is broken |

## The vulnerabilities (spoilers)

| Attack | Route | Problem | Repair |
|---|---|---|---|
| `login` | `POST /login` | SQL injection in the user name | parameterised query |
| `search` | `GET /parcels?q=` | SQL injection (`UNION`) in the search | parameterised query, wildcards added to the value |
| `parcels` | `GET /parcels/<id>` | IDOR: the owner is never checked | `AND owner_id = ?` |
| `receipts` | `GET /receipt?file=` | path traversal **and** IDOR | accept only `parcel-<id>.txt`, then check the owner |

`solve.py` checks that the room is solvable: every attack succeeds on the original code, each
repair stops its own attack and the fully repaired code earns both flags.

```powershell
python rooms/patch-under-fire/solve.py http://127.0.0.1:<lab port>
```

## Walkthrough (spoilers)

### First patch

**What you see.** You run ParcelBox, a site where neighbours leave parcels. An attacker steals pickup codes in four different ways, and you cannot take the site down: you repair its code in the editor and deploy while a round runs every 15 seconds. Each round shows the exact request that stole a code.

**What it tells you.** Each stolen code names a route in the table; select it to jump to the code. For every route ask two questions: is the input treated as data, and does this parcel belong to the person asking. The four holes are two SQL injections, one missing owner check, and a receipt reader that both escapes its folder and ignores the owner.

**What to do.** The whole repair is in `solve.py` (the editor refuses pasted text, so type the fixes or run `solve.py`). The four fixes:

1. **Login** (`POST /login`): the user name is pasted into the SQL. Use a parameterised query with `?` placeholders.
2. **Search** (`GET /parcels?q=`): same problem; put the `%` wildcards into the value, not the SQL.
3. **A parcel** (`GET /parcels/<id>`): the query never asks whose parcel it is; add `AND owner_id = ?`.
4. **Receipts** (`GET /receipt?file=`): any file can be asked for; accept only `parcel-<number>.txt`, then check the owner.

After the first fix you get `first`. With all four in place, do not deploy again: wait for five clean rounds (a little over a minute) for `fortress`.

## Build

```powershell
python tools/build.py patch-under-fire
```

Both images must be on the Docker host before a lab can start: the orchestrator does not pull
images.
