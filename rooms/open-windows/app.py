"""Open Windows: a server that was set up in a hurry. The player repairs its settings, a burglar checks them."""
import configparser
import ipaddress

from flask import jsonify, render_template, request

from kit import Room

CONFIG = """# /etc/bakery/server.conf
# Set up on a Friday, ten minutes before closing time.

[website]
# Customers come from everywhere, so the shop must listen on every address.
listen = 0.0.0.0:443
# on: a folder without a start page shows the list of its files
directory_listing = on
# what a visitor sees when a page crashes: none, short or full
error_details = full
# customers send photos for photo cakes. File types, separated by commas; * is everything
upload_types = *

[admin]
# The office uses this page. Its computers are 10.0.5.2 to 10.0.5.40, this server is 10.0.5.1
listen = 0.0.0.0:8443
user = flour
password = flour

[database]
# Only the website on this same machine talks to the database.
listen = 0.0.0.0:5432

[backup]
# The website shows everything that is in /var/www
folder = /var/www/backup
every_hours = 24

[system]
security_updates = off
# how long the log is kept
keep_log_days = 1
"""
room = Room("Open Windows", closed=("A quiet night", "Close every window, and leave the shop open for customers."))


def reach(value: str) -> str:
    """Who can connect: everybody, the office, this machine, or nobody we know."""
    try:
        address = ipaddress.ip_address(value.rsplit(":", 1)[0].strip().replace("localhost", "127.0.0.1"))
    except ValueError:
        return "broken"
    if address.is_unspecified:
        return "everybody"
    if address.is_loopback:
        return "machine"
    return "office" if str(address) == "10.0.5.1" else "broken"


def inspect(text: str) -> tuple[list[dict], list[str]]:
    """Returns the windows from top to bottom, and what no longer works for honest people."""
    settings = configparser.ConfigParser(interpolation=None)
    settings.read_string(text)
    get = lambda section, key: settings.get(section, key, fallback="").strip()
    lower = lambda section, key: get(section, key).lower()

    types = {t.strip().lstrip(".*").lower() for t in get("website", "upload_types").split(",")} - {""}
    pictures = {"jpg", "jpeg", "png", "gif", "webp", "heic"}
    password = get("admin", "password")
    folder = get("backup", "folder").rstrip("/") + "/"
    days = int(lower("system", "keep_log_days")) if lower("system", "keep_log_days").isdigit() else 0
    windows = [
        ("Kitchen", lower("website", "directory_listing") != "off", "The burglar opened /photos and got a tidy list of every file in it."),
        ("Counter", lower("website", "error_details") not in ("none", "short"), "The burglar broke a page on purpose. It printed the path of the program and the version of everything."),
        ("Delivery hatch", "*" in get("website", "upload_types") or not types <= pictures, "The burglar sent a photo of a cake called cake.php, and the shop kept it."),
        ("Office", reach(get("admin", "listen")) == "everybody", "The burglar found the office page from the street, on port 8443."),
        ("Safe", len(password) < 12 or password.lower() == lower("admin", "user"), "The burglar tried ten passwords that people often use. One of them, or a very short one, opened the office page."),
        ("Cellar", reach(get("database", "listen")) != "machine", "The burglar knocked at the database, on port 5432, and it answered."),
        ("Attic", folder.startswith("/var/www/") or not folder.startswith("/"), "The burglar downloaded last night's backup like any other page."),
        ("Back door", lower("system", "security_updates") != "on", "The burglar used a hole that was repaired by an update three months ago."),
        ("Night light", days < 30, "In the morning you wanted to know what happened in the last weeks. The log had already been thrown away."),
    ]
    broken = []
    if reach(get("website", "listen")) != "everybody" or not get("website", "listen").endswith(":443"):
        broken.append("Customers cannot open the shop any more.")
    if not {"jpg", "jpeg"} & types and "*" not in get("website", "upload_types"):
        broken.append("Nobody can order a photo cake: the shop refuses their .jpg photos.")
    if reach(get("admin", "listen")) not in ("everybody", "office") or not get("admin", "listen").endswith(":8443"):
        broken.append("The office cannot open its page any more.")
    if reach(get("database", "listen")) in ("office", "broken"):
        broken.append("The website cannot reach its database at 127.0.0.1.")
    if not get("backup", "folder") or not lower("backup", "every_hours").isdigit() or not 0 < int(lower("backup", "every_hours")) <= 48:
        broken.append("There is no fresh backup any more.")
    return [{"name": n, "open": o, "story": s if o else ""} for n, o, s in windows], broken


@room.app.get("/")
def street():
    return render_template("index.html", config=CONFIG, names=[w["name"] for w in inspect(CONFIG)[0]])


@room.app.post("/api/night")
def night():
    text = (request.get_json(silent=True) or {}).get("config")
    if not isinstance(text, str) or len(text) > 8000:
        return jsonify(error="Send the settings file."), 400
    try:
        windows, broken = inspect(text)
    except configparser.Error as problem:
        return jsonify(error="The server does not start with this file. " + str(problem).replace("'<string>', ", "").splitlines()[0]), 400
    flags = {"closed": room.give("closed")} if not broken and not any(w["open"] for w in windows) else {}
    return jsonify(windows=windows, broken=broken, flags=flags)


room.run()
