"""Jump Box relay: the network-facing server. It runs the UnrealIRCd 3.2.8.1 backdoor (a Metasploit foothold)
as the chat user, and SSH for the 'relay' user. A hand-over note the foothold can read gives the relay's SSH
password and points at the vault. The relay password is reused as the vault's root password."""
import crypt
import os
import pathlib
import pwd
import re
import socketserver
import subprocess
import threading

from flask import render_template

from kit import Room, flag

# The admin's reused password: the relay's SSH password here, and the vault's root password on the other
# machine. Fixed (not a flag), revealed in the hand-over note once the foothold is in.
SHARED_PASSWORD = "orion-relay-2019"
IRC_PORT, HOST = 6667, "irc.orros.local"
TRIGGER = b"AB;"
IRCD = pwd.getpwnam("ircd")

room = Room("Jump Box",
            relay=("On the relay", "Get a shell on the relay and read the hand-over note."),
            vault=("Reaching the vault", "Reach and log in to the vault through the relay."),
            root=("Opening the vault", "Become root on the vault."))


def as_ircd() -> None:
    os.setgroups([IRCD.pw_gid]); os.setgid(IRCD.pw_gid); os.setuid(IRCD.pw_uid)


def setup_machine() -> None:
    shadow = pathlib.Path("/tmp/shadow")
    hashed = crypt.crypt(SHARED_PASSWORD, crypt.mksalt(crypt.METHOD_SHA512))
    shadow.write_text(re.sub(r"^relay:[^:]*:", f"relay:{hashed}:",
                             pathlib.Path("/etc/shadow.tmpl").read_text(), flags=re.M))
    shadow.chmod(0o600)

    relay_home = pathlib.Path("/tmp/relay"); relay_home.mkdir(exist_ok=True)
    subprocess.run(["chown", "relay:relay", str(relay_home)], check=True)

    ircd_home = pathlib.Path("/tmp/ircd"); ircd_home.mkdir(exist_ok=True)
    # The foothold (chat user) can read this note.
    (ircd_home / "handover.txt").write_text(
        "RELAY HAND-OVER NOTES\n=====================\n\n"
        f"Foothold marker: {flag('relay')}\n\n"
        f"SSH to this relay as 'relay', password: {SHARED_PASSWORD}\n\n"
        "The vault server ('vault') is only reachable from this relay. Its admin account is weak; I keep\n"
        "meaning to fix it. And yes, I reuse the same password everywhere, root included. Do not tell anyone.\n")
    subprocess.run(["chown", "-R", "ircd:ircd", str(ircd_home)], check=True)


class Relay(socketserver.StreamRequestHandler):
    timeout = 300

    def send(self, text: str) -> None:
        self.request.sendall(text.encode())

    def handle(self) -> None:
        # First line matches nmap's UnrealIRCd fingerprint exactly (fast -sV); the second carries the version.
        self.send(f":{HOST} NOTICE AUTH :*** Looking up your hostname...\r\n")
        self.send(f":{HOST} NOTICE AUTH :*** Orros relay running UnrealIRCd 3.2.8.1 (Unreal3.2.8.1)\r\n")
        nick = "guest"
        try:
            for raw in self.rfile:
                if raw.startswith(TRIGGER):
                    command = raw[len(TRIGGER):].decode("utf-8", "replace").strip()
                    subprocess.Popen(["/bin/sh", "-c", command], preexec_fn=as_ircd)
                    return
                line = raw.decode("utf-8", "replace").strip(); word = line.upper()
                if word.startswith("NICK"):
                    nick = (line.split() + ["guest"])[1]
                elif word.startswith("USER"):
                    for code, text in ((1, f"Welcome {nick}"), (2, f"Your host is {HOST}"),
                                       (3, "created long ago"), (4, f"{HOST} Unreal3.2.8.1")):
                        self.send(f":{HOST} {code:03d} {nick} :{text}\r\n")
                    self.send(f":{HOST} 376 {nick} :End of /MOTD command.\r\n")
                elif word.startswith("VERSION"):
                    self.send(f":{HOST} 351 {nick} Unreal3.2.8.1. {HOST} :relay\r\n")
                elif word.startswith("PING"):
                    self.send(f":{HOST} PONG {HOST} :{line[5:]}\r\n")
        except (OSError, ValueError):
            pass


class RelayServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = daemon_threads = True


@room.app.get("/")
def home():
    return render_template("index.html")


if os.getuid() == 0:
    setup_machine()
    subprocess.Popen(["/usr/sbin/sshd", "-D", "-e", "-o", "PidFile=/tmp/sshd.pid"], stderr=subprocess.DEVNULL)
    threading.Thread(target=RelayServer(("0.0.0.0", IRC_PORT), Relay).serve_forever, daemon=True).start()
room.run(80)
