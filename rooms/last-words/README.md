# Last Words

A **forensics** room (Hard). At the Hollin Hill observatory three astronomers wrote a discovery into the observation book, a file on the computer under the dome. In the morning the file was locked and a note asked for money.

You have the log of the gate, a copy of the disk and a copy of the memory. No single one of them knows the whole story. Put the night together again and open the book.

## How the room works

`evidence.py` builds three pieces that belong together. The log has one login without a key card. The FAT12 disk has the deleted program and the locked file. The memory has the environment of the program, twice: a test run with another key, and the real one. The lock is an XOR with SHA-256 blocks, so running it again opens the file.

## Walkthrough (spoilers)

In Kali, after `unzip evidence.zip`. Each piece answers one question and gives you what you need for the next.

### Through the gate

**What you see.** `gate.log` is full of failed logins from everywhere. The page says: "One visitor did not rattle."

**What it tells you.** Whoever does not rattle has the right password. So leave out everything that failed and compare only the logins that worked. You look for what is different about one of them.

**What to do.** `grep 'login for' gate.log | grep -v failed`. All the others used a key card, one says `key card not present`. That line has the account and the address.

### The tool

**What you see.** "The program that did it is gone from the index, but the disk was not wiped."

**What it tells you.** A deleted file loses its place in the index and the first letter of its name, but its content stays. `strings` reads the whole disk and does not care about the index.

**What to do.** `strings disk.img`. You find the index, the note that asks for money, and the source of a Python program. Its first line has its full name, for example `moth.py`.

### The key

**What you see.** The program reads its key from an environment variable, `NIGHTKEY`, so it is not in the program and not on the disk. The page says that programs leave their settings in memory.

**What it tells you.** In memory the variables of a program stand right behind the command that started it. The program was started more than once, so one key may be only a test. The right one belongs to the command with the name of the observation book.

**What to do.** `strings memory.raw | grep -A 6 BOOK.TXT` shows the command and, behind it, `NIGHTKEY=...`. The other key belongs to `TEST.TXT`.

### The observation book

**What you see.** You have the program and the key. The program mixes the file with a stream of bytes made from the key, using XOR (`^`).

**What it tells you.** XOR twice with the same bytes gives back what was there before. So the program that locks the book also opens it: run it again, with the same key.

**What to do.**

1. Take the locked file out of the disk: `7z x disk.img` extracts `BOOK.LCK`.
2. Copy the program into `lock.py` and remove its last two lines, because they delete files.
3. `NIGHTKEY=<key> python3 lock.py BOOK.LCK` writes the opened text over `BOOK.LCK`.
4. `cat BOOK.LCK` has the name of the discovery.

## Check and build

```powershell
python tools/build.py last-words
python tools/check.py last-words
```
