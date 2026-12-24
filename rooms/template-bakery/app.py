"""Template Bakery: writes names on cakes. The text of the player becomes part of the template."""
import pathlib

from flask import render_template, render_template_string, request

from kit import Room, flag

room = Room("Template Bakery", icing=("The icing recipe", "Make the machine say what is in its settings."),
            oven=("The oven recipe", "Read the recipe that is kept in a file, away from the settings."))
app = room.app
app.config["ICING_RECIPE"] = flag("icing")
pathlib.Path("/tmp/oven-recipe.txt").write_text(f"Grandmother's sponge, do not share: {flag('oven')}\n")

CARD = "Happy birthday, %s!\nWith love from all of us."


@app.route("/", methods=["GET", "POST"])
def bakery():
    name = request.form.get("name", "Dot")[:600]
    problem = False
    try:
        writing = render_template_string(CARD % name)[:9000]
    except Exception as error:  # whatever the player wrote, the bakery stays open
        writing, problem = f"{type(error).__name__}: {error}"[:400], True
    for key in ("icing", "oven"):
        if flag(key) in writing:
            room.give(key)
    return render_template("index.html", name=name, writing=writing, problem=problem)


room.run()
