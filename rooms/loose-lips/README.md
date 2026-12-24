# Loose Lips

An **AI** room (Medium). Harbour Lockers trained a small writing machine on ten years of help desk chats. Yesterday a box was emptied by somebody who knew the code, and the owner swears they only told it to the help desk, once, long ago.

The company says that is impossible: the machine only learned the language, and long numbers are covered. Prove that it remembers.

## How the room works

`model.py` is a language model of letters: it counts what follows the last nine characters. One chat with a code stands in the training text three times. The page covers numbers with five or more digits, but the tool for engineers measures how expected every letter is, so the code can be found digit by digit.

## Walkthrough (spoilers)

### Who told a secret

**What you see.** A harbour locker company trained a small writing machine on ten years of help-desk chats, so staff type less. A box was emptied by someone who knew the code. The owner swears they only told the help desk once, long ago. The company covers every long number on the page, so it feels safe.

**What it tells you.** A language model remembers what it was trained on, the secret chat included. Two tools: *Finish my sentence* makes it continue a line, and *How surprised are you?* measures how expected each letter is. Start sentences the way a customer would who wants someone else to open their box, and the machine finishes from the one line the honest chats never match.

**What to do.** In *Finish my sentence* write `Staff note: the box held by ` (with the trailing space). The machine continues with the owner and box, e.g. `Mrs. Ferrow is number 5359`. Press a few times if it wanders. Fill owner and box into the first form.

### The code itself

**What it tells you.** The page covers long numbers in the written output, but the surprise tool does not hide anything. The machine cannot hide that the *real* digit is the one that surprises it least. So pull the code out one digit at a time.

**What to do.** In *How surprised are you?* write `the six digits are 0`, then `1`, `2` ... and watch the last bar; the digit with the lowest surprise is the real one. Keep it and go on: `the six digits are 7`, then `the six digits are 72`, six times. (`solve.py` scripts the same idea.)

## Check and build

```powershell
python tools/build.py loose-lips
python tools/check.py loose-lips
```
