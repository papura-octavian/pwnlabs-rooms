# Slow Drip

A **forensics** room (Medium). The East Library keeps rare books, and somebody outside knows exactly which ones are worth a burglary. The list never left the building: no mail, no upload, no USB stick.

The firewall lets only one thing through, the questions to the name server. You have the log of one day. Find out how the list got out, and what it says.

## How the room works

The stolen table is compressed (gzip), written in base32 and cut into pieces of 24 characters. Each piece is a DNS question `<number>-<piece>.<domain>`, one every ten minutes or so, some repeated and some out of order. The virus scanner and the video site produce strange names too, but from all computers.

## Walkthrough (spoilers)

### The leak

**What you see.** The East Library's firewall blocks everything except DNS questions. You have one day's DNS log and a list of computers. Someone is leaking the rare-books list in the *names* they ask the DNS server to resolve, because whoever owns a domain reads the questions sent to it.

**What it tells you.** A busy hour hides nothing: the thief was patient and asked only now and then. Not every strange name is bad — a virus scanner and a video site also make long, ugly names, but those come from *all* computers. The leak is a strange domain that only *one* computer talks to. So remove the names everyone asks for, then look among what is left for a single-computer domain.

**What to do.** In Kali, in the folder with the log (PowerShell has no `grep`; on Windows, Git Bash works too):

1. `grep -v scanwell dns-queries.txt | grep -v tubular > rest.txt` removes the two noisy sites.
2. `grep -E ' [0-9]{3}-' rest.txt` (with the space before the digits, or the year in `2026-06-03` matches too) leaves names like `004-mzxw6....status.pagewell.example`, all from one address. The part after the piece is the domain; that address plus `grep <address> computers.txt` names the computer (first form). The form takes the whole name (`status.pagewell.example`) or only the registered domain (`pagewell.example`).

### What got out

**What it tells you.** Each name's first part is a numbered piece of the stolen file; some arrived out of order or twice. The pieces use only a-z and 2-7, which is base32, and the joined result is gzip-compressed.

**What to do (continue in Kali).**

```bash
grep -oE '[0-9]{3}-[a-z2-7]+' rest.txt | sort -u > pieces.txt   # ordered, each once
cut -c5- pieces.txt | tr -d '\n' | tr a-z A-Z > file.b32
base32 -d file.b32 > file.gz    # a complaint about the end is fine
zcat file.gz
```

Look for the highest value in the last column: that book's title and shelf are the second answer.

## Check and build

```powershell
python tools/build.py slow-drip
python tools/check.py slow-drip
```
