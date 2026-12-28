"""Signal Lost: a retro chat relay that still runs UnrealIRCd 3.2.8.1, a version with a remote backdoor.
It answers just enough of the IRC handshake for a client (and the real exploit) to finish registering, then
a line that begins with the backdoor token runs a shell command, as the classic exploit expects. The command
runs as the unprivileged chat user; a SUID gawk then reads the root-only flag."""
import os
import pathlib
import pwd
import socketserver
import subprocess
import threading

from flask import render_template

from kit import Room, flag

IRC_PORT = 6667
HOST = "irc.retrochat.local"
# The real UnrealIRCd 3.2.8.1 backdoor is triggered by a line that starts with these two bytes.
TRIGGER = b"AB;"
IRCD = pwd.getpwnam("ircd")

room = Room("Signal Lost", relay=("On the relay", "Get a shell through the old chat server."),
            root=("Relay operator", "Become root on the relay."))


def as_ircd() -> None:
    """Run in the child, after fork and before exec: drop that one process to the chat user."""
    os.setgroups([IRCD.pw_gid])
    os.setgid(IRCD.pw_gid)
    os.setuid(IRCD.pw_uid)


def setup_machine() -> None:
    ircd_home = pathlib.Path("/tmp/ircd")
    ircd_home.mkdir(exist_ok=True)
    (ircd_home / "relay.txt").write_text(f"RetroChat relay node.\n\nService account: ircd\n\nShift token: {flag('relay')}\n")
    subprocess.run(["chown", "-R", "ircd:ircd", str(ircd_home)], check=True)

    root_home = pathlib.Path("/tmp/roothome")
    root_home.mkdir(exist_ok=True)
    root_home.chmod(0o700)
    master = root_home / "root.txt"
    master.write_text(f"RetroChat operator key.\n\n{flag('root')}\n")
    master.chmod(0o600)


class Relay(socketserver.StreamRequestHandler):
    timeout = 300

    def send(self, text: str) -> None:
        self.request.sendall(text.encode())

    def handle(self) -> None:
        # Name the version, so nmap -sV and the student can identify it.
        # First line matches nmap's UnrealIRCd fingerprint exactly, so `nmap -sV` identifies it at once
        # instead of probing for minutes. The second line carries the version for `nc` and Metasploit's check.
        self.send(f":{HOST} NOTICE AUTH :*** Looking up your hostname...\r\n")
        self.send(f":{HOST} NOTICE AUTH :*** RetroChat relay running UnrealIRCd 3.2.8.1 (Unreal3.2.8.1)\r\n")
        nick = "guest"
        try:
            for raw in self.rfile:
                if raw.startswith(TRIGGER):
                    # The backdoor runs the rest of the line in a shell, as the chat user (as_ircd runs only
                    # in the spawned child). This is what the exploit module sends after it registers, so its
                    # reverse shell connects back to the attacker.
                    command = raw[len(TRIGGER):].decode("utf-8", "replace").strip()
                    subprocess.Popen(["/bin/sh", "-c", command], preexec_fn=as_ircd)
                    return
                line = raw.decode("utf-8", "replace").strip()
                word = line.upper()
                if word.startswith("NICK"):
                    nick = (line.split() + ["guest"])[1]
                elif word.startswith("USER"):
                    # Minimal welcome, so a client (and the exploit) treats registration as done and goes on.
                    for code, text in ((1, f"Welcome to RetroChat {nick}"), (2, f"Your host is {HOST}"),
                                       (3, "This server was created long ago"), (4, f"{HOST} Unreal3.2.8.1")):
                        self.send(f":{HOST} {code:03d} {nick} :{text}\r\n")
                    self.send(f":{HOST} 376 {nick} :End of /MOTD command.\r\n")
                elif word.startswith("VERSION"):
                    self.send(f":{HOST} 351 {nick} Unreal3.2.8.1. {HOST} :RetroChat relay\r\n")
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
    server = RelayServer(("0.0.0.0", IRC_PORT), Relay)
    threading.Thread(target=server.serve_forever, daemon=True).start()
room.run(80)
