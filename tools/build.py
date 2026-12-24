"""Builds the images of rooms, with the names pwnlabs and tools/check.py expect.

    python tools/build.py                 every room
    python tools/build.py night-shift     only some

The base images (pwnlabs/room-base, pwnlabs/solver-base) come with pwnlabs: build them there first.
"""
import json
import pathlib
import re
import subprocess
import sys

ROOMS = pathlib.Path(__file__).parent.parent / "rooms"


def read(folder: pathlib.Path) -> dict:
    """The room.json of a room. Lines that begin with // are comments, as in the template."""
    return json.loads(re.sub(r"^\s*//.*$", "", (folder / "room.json").read_text(encoding="utf-8"), flags=re.M))


def build(name: str, folder: pathlib.Path) -> bool:
    print(f"Building pwnlabs/{name}:latest", flush=True)
    return subprocess.run(["docker", "build", "--quiet", "--tag", f"pwnlabs/{name}:latest", str(folder)], stdout=subprocess.DEVNULL).returncode == 0


if __name__ == "__main__":
    failed = []
    for slug in sys.argv[1:] or sorted(folder.name for folder in ROOMS.iterdir()):
        machines = sorted(file.parent for file in (ROOMS / slug).glob("companions/*/Dockerfile"))
        if not all([build(machine.name, machine) for machine in machines] + [build(slug, ROOMS / slug)]):
            failed.append(slug)
    sys.exit(f"Failed: {', '.join(failed)}" if failed else 0)
