# Borrowed Keys

A **pivoting** room (Medium). The Harbour Ops console sits inside a company network and can open a page on any of its machines. Your computer cannot reach those machines; the console can.

One machine leaves a password lying around. The same password opens another machine that was supposed to be safe. Find the key on the first, borrow it for the second.

## How the room works

The console fetches pages on two internal machines. `files` has no login and holds a note where an admin admits reusing one password. `vault` wants that password (HTTP Basic auth) and then gives the flag. The password is new in every lab and shared between the two companions by an environment variable.

## Walkthrough (spoilers)

### The careless note

**What you see.** A console that opens pages on two machines. `files` is described as "the open team file share", `vault` asks for a password.

**What it tells you.** You have no password, so start with the machine that does not want one. A path of `/` is the front page of a machine, and it usually says what else is there.

**What to do.** Open host `files`, path `/`. In the answer there are links to `/notes/todo.txt` and `/notes/passwords.txt`. The second name speaks for itself: open it. It holds the first flag, and a sentence that says one password is used for everything, the vault included.

### The borrowed key

**What you see.** Host `vault`, path `/` answers 401: "The vault is locked. Send the password (HTTP Basic auth)."

**What it tells you.** The console has two fields for "if the host asks": a user and a password. The note named the vault, so that password is worth a try here. Trying a found password on every other door is called password reuse, and it is how one careless note opens a whole company.

**What to do.** Open host `vault`, path `/`, user `admin`, and the password from the note. The combination of the safe is the flag.

## Check and build

```powershell
python tools/build.py borrowed-keys
python tools/check.py borrowed-keys
```
