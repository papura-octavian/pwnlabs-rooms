# Picture Perfect

A **forensics** room (Intro). Entry 17 won the contest for wild birds. This morning the jury got a letter without a name: "That bird has never been wild in its life."

Download the photo and find out, before the ceremony, where and when it was really taken and what the photographer cut away.

## How the room works

The JPEG has EXIF data: the date, GPS coordinates near one of the six places on the page, and a thumbnail made before the picture was cropped. The place, the day and the sign are new in every lab.

## Walkthrough (spoilers)

A camera writes far more into a file than the picture itself (EXIF): when and where it was taken, and often a small preview made before the photo was cropped. Download the photo and, in Kali, work in its folder.

### Where and when

**What you see.** A prize-winning "wild" heron photo. The rules say it must be from May and taken in the wild; an anonymous letter says the bird was never wild. You report the real place and date.

**What it tells you.** The file's own details say when and at which coordinates it was taken. The table lists six places with coordinates, so match the photo's GPS to one of them. Cameras often write degrees-minutes-seconds; the table is in decimal degrees.

**What to do.**

```bash
exiftool entry-17.jpg                       # look at Date/Time Original and GPS Position
exiftool -c "%.4f" -GPSPosition entry-17.jpg   # the position in decimal degrees
```

Find the place in the table whose numbers almost match, and read the date. (A "reserve" is a wild place; the real coordinates point at a zoo or aviary, which is the catch.)

### The part that was cut off

**What you see.** Cutting the picture is allowed, but nothing that matters may be cut away. A sign stood next to the bird.

**What it tells you.** Many cameras keep a small thumbnail inside the file, made *before* the crop. Some programs that crop a picture forget to update that thumbnail, so it still shows what was cut off.

**What to do.**

```bash
exiftool -b -ThumbnailImage entry-17.jpg > small.jpg   # save the preview
ristretto small.jpg                                    # open it
```

The sign on the right of the uncut preview shows the aviary number and the keeper's first name. Report both.

## Check and build

```powershell
python tools/build.py picture-perfect
python tools/check.py picture-perfect
```
