"""Checks the rooms and makes the store that pwnlabs reads: a zip and a picture for each room, and index.json.
The website around them comes from tools/pages.py.

    python tools/pack.py                  into site/
    python tools/pack.py --live <url>     also stops when a published room changed and its version did not

Set RoomStore:Index of pwnlabs to site/index.json to try the rooms before they are published.
"""
import argparse
import hashlib
import json
import pathlib
import re
import shutil
import sys
import urllib.error
import urllib.request
import zipfile

import pages
from build import read

ROOT = pathlib.Path(__file__).parent.parent
ROOMS, SITE, TEMPLATE = ROOT / "rooms", ROOT / "site", ROOT / "template"

CATEGORIES = ("Web", "Ai", "Pivoting", "Defense", "Forensics", "Crypto", "Reverse", "Pwn", "Osint")
LEVELS = ("Intro", "Easy", "Medium", "Hard")
# Machines that come with pwnlabs, so no room brings them.
WITH_PWNLABS = ("code-runner", "page-reader")
NOT_PACKED = ("cover.webp", "README.md")


def problems(folder: pathlib.Path, room: dict) -> list[str]:
    """What somebody has to repair before the room can be published."""
    found = []

    def need(right: bool, text: str) -> None:
        if not right:
            found.append(text)

    need(room.get("slug") == folder.name and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", folder.name) and len(folder.name) <= 40,
         "slug must be the name of the folder: at most 40 lower-case letters, digits and dashes")
    need(folder.name not in pages.RESERVED, "this slug is the name of a page of the website")
    for key in ("title", "description", "containerPort", "points"):
        need(bool(room.get(key)), f"{key} is missing")
    need(room.get("category") in CATEGORIES, f"category must be one of {', '.join(CATEGORIES)}")
    need(room.get("difficulty") in LEVELS, f"difficulty must be one of {', '.join(LEVELS)}")
    need(isinstance(room.get("version", 1), int) and room.get("version", 1) >= 1, "version must be 1 or more")
    flags = room.get("flags", [])
    need(bool(flags) and all(flag.get("key") and flag.get("title") and "hint" in flag for flag in flags), "every flag needs key, title and hint")
    need(len({flag.get("key") for flag in flags}) == len(flags), "two flags have the same key")
    for name in ("Dockerfile", "README.md", "cover.webp"):
        need((folder / name).exists(), f"{name} is missing")
    for companion in room.get("companions", []):
        machine = re.fullmatch(r"pwnlabs/([a-z0-9-]+)(:latest)?", companion.get("image", ""))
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


def describe(room: dict, package: pathlib.Path) -> dict:
    slug = room["slug"]
    return {
        "slug": slug, "title": room["title"], "description": room["description"], "author": room.get("author", "pwnlabs"),
        "category": room["category"], "difficulty": room["difficulty"], "points": room["points"], "version": room.get("version", 1),
        "topic": room.get("topic"), "needsKali": room.get("needsKali", False), "usesAi": room.get("usesAi", False),
        "players": room.get("players", 1), "memoryMb": room.get("usualMemoryMb"),
        "flags": [{"title": flag["title"], "hint": flag["hint"]} for flag in room["flags"]],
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
    index, wrong = [], []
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
        index.append(entry := describe(room, package))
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
