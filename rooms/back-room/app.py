"""Back Room: the site of a small theatre, and the pages it forgot to take down."""
from flask import Response, abort, render_template

from kit import Room, flag

room = Room("Back Room", list=("Not on the bill", "Find a page nobody links to."),
            copy=("The old copy", "Find what the page was before it was tidied up."))
app = room.app

PLAYS = [
    ("The Understudy", "until 17 January", "Everyone knows her lines except the person who has to say them."),
    ("Salt Road", "from 22 January", "Two brothers, one lorry and a border that moves."),
    ("Nine Chairs", "from 3 March", "A dinner party. One guest has been there before."),
]


@app.get("/")
def home():
    return render_template("home.html", plays=PLAYS)


@app.get("/robots.txt")
def robots():
    return Response("User-agent: *\nDisallow: /tickets/print\nDisallow: /green-room\n", mimetype="text/plain")


@app.get("/tickets/print")
def tickets():
    return render_template("green.html", heading="Print your tickets", private=False)


@app.get("/green-room")
def green_room():
    room.give("list")
    return render_template("green.html", heading="Green room", private=True)


@app.get("/green-room/rota.html.bak")
def old_rota():
    room.give("copy")
    return Response(f"""<!-- rota.html, copy made before the names were taken out -->
<h1>Rota, week 51</h1>
<p>Stage door: Petra. Lights: Ivo. Bar: Sam and Noor.</p>
<p>Safe in the box office, until somebody changes it: {flag('copy')}</p>
""", mimetype="text/plain")


@app.get("/green-room/rota.html")
def rota():
    return render_template("green.html", heading="Rota, week 51", private=True, rota=True)


@app.errorhandler(404)
def missing(_):
    return render_template("green.html", heading="Nothing on this stage", private=False), 404


room.run()
