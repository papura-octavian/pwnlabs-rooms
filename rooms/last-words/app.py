"""Last Words: an observatory lost its observation book. A log, a disk and the memory tell what happened."""
from flask import Response, render_template

from evidence import Evidence
from kit import Room

case = Evidence()
ARCHIVE = case.archive()
room = Room("Last Words", door=("Through the gate", "Whose account did the intruder use, and from which address?"),
            tool=("The tool", "Which program locked the book?"),
            key=("The key", "It was never written to the disk. Find it anyway."),
            book=("The observation book", "Open it and read the name of the discovery."))
CARDS = [
    ("door", "gate.log", "Through the gate", "The log of the front door, a day and a half long. The whole internet rattles at this door, day and night. One visitor did not rattle.",
     [("Account", ""), ("Address", "198.51.100.x")]),
    ("tool", "disk.img", "The tool", "A copy of the computer's disk (FAT12). The program that did it is gone from the index, but the disk was not wiped.", [("Full name of the program", "NAME.EXT")]),
    ("key", "memory.raw", "The key", "The night guard pulled no plug, so the memory could be copied before the computer was switched off. Programs leave their settings there.", [("The key that locked the book", "0000-0000-0000-0000")]),
    ("book", "all three", "The observation book", "Now you know what the program does and with which key it ran. What it did can be done again.", [("What did they call the new object?", "")]),
]
room.answers({"door": [case.user, case.address], "tool": [case.tool.lower()], "key": [case.key], "book": [case.star.lower().removeprefix("the ")]},
             clean=lambda t: t.strip().lower().removeprefix("the "))


@room.app.get("/")
def home():
    return render_template("index.html", cards=CARDS)


@room.app.get("/evidence.zip")
def evidence():
    return Response(ARCHIVE, mimetype="application/zip", headers={"Content-Disposition": 'attachment; filename="evidence.zip"'})


room.run()
