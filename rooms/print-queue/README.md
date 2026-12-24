# Print Queue

A **web** room (Easy). The Kestrel 4100 on the third floor has a little web panel. Type a file name, press Count, and it tells you how many lines and bytes the document has.

There is a locked tray with one document in it, printed only when its owner stands at the machine and types a PIN.

## How the room works

The panel runs `wc -l -c <name>` through a shell (`shell=True`), so the file name is command injection. The locked document is in `/tmp/locked/`.

## Walkthrough (spoilers)

### The locked tray

**What you see.** A printer panel. You type a file name, press **Count**, and it prints the number of lines and bytes of that file. There is a "locked tray" with one document you are not supposed to read.

**What it tells you.** To count lines and bytes the panel almost certainly runs the real command `wc` with your file name. If it builds that command by pasting your text into a shell, then your text is not only a file name: it is part of a shell command. This is command injection. In a shell, `;` ends one command and starts the next.

**What to do.** In the file name box type:

```
menu.txt; cat /tmp/locked/*
```

`wc` counts `menu.txt`, then `;` starts a second command, `cat`, which prints the locked document. The flag is in it. A safe panel would pass the name as a plain argument, never build a shell string from it.

## Check and build

```powershell
python tools/build.py print-queue
python tools/check.py print-queue
```
