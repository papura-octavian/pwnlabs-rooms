# Cut and Paste

A **cryptography** room (Medium). The Glue Club makes a paper magazine with scissors and too much coffee. Members have an encrypted card: readers get the paper on Monday, editors sit at the table and see it first.

You can print as many cards as you like, but only for readers. The treasurer says nobody can change what is on a card.

## How the room works

The card is `name=<name>&zine=glue&role=reader`, encrypted with AES-ECB. Equal blocks give equal ciphertext and blocks can be put in any order. The name cannot hold `&` or `=`, but its length decides where the other fields are cut.

## Walkthrough (spoilers)

### The editors' table

**What you see.** The text on a card is cut into pieces of 16 letters and each piece is locked with the same key. Print two cards for the same name: equal pieces look equal. The page shows what is in each piece, and lets you glue pieces in any order.

**What it tells you.** The lock protects a single piece, not the order of the pieces (this is AES in ECB mode). So you cannot write `editor` into a finished card, but you can build a card from pieces of several honest cards. You choose the name, and its length moves everything behind it. The question becomes: which pieces do I need, and which name makes them?

The text is `name=<name>&zine=glue&role=reader`. The card should end in `role=editor`, so you need a piece that ends exactly after `role=`, a piece that starts with `editor`, and an ending that the reader accepts.

**What to do.** Count in groups of 16:

1. A name of 27 letters `a`: `name=` (5) + 27 + `&zine=glue&role=` (16) = 48, so the third piece ends exactly in `role=`. Glue pieces 1, 2 and 3 to the mat.
2. `aaaaaaaaaaaeditor` (11 letters `a`, then `editor`): 5 + 11 = 16, so the second piece starts with your word: `editor&zine=glue`. Glue it.
3. The last piece of a card has a filling the reader checks, so take a real one. A name of 23 letters `a` ends in a piece with only `er` and the filling. Glue it to the end.
4. The card now says `...&role=editor&zine=glueer`. Hold it to the reader.

## Check and build

```powershell
python tools/build.py cut-and-paste
python tools/check.py cut-and-paste
```
