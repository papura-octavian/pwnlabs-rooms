"""Checks the rooms and makes the store that pwnlabs reads: a zip and a picture for each room, and index.json.

    python tools/pack.py                  into site/
    python tools/pack.py --live <url>     also stops when a published room changed and its version did not

Set RoomStore:Index of pwnlabs to site/index.json to try the rooms before they are published.
"""
import argparse
import hashlib
import html
import json
import pathlib
import re
import shutil
import sys
import urllib.error
import urllib.request
import zipfile

ROOT = pathlib.Path(__file__).parent.parent
ROOMS, SITE = ROOT / "rooms", ROOT / "site"
REPOSITORY = "https://github.com/papura-octavian/pwnlabs-rooms"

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


def pack(folder: pathlib.Path, target: pathlib.Path) -> None:
    """The same files always give the same zip: no compression, no dates, a fixed order."""
    with zipfile.ZipFile(target, "w", zipfile.ZIP_STORED) as archive:
        for file in sorted(folder.rglob("*"), key=lambda file: file.relative_to(folder).as_posix()):
            name = file.relative_to(folder).as_posix()
            if file.is_file() and name not in NOT_PACKED and "__pycache__" not in file.parts:
                entry = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
                entry.create_system = 3
                archive.writestr(entry, file.read_bytes())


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


def page(index: list[dict]) -> str:
    rooms = "\n".join(
        f'<li><a href="{REPOSITORY}/tree/main/rooms/{room["slug"]}"><img src="{room["image"]}" alt="" loading="lazy" width="1200" height="675">'
        f'<strong>{html.escape(room["title"])}</strong></a><span>{room["category"]}, {room["difficulty"].lower()}, {room["points"]} points</span></li>'
        for room in index)
    return (pathlib.Path(__file__).parent / "page.html").read_text(encoding="utf-8").replace("{count}", str(len(index))) \
        .replace("{repository}", REPOSITORY).replace("{rooms}", rooms)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", help="the address of the published index.json")
    live = parser.parse_args().live
    before = published(live) if live else {}

    shutil.rmtree(SITE, ignore_errors=True)
    SITE.mkdir()
    index, wrong = [], []
    for folder in sorted(folder for folder in ROOMS.iterdir() if folder.is_dir()):
        try:
            room = json.loads((folder / "room.json").read_text(encoding="utf-8"))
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
    (SITE / "index.html").write_text(page(index), encoding="utf-8", newline="\n")
    print(f"{len(index)} rooms in {SITE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
