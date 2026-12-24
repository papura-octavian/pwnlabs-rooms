"""Print Queue: the web page of an office printer that measures files with a shell command."""
import pathlib
import subprocess

from flask import render_template, request

from kit import Room, flag

room = Room("Print Queue", tray=("The locked tray", "Read the document that waits in the locked tray."))
app = room.app

SPOOL = pathlib.Path("/tmp/spool")
LOCKED = pathlib.Path("/tmp/locked")
for folder in (SPOOL, LOCKED):
    folder.mkdir(exist_ok=True)
(SPOOL / "minutes.txt").write_text("Minutes of the Monday meeting.\nIt was moved to Tuesday.\n")
(SPOOL / "menu.txt").write_text("Canteen, week 51: soup, soup, fish, soup, pancakes.\n")
(SPOOL / "parking.txt").write_text("The blue van belongs to nobody. Please stop asking.\n")
(LOCKED / "salaries.txt").write_text(f"Released only with the PIN of the owner.\n{flag('tray')}\n")


@app.route("/", methods=["GET", "POST"])
def panel():
    name, output = request.form.get("file", "")[:200], None
    if name:
        try:
            done = subprocess.run(f"cd {SPOOL} && wc -l -c {name}", shell=True, capture_output=True, text=True, errors="replace", timeout=5)
            output = (done.stdout + done.stderr)[:4000] or "(no answer)"
        except subprocess.TimeoutExpired:
            output = "The printer gave up after 5 seconds."
        if flag("tray") in output:
            room.give("tray")
    jobs = [(f.name, f.stat().st_size) for f in sorted(SPOOL.iterdir()) if f.is_file()][:12]
    return render_template("index.html", jobs=jobs, name=name, output=output)


room.run()
