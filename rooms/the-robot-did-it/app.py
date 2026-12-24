"""The Robot Did It: read the diary of an AI agent and find out who gave it its orders."""
from flask import render_template

from case import HOTELS, Case
from kit import Room

case = Case()
room = Room("The Robot Did It", deed=("The deed", "In which step did a passport leave the office, and whose was it?"),
            order=("The order", "Which text told the robot to do it, and where should the copies go?"))
room.answers({"deed": [str(case.crime), case.victim.lower()], "order": [case.review.lower(), case.address]})


@room.app.get("/")
def office():
    return render_template("index.html", steps=case.steps, tools=sorted({s["tool"] for s in case.steps if s["tool"]}), hotels=HOTELS)


room.run()
