"""Open House: three services on one machine. The website is what everybody knows about, the file server lets
guests in, and the console of the catalogue was put on a high port, where a quick scan does not look."""
import logging
import pathlib
import secrets
import socketserver
import threading

from flask import render_template
from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import ThreadedFTPServer

from kit import Room, flag

FTP_PORT, FILES_PORT, CONSOLE_PORT = 21, 50021, 47110
SHELF = pathlib.Path("/tmp/shelf")
WORD = f"{secrets.choice(('amber', 'copper', 'silver', 'velvet', 'paper', 'candle'))}-" \
       f"{secrets.choice(('owl', 'fox', 'heron', 'badger', 'otter', 'raven'))}-{secrets.randbelow(90) + 10}"

room = Room("Open House", shelf=("The open shelf", "Read what the machine gives to every guest."),
            door=("The door nobody checks", "Find the console of the catalogue and open it."))

FILES = {
    "README.txt": "Lantern Library, shelf for guests.\n\nThis server sends its files over port 50021, so leave that port open.\n"
                  "It is a part of this service and there is nothing else behind it.\n",
    "opening-hours.txt": "Monday to Friday   9:00 - 18:00\nSaturday          10:00 - 14:00\nSunday            closed\n",
    "for-the-staff/moving-day.txt":
        "Hello all,\n\nthe catalogue console is no longer on its old port. People kept finding it.\n"
        "It now listens on a high port that nobody looks at, so we did not give it a password,\nonly a word to say at the door:\n\n"
        f"    {WORD}\n\nPlease do not put this note where guests can read it.\n\n"
        f"Shelf mark of this note: {flag('shelf')}\n",
}


@room.app.get("/")
def home():
    return render_template("index.html")


class Shelf(FTPHandler):
    # A banner nmap recognises at once, so `nmap -sV` is instant instead of trying every probe.
    banner = "(vsFTPd 3.0.3)"
    passive_ports = [FILES_PORT]

    def on_file_sent(self, file):
        if file.endswith("moving-day.txt"):
            room.give("shelf")


def serve_files() -> None:
    for name, text in FILES.items():
        (SHELF / name).parent.mkdir(parents=True, exist_ok=True)
        (SHELF / name).write_text(text)
    guests = DummyAuthorizer()
    guests.add_anonymous(str(SHELF))
    Shelf.authorizer = guests
    logging.basicConfig(level=logging.WARNING)
    ThreadedFTPServer(("0.0.0.0", FTP_PORT), Shelf).serve_forever()


class Console(socketserver.StreamRequestHandler):
    timeout = 300

    def say(self, text: str) -> None:
        self.wfile.write(text.encode())

    def handle(self) -> None:
        try:
            self.say("LANTERN CATALOGUE CONSOLE\nSay the word: ")
            for _ in range(5):
                line = self.rfile.readline(200)
                if not line:
                    return
                if line.decode("utf-8", "replace").strip().lower() == WORD:
                    self.say(f"\nWelcome back. 48 211 books, 3 of them missing since 1987.\nMaintenance code: {room.give('door')}\n")
                    return
                self.say("That is not the word.\nSay the word: ")
            self.say("\nCome back when you know it.\n")
        except OSError:
            pass  # they hung up


class ConsoleServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = daemon_threads = True


threading.Thread(target=serve_files, daemon=True).start()
threading.Thread(target=ConsoleServer(("0.0.0.0", CONSOLE_PORT), Console).serve_forever, daemon=True).start()
room.run(80)
