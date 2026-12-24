"""The rules of the duel: two sides, rounds, points and the end."""
import json
import threading
import time
import urllib.request
from collections import deque

from visitors import visit

# The platform adds a line here when the teacher changes the session:
# "pause", "resume" or "add <seconds> <seconds until the lab stops>"; the seconds are below zero when time is taken away.
CLOCK_FILE = "/tmp/pwnlabs-clock"
SPARE_SECONDS = 90  # between the end of the duel and the end of the lab, to copy the last flag


class Side:
    """One player and the website they defend."""

    def __init__(self, name: str, host: str, flags: dict[str, str], code: str):
        self.name = name
        self.app_url = f"http://{host}:8000"
        self.runner_url = f"http://{host}:9000"
        self.flag_values = flags
        self.code = code
        self.points = 0
        self.flags: dict[str, str] = {}
        self.secret = ""
        self.robbed = False  # in this round
        self.problem: str | None = None  # gives the rival a point
        self.warning: str | None = None
        self.running = False
        self.output: list[str] = []
        self.requests: deque[dict] = deque(maxlen=60)  # what the rival sent to this website
        # Held during a deploy and a visit, so the code never changes while visitors use it.
        self.lock = threading.Lock()

    def call_runner(self, path: str, data: bytes | None = None) -> dict:
        with urllib.request.urlopen(urllib.request.Request(self.runner_url + path, data=data), timeout=5) as response:
            return json.load(response)

    def refresh_status(self) -> None:
        try:
            status = self.call_runner("/")
            self.running, self.output = bool(status["running"]), status["output"]
        except (OSError, ValueError, KeyError):
            self.running, self.output = False, ["The website's container does not answer."]

    def deploy(self, code: str) -> None:
        with self.lock:
            self.call_runner("/deploy", code.encode())
            self.code = code
            # Up to 6 seconds to start, or to crash, which shows in the output.
            give_up = time.time() + 6
            while time.time() < give_up:
                time.sleep(0.2)
                self.refresh_status()
                try:
                    urllib.request.urlopen(self.app_url + "/", timeout=1).close()
                    break
                except OSError:
                    if not self.running:
                        break
            # A deploy starts with an empty database, so new parcels are brought at once.
            self.bring_parcels()

    def bring_parcels(self) -> None:
        secret, self.problem, self.warning = visit(self.app_url)
        self.secret = secret or self.secret


class Duel:
    def __init__(self, sides: tuple[Side, Side], prepare: int, length: int, round_seconds: int, points_to_win: int):
        self.sides = sides
        self.prepare, self.length = prepare, length
        self.round_seconds, self.points_to_win = round_seconds, points_to_win
        self.phase = "starting"  # starting, prepare, fight, over
        self.phase_ends = 0.0  # on the clock of now()
        self.paused_at: float | None = None
        self.paused_for = 0.0
        self.lines_read = 0
        self.winner: Side | None = None
        self.events: deque[dict] = deque(maxlen=30)
        self.lock = threading.Lock()

    def rival_of(self, side: Side) -> Side:
        return self.sides[1] if side is self.sides[0] else self.sides[0]

    @property
    def paused(self) -> bool:
        return self.paused_at is not None

    def now(self) -> float:
        """The clock of the duel. It stands still during a pause."""
        paused_at = self.paused_at
        return (time.time() if paused_at is None else paused_at) - self.paused_for

    def pause(self) -> None:
        with self.lock:
            if self.paused_at is None:
                self.paused_at = time.time()

    def resume(self) -> None:
        with self.lock:
            if self.paused_at is not None:
                # In this order now() never jumps ahead for a thread that reads it in between.
                self.paused_for += time.time() - self.paused_at
                self.paused_at = None

    def add_time(self, seconds: int, lab_left: int) -> None:
        with self.lock:
            if self.phase == "over":
                return
            left = self.phase_ends - self.now() + (0 if self.phase == "fight" else self.length)
            fits = lab_left - SPARE_SECONDS - left
            # Less time: the duel gets shorter only when it would outlive the lab.
            extra = max(0, min(seconds, fits)) if seconds > 0 else max(-left, min(0, fits))
            if self.phase == "fight":
                self.phase_ends += extra
            else:
                self.length = max(0, self.length + extra)

    def follow_session(self) -> None:
        """Does what the platform wrote since the last time."""
        try:
            with open(CLOCK_FILE, encoding="utf-8") as file:
                lines = file.read().splitlines()
        except FileNotFoundError:
            return
        new, self.lines_read = lines[self.lines_read:], len(lines)
        for line in new:
            match line.split():
                case ["pause"]:
                    self.pause()
                case ["resume"]:
                    self.resume()
                case ["add", seconds, lab_left] if seconds.removeprefix("-").isdigit() and lab_left.isdigit():
                    self.add_time(int(seconds), int(lab_left))

    def give_point(self, side: Side, reason: str) -> None:
        with self.lock:
            if self.phase != "fight" or self.paused:
                return
            side.points += 1
            self.events.appendleft({"to": side.name, "reason": reason})
            if side.points >= self.points_to_win:
                self.finish()

    def rob(self, thief: Side, text: str) -> bool:
        """Counts a robbery if the text holds the current pickup code of the rival's website."""
        victim = self.rival_of(thief)
        with self.lock:
            if self.phase != "fight" or self.paused or not victim.secret or victim.secret not in text:
                return False
            first, victim.robbed = not victim.robbed, True
        if first:
            thief.flags["rob"] = thief.flag_values["rob"]
            self.give_point(thief, "stole a pickup code")
        return True

    def finish(self) -> None:  # called with the lock held
        self.phase = "over"
        one, two = self.sides
        if one.points != two.points:
            self.winner = one if one.points > two.points else two
            self.winner.flags["win"] = self.winner.flag_values["win"]

    def play(self) -> None:
        for side in self.sides:
            while True:
                try:
                    side.deploy(side.code)
                    break
                except OSError:
                    time.sleep(1)  # the container is still starting

        self.start_phase("prepare", self.prepare)
        self.wait_for_end()
        self.start_phase("fight", self.length)

        # Each website has its own rounds, so a slow one does not hold up the other.
        rounds = [threading.Thread(target=self.play_rounds, args=(side,), daemon=True) for side in self.sides]
        for thread in rounds:
            thread.start()
        self.wait_for_end()
        with self.lock:
            if self.phase == "fight":
                self.finish()

    def start_phase(self, phase: str, seconds: float) -> None:
        with self.lock:
            self.phase, self.phase_ends = phase, self.now() + seconds

    def wait_for_end(self) -> None:
        """Until the time of this phase is over or somebody has won."""
        while self.phase != "over" and self.now() < self.phase_ends:
            self.follow_session()
            time.sleep(0.2)

    def play_rounds(self, side: Side) -> None:
        start = self.now()
        number = 0
        while self.phase == "fight":
            side.robbed = False
            with side.lock:
                side.bring_parcels()
                side.refresh_status()
            if side.problem:
                self.give_point(self.rival_of(side), f"the website of {side.name} did not work")
            number += 1
            while self.phase == "fight" and self.now() < start + number * self.round_seconds:
                time.sleep(0.2)
