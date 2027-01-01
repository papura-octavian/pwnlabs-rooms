"""The website of the store: the list of rooms, a page for each room and the page about making one. tools/pack.py calls it."""
import hashlib
import html
import pathlib
import re
import shutil

import prose

HERE = pathlib.Path(__file__).parent
REPOSITORY = "https://github.com/papura-octavian/pwnlabs-rooms"
ADDRESS = "https://papura-octavian.github.io/pwnlabs-rooms/"
# Folders of the site, so no room can have these names.
RESERVED = ("assets", "make-a-room")

LEVELS = ("Intro", "Easy", "Medium", "Hard", "RedTeam")
LEVEL_NAMES = {"RedTeam": "Red Team"}


def level_name(level: str) -> str:
    return LEVEL_NAMES.get(level, level)
CATEGORIES = {
    "Web": ("Web", "Shops, clinics and small tools that trust their visitors a little too much."),
    "Ai": ("AI", "Assistants and models that can be talked into things, and the guards around them."),
    "Network": ("Network", "A machine with a few open services. Find them, get in, and see how far you can go."),
    "Pivoting": ("Pivoting", "One machine leads to the next. The last one cannot be reached from outside."),
    "Defense": ("Defense", "Something is under attack or badly set up. Repair it, and keep it working."),
    "Forensics": ("Forensics", "It has already happened. Find out how, from what was left behind."),
    "Crypto": ("Cryptography", "Ciphers, keys and signatures, each used slightly wrong."),
    "Reverse": ("Reverse engineering", "Only the finished program is there. Work out what it checks."),
    "Pwn": ("Pwn", "Programs that write past the end of their own memory."),
    "Osint": ("OSINT", "Everything is public. Put it together."),
}
# About working on the room in this repository, which the site does not need.
FOR_AUTHORS = ("Check and build", "Build", "Run it on its own (without the platform)")
LONGEST_FILE = 60_000

e = html.escape


def size(count: int) -> str:
    return f"{count / 1_000_000:.1f} MB" if count >= 1_000_000 else f"{max(1, round(count / 1000))} KB"


def plural(count: int, one: str) -> str:
    return f"{count} {one}{'' if count == 1 else 's'}"


def version_of(name: str) -> str:
    return hashlib.sha256((HERE / "web" / name).read_bytes()).hexdigest()[:8]


def document(title: str, description: str, body: str, up: str, here: str, path: str, image: str | None = None) -> str:
    """up: the way back to the front page, "" or "../"."""
    def link(name: str, target: str, key: str) -> str:
        return f'<a href="{target}"{" aria-current=page" if key == here else ""}>{name}</a>'

    picture = f'<meta property="og:image" content="{ADDRESS}{image}">\n<meta name="twitter:card" content="summary_large_image">\n' if image else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<meta name="color-scheme" content="dark light">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{ADDRESS}{path}">
{picture}<link rel="icon" type="image/svg+xml" href="{up}assets/favicon.svg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..700&amp;family=IBM+Plex+Mono&amp;display=swap" media="print" onload="this.media='all'">
<link rel="stylesheet" href="{up}assets/style.css?{version_of('style.css')}">
<script src="{up}assets/site.js?{version_of('site.js')}" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to the content</a>
<header class="top">
<a class="brand" href="{up or './'}"><img src="{up}assets/favicon.svg" alt="" width="28" height="28">pwnlabs rooms</a>
<nav aria-label="Site">{link('Rooms', up or './', 'rooms')}{link('Make a room', up + 'make-a-room/', 'make')}<a href="{REPOSITORY}">GitHub</a></nav>
</header>
<main id="main">
{body}
</main>
<footer>
<p>The rooms are vulnerable on purpose. Run them only inside pwnlabs or on a closed network.</p>
<p>Free to use and change, under the <a href="{REPOSITORY}/blob/main/LICENSE">MIT license</a>.</p>
</footer>
</body>
</html>
"""


# ---- pieces ----

# Above the four bars: a red hat with glasses, the same as in pwnlabs (client/src/app/shared/level).
RED_HAT = ('<svg viewBox="0 0 24 20" width="24" height="20" aria-hidden="true">'
           '<path fill="#e8283c" d="M6.3 8.6C6.5 4.4 7.7 1.5 9.7 1.5c1 0 1.5.8 2.3.8s1.3-.8 2.3-.8c2 0 3.2 2.9 3.4 7.1z"/>'
           '<path fill="#8c1020" d="M6.3 6.9h11.4l.2 3H6.1z"/>'
           '<path fill="#e8283c" d="M1 8c2.8 1 6.5 1.3 11 1.3S20.2 9 23 8c.3 2.3-4.6 3.9-11 3.9S.7 10.3 1 8z"/>'
           '<g fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round">'
           '<circle cx="7.9" cy="16.4" r="2.85"/><circle cx="16.1" cy="16.4" r="2.85"/><path d="M10.8 16c.7-.6 1.7-.6 2.4 0"/></g></svg>')


def level(room: dict) -> str:
    if room["difficulty"] == "RedTeam":
        return f'<span class="level red-team">{RED_HAT}<b>RED TEAM</b></span>'
    bars = [name for name in LEVELS if name != "RedTeam"]
    steps = bars.index(room["difficulty"]) + 1
    return f'<span class="level"><span class="steps" aria-hidden="true">{"".join(f"<i{" class=on" if n < steps else ""}></i>" for n in range(len(bars)))}</span>{level_name(room["difficulty"])}</span>'


def card(room: dict, up: str, heading: str = "h3") -> str:
    needs = [plural(len(room["flags"]), "flag")]
    needs += ["two players"] * (room["players"] > 1) + ["the Kali of pwnlabs" if room["isMachine"] else "Kali"] * room["needsKali"] + ["AI model"] * room["usesAi"]
    words = " ".join([room["title"], CATEGORIES[room["category"]][0], room["category"], level_name(room["difficulty"]), room["topic"] or "", room["author"],
                      "duel" if room["players"] > 1 else "", *needs, room["description"]]).lower()
    return (f'<li data-category="{room["category"]}" data-level="{room["difficulty"]}" data-words="{e(re.sub(r"\s+", " ", words))}">'
            f'<a href="{up}{room["slug"]}/"><img src="{up}{room["image"]}" alt="" loading="lazy" width="1200" height="675">'
            f'<{heading}>{e(room["title"])}</{heading}></a><p>{level(room)}<span>{", ".join(needs)}</span></p></li>')


def files(folder: pathlib.Path, names: list[str]) -> str:
    rows = []
    for name in names:
        data = (folder / name).read_bytes()
        try:
            text = data.decode("utf-8") if len(data) <= LONGEST_FILE else None
        except UnicodeDecodeError:
            text = None
        line = f"<code>{e(name)}</code><span>{size(len(data)) if len(data) >= 1000 else f'{len(data)} bytes'}</span>"
        rows.append(f'<li class="closed">{line}</li>' if text is None else
                    f'<li><details><summary>{line}</summary><pre tabindex="0" aria-label="{e(name)}"><code>{e(text)}</code></pre></details></li>')
    return f'<ul class="files">{"".join(rows)}</ul>'


def fold(title: str, more: str, inside: str) -> str:
    return f'<details class="fold"><summary><h3>{title}</h3><span>{more}</span></summary><div class="inside">{inside}</div></details>'


def download(name: str, bytes_: int, label: str) -> str:
    return f'<a class="btn" href="{name}" download>{label}<span>zip, {size(bytes_)}</span></a>'


def machines(room: dict) -> str:
    if not room["machines"]:
        return ""
    steps, front = [], {None}
    while row := [m["name"] for m in room["machines"] if m["behind"] in front]:
        steps.append(row)
        front = set(row)
    wire = '<i class="wire" aria-hidden="true"></i>'
    inside = "".join(f'{wire}<span class="step">{"".join(f"<span class=machine>{e(name)}</span>" for name in row)}</span>' for row in steps)
    model = f'{wire}<span class="machine outside">AI model<small>shared by all</small></span>' if room["usesAi"] else ""
    return (f'<h2>How the machines are connected</h2><div class="lab"><span class="machine outside">{"Kali" if room["needsKali"] else "Browser"}</span>{wire}'
            f'<div class="own"><span class="cap">Private for each {"pair of students" if room["players"] > 1 else "student"}</span>'
            f'<span class="machine">The room</span>{inside}</div>{model}</div>')


def walkthrough(folder: pathlib.Path, description: str) -> str:
    """The README without its title, without the story the page already tells and without the parts for authors."""
    text = (folder / "README.md").read_text(encoding="utf-8")
    parts = re.split(r"^(?=## )", re.sub(r"\A\s*# .*\n", "", text), flags=re.M)
    told = " ".join(description.split())
    parts[0] = "\n\n".join(p for p in parts[0].split("\n\n") if re.sub(r"^An? \*\*.+?\*\* room \(.+?\)\. ", "", " ".join(p.split())) not in told) + "\n\n"
    kept = [part for part in parts if not part.startswith(tuple(f"## {name}\n" for name in FOR_AUTHORS))]
    return prose.render("".join(kept).replace(" (spoilers)", "").replace(" **Spoilers below.**", ""), top=4)


# ---- pages ----

def front(index: list[dict]) -> str:
    known = [category for category in CATEGORIES if any(room["category"] == category for room in index)]
    choices = "".join(f'<button type="button" data-category="{key}" aria-pressed="false">{CATEGORIES[key][0]}</button>' for key in known)
    levels = "".join(f'<button type="button" data-level="{name}" aria-pressed="false">{level_name(name)}</button>' for name in LEVELS)
    groups = "".join(
        f'<section class="group" aria-labelledby="{key.lower()}"><div class="about"><h2 id="{key.lower()}">{CATEGORIES[key][0]}</h2><p>{CATEGORIES[key][1]}</p></div>'
        f'<ul class="rooms">{"".join(card(room, "") for room in sorted((r for r in index if r["category"] == key), key=lambda r: (LEVELS.index(r["difficulty"]), r["title"])))}</ul></section>'
        for key in known)
    about = "Practice rooms for cybersecurity classes. See what is inside each one, install it in pwnlabs or download it."
    return document("pwnlabs rooms", about, f"""<div class="intro">
<h1>{len(index)} rooms for practising cybersecurity</h1>
<p>Each one is a small invented place with a real mistake in it. In class, every student gets a private copy with flags of their own. Teachers install rooms from the Store page of pwnlabs, or download them here.</p>
</div>
<form class="find" role="search" hidden>
<input type="search" name="q" placeholder="Search: login, tunnels, kali" aria-label="Search the rooms" autocomplete="off">
<div class="pick" role="group" aria-label="Category"><button type="button" data-category="" aria-pressed="true">All</button>{choices}</div>
<div class="pick" role="group" aria-label="Level"><button type="button" data-level="" aria-pressed="true">Any level</button>{levels}</div>
</form>
<p class="found" role="status" hidden></p>
{groups}""", "", "rooms", "")


def room_page(room: dict, folder: pathlib.Path, names: list[str], package: pathlib.Path, index: list[dict]) -> str:
    category = CATEGORIES[room["category"]][0]
    text = "".join(f"<p>{e(part)}</p>" for part in room["description"].split("\n\n"))
    hints = "".join(f'<li><h4>{e(flag["title"])}</h4>{f"<p>{e(flag['hint'])}</p>" if flag["hint"] else ""}</li>' for flag in room["flags"])
    topic = f'<p>What it is about: <strong>{e(room["topic"])}</strong>.</p>' if room["topic"] else ""
    facts = {
        "Level": level(room),
        "Flags": f'{len(room["flags"])}{" hidden" if room["hiddenFlags"] else ""}, for {int(room["points"])} points',
        "Students need": "The Kali of pwnlabs" if room["isMachine"] else "Kali" if room["needsKali"] else "A browser",
        "Rights": "Root inside the lab" if room["needsRoot"] else "",
        "Players": "Two, against each other" if room["players"] > 1 else "",
        "Machines": str(len(room["machines"]) + 1) if room["machines"] else "",
        "AI model": e(room["aiModel"] or "") if room["usesAi"] else "",
        "Memory": f'{int(room["memoryMb"])} MB for each {"pair" if room["players"] > 1 else "student"}' if room["memoryMb"] else "",
        "Version": str(int(room["version"])),
        "Made by": e(room["author"]),
    }
    others = sorted((r for r in index if r["category"] == room["category"] and r is not room),
                    key=lambda r: (abs(LEVELS.index(r["difficulty"]) - LEVELS.index(room["difficulty"])), r["title"]))[:3]
    upload = ("Rooms for two players cannot be uploaded, so install this one from the Store." if room["players"] > 1 else
              "Or download it, change what you like, and add it with <b>Upload a room</b> on the Rooms page.")
    more = (f'<section class="more"><h2>More in {category}</h2><ul class="rooms">{"".join(card(other, "../") for other in others)}</ul></section>' if others else "")
    return document(f'{room["title"]}, a pwnlabs room', room["description"].split("\n\n")[0], f"""<p class="back"><a href="../">Rooms</a> / <a href="../?category={room["category"]}">{category}</a></p>
<h1>{e(room["title"])}</h1>
<div class="columns">
<article>
<img class="cover" src="../{room["image"]}" alt="The first page of {e(room["title"])}" width="1200" height="675">
<div class="story">{text}</div>
{machines(room)}
<h2>For teachers</h2>
<p class="note">From here on the answers are visible.</p>
{fold("The flags" if room["hiddenFlags"] else "Hints", "Students see only how many there are" if room["hiddenFlags"] else "One for each flag", topic + f'<ol class="hints">{hints}</ol>')}
{fold("How it works and how it is solved", "Step by step", f'<div class="prose">{walkthrough(folder, room["description"])}</div>')}
{fold("Files", f"{len(names)} in the zip", files(folder, names))}
</article>
<aside>
{download(f"../{package.name}", package.stat().st_size, "Download the room")}
<div class="how"><h2>Use it in class</h2>
<p>In pwnlabs, open <b>Store</b>, find {e(room["title"])} and press <b>Install</b>. The server builds and tests it.</p>
<p>{upload}</p></div>
<dl>{"".join(f"<dt>{name}</dt><dd>{value}</dd>" for name, value in facts.items() if value)}</dl>
<button type="button" class="copy" data-copy="{room["sha256"]}" hidden>Copy the SHA-256 of the zip</button>
</aside>
</div>
{more}""", "../", "", f'{room["slug"]}/', room["image"])


def make_page(template: pathlib.Path, names: list[str], package: pathlib.Path) -> str:
    prompt = (template / "PROMPT.md").read_text(encoding="utf-8").split("---", 1)[1].strip()
    body = (HERE / "web" / "make-a-room.html").read_text(encoding="utf-8")
    for key, value in {
        "download": download(package.name, package.stat().st_size, "Download the template"), "files": files(template, names),
        "prompt": e(prompt), "repository": REPOSITORY, "categories": ", ".join(CATEGORIES), "levels": ", ".join(LEVELS),
    }.items():
        body = body.replace("{" + key + "}", value)
    return document("Make a room for pwnlabs", "A working example room to change into your own, the rules of a lab, and how to publish it here.",
                    body, "../", "make", "make-a-room/")


def write(site: pathlib.Path, index: list[dict], rooms: pathlib.Path, template: pathlib.Path, packed) -> None:
    """packed(folder): the names of the files that go into the zip of a folder."""
    def save(path: str, text: str) -> None:
        (site / path).parent.mkdir(exist_ok=True)
        (site / path).write_text(text, encoding="utf-8", newline="\n")

    (site / "assets").mkdir()
    for name in ("style.css", "site.js", "favicon.svg"):
        shutil.copyfile(HERE / "web" / name, site / "assets" / name)
    save("index.html", front(index))
    for room in index:
        save(f'{room["slug"]}/index.html', room_page(room, rooms / room["slug"], packed(rooms / room["slug"]), site / room["file"], index))
    save("make-a-room/index.html", make_page(template, packed(template), site / "make-a-room" / "pwnlabs-room-template.zip"))
    save("404.html", document("Not found", "This page does not exist.", f'<div class="intro"><h1>There is no such room</h1><p>It may have been renamed or taken out. <a href="{ADDRESS}">See all the rooms</a>.</p></div>',
                              "/pwnlabs-rooms/", "", "404.html"))
