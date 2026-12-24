"""Ticket 1042: a bicycle workshop that gives every repair a page and a number."""
import random

from flask import abort, redirect, render_template

from kit import Room

room = Room("Ticket 1042", manager=("Not your bike", "Read a job card that was not written for you."))
app = room.app

JOBS = [
    ("Mina Falk", "City bike, green", "Back brake squeals", "Pads changed. Rode it round the block, silent."),
    ("Tom Ashby", "Child's bike, 16 inch", "Left pedal missing", "Pedal found in customer's coat. No charge."),
    ("Ruben Holt", "Racing bike, white", "Gears jump under load", "New chain. Told him to clean it. He will not clean it."),
    ("Iris Vane", "Cargo bike", "Makes a noise", "Spoon in the box. Returned the spoon."),
    ("Okafor family", "Tandem", "They argue about who steers", "Not a mechanical problem."),
    ("Leo Brandt", "Folding bike", "Does not fold", "Hinge greased. Folds. Does not unfold. Greased again."),
    ("Sana Mir", "Mountain bike", "Bent front wheel", "Trued the wheel. Asked about the tree. She won."),
    ("Greta Lind", "City bike, blue", "Light flickers", "Loose wire behind the lamp. Five minutes."),
]
MINE = 1042
owner_job = random.randrange(1031, 1040)
others = [n for n in range(1031, MINE) if n != owner_job]
cards = {number: dict(zip(("name", "bike", "problem", "note"), job)) for number, job in zip(others, random.sample(JOBS * 2, len(others)))}
cards[owner_job] = {"name": "The owner", "bike": "None, this is a note to self", "problem": "New code for the till",
                    "note": "Nobody reads old job cards, so it is safe here."}
cards[MINE] = {"name": "You", "bike": "Touring bike, black", "problem": "Flat tyre, twice this week",
               "note": "Glass in the tyre. Took it out, new tube. Ready on Thursday."}


@app.get("/")
def home():
    return redirect(f"/tickets/{MINE}")


@app.get("/tickets/<int:number>")
def ticket(number: int):
    if number not in cards:
        abort(404)
    secret = room.give("manager") if number == owner_job else None
    return render_template("index.html", number=number, card=cards[number], secret=secret)


@app.errorhandler(404)
def missing(_):
    return render_template("index.html", number=None, card=None), 404


room.run()
