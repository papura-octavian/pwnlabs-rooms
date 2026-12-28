"""Starts rooms with the limits of a real lab, runs their solve.py and looks for every flag.

    python tools/check.py                     every room that has a solve.py
    python tools/check.py ticket-1042 ...     only some
    python tools/check.py --open ticket-1042  leaves one running and prints its address
    python tools/check.py --model qwen3.5:4b seven-locks   with another AI model than the one in room.json
    python tools/check.py --measure [...]     also writes the memory a lab used into room.json ("usualMemoryMb")

Nothing here uses the platform: only Docker, the images of the rooms (tools/build.py) and pwnlabs/solver-base.
"""
import pathlib
import re
import secrets
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from build import read

ROOMS = pathlib.Path(__file__).parent.parent / "rooms"
LIMITS = ("--read-only --tmpfs /tmp:size=16m --memory 128m --memory-swap 128m --cpus 0.5 --pids-limit 100 "
          "--cap-drop ALL --sysctl net.ipv4.ip_forward=0").split()
CLOSED = ["--security-opt", "no-new-privileges"]
# For a machine with "needsRoot", the same rights as in DockerLabOrchestrator of pwnlabs.
ROOT = [f"--cap-add={right}" for right in ("CHOWN", "DAC_OVERRIDE", "FOWNER", "SETUID", "SETGID", "KILL", "SYS_CHROOT")]
AI_URL = "http://host.docker.internal:11434"
other_model = None  # set by --model


def docker(*args: str, check: bool = True, **options) -> str:
    done = subprocess.run(["docker", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", **options)
    if check and done.returncode:
        raise RuntimeError(done.stderr.strip()[-600:])
    return done.stdout + ("" if check else done.stderr)


class Copy:
    """One running copy of a room, with its companions and networks."""

    def __init__(self, slug: str, publish: bool = False):
        self.manifest = read(ROOMS / slug)
        self.name = f"roomcheck-{slug}-{secrets.token_hex(3)}"
        self.port, self.publish = self.manifest["containerPort"], publish
        self.flags = {f["key"]: f"pwnlabs{{{secrets.token_hex(16)}}}" for f in self.manifest["flags"]}
        if self.manifest.get("players", 1) == 2:
            self.flags = {f"p{n}_{key}": f"pwnlabs{{{secrets.token_hex(16)}}}" for n in (1, 2) for key in self.flags}
        self.containers: list[str] = []
        self.networks: list[str] = []

    def start(self) -> None:
        companions = self.manifest.get("companions", [])
        outside = self.publish or self.manifest.get("usesAi")
        self._network(self.name, internal=not outside)
        for companion in companions:
            self._network(f"{self.name}-{companion['name']}")

        def behind(name):
            return [c for c in companions if c.get("behind") == name]

        def create(container, image, network, alias, keys, front, extra=(), root=False):
            flags = [part for key in keys for part in ("-e", f"PWNLABS_FLAG_{key.upper()}={self.flags[key]}")]
            docker("create", "--name", container, "--network", network, "--network-alias", alias, *LIMITS, *(ROOT if root else CLOSED), *flags, *extra, image)
            self.containers.append(container)
            for following in behind(front):
                docker("network", "connect", "--alias", alias, f"{self.name}-{following['name']}", container)

        given = {key for c in companions for key in c.get("flags", [])}
        for c in companions:
            create(f"{self.name}-{c['name']}", c["image"], f"{self.name}-{c['name']}", c["name"], c.get("flags", []), c["name"],
                   ("-e", f"PWNLABS_COMPANION={c['name']}",
                    *(["--memory", f"{c['memoryMb']}m", "--memory-swap", f"{c['memoryMb']}m"] if "memoryMb" in c else [])), c.get("needsRoot", False))
        ai = ["-e", f"PWNLABS_AI_URL={AI_URL}", "-e", f"PWNLABS_AI_MODEL={other_model or self.manifest['aiModel']}"] if self.manifest.get("usesAi") else []
        extra = [*ai, *(["-p", f"127.0.0.1::{self.port}"] if self.publish else [])]
        if self.manifest.get("players", 1) == 2:
            extra += ["-e", "PREPARE_SECONDS=3"]
        create(self.name, f"pwnlabs/{self.manifest['slug']}:latest", self.name, "room", [k for k in self.flags if k not in given], None, extra, self.manifest.get("needsRoot", False))
        docker("start", *self.containers)

    def _network(self, name: str, internal: bool = True) -> None:
        docker("network", "create", *(["--internal"] if internal else []), name)
        self.networks.append(name)

    def wait_ready(self, seconds: int = 45) -> None:
        """Waits, on the room's own network, until the room answers on its port."""
        probe = ("import socket,sys,time\n"
                 "end=time.time()+float(sys.argv[2])\n"
                 "while time.time()<end:\n"
                 "    try:\n"
                 "        socket.create_connection(('room',int(sys.argv[1])),2).close(); sys.exit(0)\n"
                 "    except OSError: time.sleep(0.5)\n"
                 "sys.exit('the room never answered on port '+sys.argv[1])\n")
        done = subprocess.run(
            ["docker", "run", "--rm", "--network", self.name, "--entrypoint", "python", "pwnlabs/solver-base:latest",
             "-c", probe, str(self.port), str(seconds)], capture_output=True, text=True, timeout=seconds + 15)
        if done.returncode:
            raise RuntimeError(done.stderr.strip() or "the room did not start")

    def solve(self) -> str:
        self.wait_ready()
        script = (ROOMS / self.manifest["slug"] / "solve.py").read_bytes()
        done = subprocess.run(
            ["docker", "run", "--rm", "-i", "--network", self.name, "--entrypoint", "python", "pwnlabs/solver-base:latest",
             "-c", "import sys; sys.argv = ['solve.py', sys.argv[1]]; exec(compile(sys.stdin.buffer.read(), 'solve.py', 'exec'))",
             f"http://room:{self.port}"], input=script, capture_output=True, timeout=600)
        return (done.stdout + done.stderr).decode("utf-8", "replace")

    def logs(self) -> str:
        return "\n".join(f"[{c}]\n{docker('logs', '--tail', '15', c, check=False)}" for c in self.containers)

    def remove(self) -> None:
        if self.containers:
            docker("rm", "-f", *self.containers, check=False)
        for network in self.networks:
            docker("network", "rm", network, check=False)


GATEWAY_MB = 2  # the container in front of every lab, which is not started here
DOCKER_MB = 5  # what Docker itself keeps for every container, on top of what the container uses


class Meter(threading.Thread):
    """Notes the most memory each container of a copy used, once a second."""

    def __init__(self, copy: Copy):
        super().__init__(daemon=True)
        self.copy, self.most, self.stats = copy, {}, None

    def run(self) -> None:
        units = {"KiB": 1 / 1024, "MiB": 1, "GiB": 1024}
        # Left running, it prints new numbers every second; asked again and again, it would miss short peaks.
        self.stats = subprocess.Popen(["docker", "stats", "--format", "{{.Name}} {{.MemUsage}}", *self.copy.containers],
                                      stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
        for line in self.stats.stdout:
            if found := re.search(r"(roomcheck-\S+) ([\d.]+)(KiB|MiB|GiB)", line):
                name, size, unit = found.groups()
                self.most[name] = max(self.most.get(name, 0), float(size) * units[unit])

    def write(self) -> int:
        """Puts the result into room.json and leaves the rest of the file as it was."""
        self.stats.kill()
        total = round(sum(self.most.values())) + GATEWAY_MB + DOCKER_MB * (len(self.copy.containers) + 1)
        file = ROOMS / self.copy.manifest["slug"] / "room.json"
        text = file.read_bytes().decode("utf-8")
        text = re.sub(r'\r?\n  "usualMemoryMb": \d+,', "", text)
        file.write_bytes(re.sub(r'(\r?\n)(  "containerPort": \d+,)', rf'\1\2\1  "usualMemoryMb": {total},', text, count=1).encode("utf-8"))
        return total


def measure(slug: str) -> bool:
    copy = Copy(slug)
    try:
        copy.start()
        meter = Meter(copy)
        meter.start()
        if (ROOMS / slug / "solve.py").exists():
            copy.solve()
        time.sleep(10)
        print(f"{slug}: {meter.write()} MB", flush=True)
        return True
    except Exception as error:
        print(f"FAILED  {slug}: {error}", flush=True)
        return False
    finally:
        copy.remove()


def check(slug: str) -> bool:
    copy, started = Copy(slug), time.time()
    try:
        copy.start()
        output = copy.solve()
        missing = [key for key, value in copy.flags.items() if value not in output]
        if len(missing) == 1 and missing[0] in ("p1_win", "p2_win"):
            missing = []  # only one of two players can win a duel
        print(f"{'ok     ' if not missing else 'FAILED '} {slug} ({time.time() - started:.0f} s)", flush=True)
        if missing:
            print(f"  missing: {', '.join(missing)}\n{output[-1800:]}\n{copy.logs()[-1800:]}", flush=True)
        return not missing
    except Exception as error:
        print(f"FAILED  {slug}: {error}\n{copy.logs()[-1500:]}", flush=True)
        return False
    finally:
        copy.remove()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["--model"]:
        other_model = sys.argv[2]
        del sys.argv[1:3]
    if sys.argv[1:2] == ["--open"]:
        for slug in sys.argv[2:]:
            copy = Copy(slug, publish=True)
            copy.start()
            print(slug, "http://" + docker("port", copy.name, str(copy.port)).split()[0], copy.name)
        sys.exit()
    run = check
    if sys.argv[1:2] == ["--measure"]:
        run = measure
        del sys.argv[1]
    slugs = sys.argv[1:] or [f.parent.name for f in sorted(ROOMS.glob("*/room.json")) if run is measure or (f.parent / "solve.py").exists()]
    # Rooms with a model share one GPU, so run those a few at a time; the rest can go five at a time.
    def uses_ai(slug): return read(ROOMS / slug).get("usesAi")
    plain = [s for s in slugs if not uses_ai(s)]
    ai = [s for s in slugs if uses_ai(s)]
    results = []
    with ThreadPoolExecutor(5) as pool:
        results += list(pool.map(run, plain))
    with ThreadPoolExecutor(2) as pool:
        results += list(pool.map(run, ai))
    print(f"{sum(results)} of {len(results)} rooms {'measured' if run is measure else 'solved'}")
    sys.exit(0 if all(results) else 1)
