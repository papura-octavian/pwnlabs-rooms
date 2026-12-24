"""Visitor Badge: the front desk of an office tower. The badge lives in a cookie."""
from flask import abort, make_response, render_template, request

from kit import Room

room = Room("Visitor Badge", archive=("Staff only", "Open a door that is not for visitors."))
app = room.app

DOORS = {
    "cafe": ("Café", "G", "visitor", "Coffee is free until eleven. The good chairs are by the window."),
    "gallery": ("Photo gallery", "1", "visitor", "Forty years of the tower, from the first crane to the new lifts."),
    "archive": ("Archive", "4", "staff", "Rows of grey boxes, sorted by year. On the desk lies the key register, open at today's page."),
    "roof": ("Roof garden", "12", "visitor", "Closed in wind. Today there is wind."),
}


def badge() -> dict[str, str]:
    parts = (part.split("=", 1) for part in request.cookies.get("badge", "").split("&") if "=" in part)
    return {"name": "Guest", "access": "visitor", **dict(parts)}


@app.get("/")
def lobby():
    page = make_response(render_template("index.html", doors=DOORS, badge=badge(), inside=None))
    if "badge" not in request.cookies:
        page.set_cookie("badge", "name=Guest&access=visitor")
    return page


@app.get("/door/<name>")
def door(name: str):
    if name not in DOORS:
        abort(404)
    title, floor, needed, text = DOORS[name]
    allowed = needed == "visitor" or badge()["access"] == needed
    if allowed and name == "archive":
        room.give("archive")
    return render_template("index.html", doors=DOORS, badge=badge(), inside=(title, text if allowed else None, needed)), 200 if allowed else 403


room.run()
