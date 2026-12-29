"""Checks the rooms and makes the store that pwnlabs reads: a zip and a picture for each room, and index.json.
The website around them comes from tools/pages.py.

    python tools/pack.py                  into site/
    python tools/pack.py --live <url>     also stops when a published room changed and its version did not

Set RoomStore:Index of pwnlabs to site/index.json to try the rooms before they are published.
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile

import pages
from build import read

ROOT = pathlib.Path(__file__).parent.parent
ROOMS, SITE, TEMPLATE = ROOT / "rooms", ROOT / "site", ROOT / "template"

CATEGORIES = ("Web", "Ai", "Network", "Pivoting", "Defense", "Forensics", "Crypto", "Reverse", "Pwn", "Osint")
LEVELS = ("Intro", "Easy", "Medium", "Hard", "RedTeam")
# Machines that come with pwnlabs, so no room brings them.
WITH_PWNLABS = ("code-runner", "page-reader")
NOT_PACKED = ("cover.webp", "README.md")
LARGEST_MB = 20


NAMES = {str: "a text", int: "a number above 0", bool: "true or false", list: "a list"}
FIELDS = (("title", str, True), ("description", str, True), ("containerPort", int, True), ("points", int, True), ("flags", list, True),
          ("topic", str, False), ("author", str, False), ("version", int, False), ("players", int, False), ("usualMemoryMb", int, False),
          ("needsKali", bool, False), ("usesAi", bool, False), ("aiModel", str, False), ("companions", list, False), ("ports", list, False), ("needsRoot", bool, False), ("hiddenFlags", bool, False))


def problems(folder: pathlib.Path, room: dict) -> list[str]:
    """What somebody has to repair before the room can be published."""
    found = []

    def need(right: bool, text: str) -> None:
        if not right:
            found.append(text)

    need(room.get("slug") == folder.name and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", folder.name) and len(folder.name) <= 40,
         "slug must be the name of the folder: at most 40 lower-case letters, digits and dashes")
    need(folder.name not in pages.RESERVED, "this slug is the name of a page of the website")
    # A link could put a file of the computer that packs the room into the public zip.
    links = [file.name for file in (folder, *folder.rglob("*")) if file.is_symlink()]
    need(not links, f"links to other files are not allowed: {', '.join(links)}")
    if links:
        return found
    need(sum(file.stat().st_size for file in folder.rglob("*") if file.is_file()) <= LARGEST_MB * 1_000_000, f"the folder is larger than {LARGEST_MB} MB")
    for key, kind, must in FIELDS:
        value = room.get(key)
        if must or value is not None:
            need(type(value) is kind and (kind is bool or bool(value)), f"{key} must be {NAMES[kind]}" + (", and it is missing" if value is None else ""))
    need(room.get("category") in CATEGORIES, f"category must be one of {', '.join(CATEGORIES)}")
    need(room.get("difficulty") in LEVELS, f"difficulty must be one of {', '.join(LEVELS)}")
    need(all(room.get(key, 1) >= 1 for key, kind, _ in FIELDS if kind is int and type(room.get(key, 1)) is int), "numbers must be above 0")
    ports = room.get("ports", [])
    need(type(ports) is not list or not ports or (all(type(port) is int and 1 <= port <= 65535 for port in ports) and len(set(ports)) == len(ports) <= 20
         and room.get("containerPort") in ports and room.get("needsKali") is True and room.get("players", 1) == 1),
         'ports must be at most 20 different numbers, with containerPort among them, next to "needsKali": true, and not in a duel')
    # pwnlabs downloads this model together with the room.
    model = room.get("aiModel")
    need(room.get("usesAi") is True if model is not None else not room.get("usesAi"), 'a room with an AI needs both "usesAi": true and "aiModel", the model it was tested with')
    need(type(model) is not str or bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/:-]{0,99}", model)), 'aiModel must be the name of a model in Ollama, for example "qwen3.5:9b"')
    flags = room.get("flags", [])
    texts = ("key", "title") if room.get("hiddenFlags") else ("key", "title", "hint")
    need(bool(flags) and all(type(flag.get(key)) is str and flag[key] for flag in flags for key in texts), f"every flag needs {', '.join(texts[:-1])} and {texts[-1]}")
    need(not room.get("hiddenFlags") or not any(flag.get("hint") for flag in flags), "a room with hidden flags gives no hints")
    need(len({flag.get("key") for flag in flags}) == len(flags), "two flags have the same key")
    for name in ("Dockerfile", "README.md", "cover.webp"):
        need((folder / name).is_file(), f"{name} is missing")
    cover = folder / "cover.webp"
    need(not cover.is_file() or re.match(rb"RIFF....WEBP", cover.read_bytes()[:12], re.S), "cover.webp is not a WebP picture")
    for companion in room.get("companions", []):
        machine = re.fullmatch(r"pwnlabs/([a-z0-9-]+)(:latest)?", companion.get("image", ""))
        need(bool(re.fullmatch(r"[a-z][a-z0-9-]{0,31}", str(companion.get("name")))), "a companion needs a name of lower-case letters, digits and dashes")
        need(bool(machine) and (machine[1] in WITH_PWNLABS or (folder / "companions" / machine[1] / "Dockerfile").exists()),
             f"companion {companion.get('name')}: its image must be pwnlabs/<folder in companions/>")
    return found


def packed(folder: pathlib.Path) -> list[str]:
    left_out = () if folder == TEMPLATE else NOT_PACKED
    names = (file.relative_to(folder).as_posix() for file in folder.rglob("*") if file.is_file() and "__pycache__" not in file.parts)
    return sorted(name for name in names if name not in left_out)


def pack(folder: pathlib.Path, target: pathlib.Path, inside: str = "") -> None:
    """The same files always give the same zip: no compression, no dates, a fixed order."""
    with zipfile.ZipFile(target, "w", zipfile.ZIP_STORED) as archive:
        for name in packed(folder):
            entry = zipfile.ZipInfo(inside + name, (2026, 1, 1, 0, 0, 0))
            entry.create_system = 3
            archive.writestr(entry, (folder / name).read_bytes())


def added_dates() -> dict[str, str]:
    """When each room came into the repository, from the history of git: {"cold-trail": "2026-12-24T20:29:00Z"}."""
    log = subprocess.run(["git", "log", "--reverse", "--no-renames", "--diff-filter=A", "--format=@%at", "--name-only", "--", "rooms/*/room.json"],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    dates, when = {}, ""
    for line in filter(None, log.splitlines()):
        if line.startswith("@"):
            when = datetime.datetime.fromtimestamp(int(line[1:]), datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        else:
            dates.setdefault(line.split("/")[1], when)
    return dates


def describe(room: dict, package: pathlib.Path, added: str | None) -> dict:
    slug = room["slug"]
    return {
        "slug": slug, "title": room["title"], "description": room["description"], "author": room.get("author", "pwnlabs"),
        "category": room["category"], "difficulty": room["difficulty"], "points": room["points"], "version": room.get("version", 1), "added": added,
        "topic": room.get("topic"), "needsKali": room.get("needsKali", False), "usesAi": room.get("usesAi", False), "aiModel": room.get("aiModel"),
        "players": room.get("players", 1), "isMachine": bool(room.get("ports")),
        "needsRoot": any(machine.get("needsRoot") for machine in (room, *room.get("companions", []))), "memoryMb": room.get("usualMemoryMb"),
        "hiddenFlags": room.get("hiddenFlags", False),
        "flags": [{"title": flag["title"], "hint": flag.get("hint", "")} for flag in room["flags"]],
        "machines": [{"name": c["name"], "behind": c.get("behind"), "memoryMb": c.get("memoryMb")} for c in room.get("companions", [])],
        "file": package.name, "sha256": hashlib.sha256(package.read_bytes()).hexdigest(), "image": f"{slug}.webp",
    }


def published(url: str) -> dict[str, dict]:
    try:
        with urllib.request.urlopen(url, timeout=20) as answer:
            return {room["slug"]: room for room in json.load(answer)}
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return {}  # nothing was published yet
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", help="the address of the published index.json")
    live = parser.parse_args().live
    before = published(live) if live else {}

    # Emptied, not deleted: Windows refuses that while a local web server shows the folder.
    SITE.mkdir(exist_ok=True)
    for old in SITE.iterdir():
        shutil.rmtree(old) if old.is_dir() else old.unlink()
    index, wrong, dates = [], [], added_dates()
    for folder in sorted(folder for folder in ROOMS.iterdir() if folder.is_dir()):
        try:
            room = read(folder)
        except (OSError, ValueError) as error:
            wrong.append(f"{folder.name}: room.json cannot be read: {error}")
            continue
        if found := problems(folder, room):
            wrong += [f"{folder.name}: {text}" for text in found]
            continue
        package = SITE / f"{folder.name}.zip"
        pack(folder, package)
        shutil.copyfile(folder / "cover.webp", SITE / f"{folder.name}.webp")
        index.append(entry := describe(room, package, dates.get(folder.name)))
        old = before.get(folder.name)
        if old and old["sha256"].lower() != entry["sha256"] and entry["version"] <= old["version"]:
            wrong.append(f'{folder.name}: it changed, so "version" in room.json must become {old["version"] + 1}. Teachers get the change as an update.')

    if wrong:
        print("\n".join(wrong), file=sys.stderr)
        return 1
    (SITE / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    (SITE / "make-a-room").mkdir()
    pack(TEMPLATE, SITE / "make-a-room" / "pwnlabs-room-template.zip", "my-room/")
    pages.write(SITE, index, ROOMS, TEMPLATE, packed)
    print(f"{len(index)} rooms in {SITE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
