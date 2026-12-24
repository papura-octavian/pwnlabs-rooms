# Deleted, Not Gone

A **forensics** room (Intro). The silver cup of the Oakhurst Chess Club disappeared from a locked cabinet. The club keeps its papers on an old floppy disk, and since this morning there is more free space on it than last week.

Somebody deleted two files. You have a copy of the whole disk and a viewer that shows every block of it. Find out where the cup was, and where it is now.

## How the room works

The room builds a FAT12 image (360 KB) with three files and two deleted ones: the entry in the index loses its first letter, the chain of blocks is cleared, the data stays. The viewer on the page shows any block and copies a range of blocks into a file. The hiding place, the locker and the position of the files are new in every lab. The image can also be examined with other tools.

## Walkthrough (spoilers)

### The deleted letter

**What you see.** The index has two crossed-out names, `?ETTER.TXT` and `?OCKER.PNG`. The page says that deleting only marks the blocks as free.

**What it tells you.** The names are LETTER and LOCKER: only the first letter was lost. The text of the letter is still somewhere in the blocks that count as free. So look in blocks that are free but not empty.

**What to do on the page.** Click a blue block near the end of `SCORES.CSV`, then go through the free blocks after it with the right arrow key until one has text. The letter says where the cup was for one night.

**What to do in Kali.** Download the image. `strings` prints every readable text in a file, whether it belongs to a file or not:

```bash
strings -n 12 chessclub.img
```

It is a lot of text, and you know what the story is about, so search for it:

```bash
grep -a "cup" chessclub.img
```

### The deleted photo

**What you see.** The letter says that there is a photo of the locker on the same disk. The index gives its size in bytes.

**What it tells you.** A picture is not readable text, but every kind of file starts with the same few bytes. A PNG starts with `89 50 4e 47`, shown as `.PNG`. Files are written into blocks that follow each other, so from the start and the size you know where it ends.

**What to do on the page.** Go on through the free blocks after `OPENINGS.TXT` until one starts with `.PNG`. Divide the size by 1024 and round up: that many blocks belong to it. Type the first and the last block under the viewer and copy them.

**What to do in Kali.** Find the start with `xxd` (the second line it prints; the first is the index):

```bash
xxd chessclub.img | grep "PNG"
```

Then let a tool cut the picture out. It does the same: it looks for the first bytes and the end of a PNG.

```bash
foremost -t png -o out chessclub.img
ristretto out/png/*.png
```

The hand points at the locker in the middle.

## Check and build

```powershell
python tools/build.py deleted-not-gone
python tools/check.py deleted-not-gone
```
