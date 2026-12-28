"""Spare Key: the access terminal of a self-storage building. A website names the night clerk; SSH on port 22
lets that clerk in with a weak password. A loose sudo rule then turns the clerk into root."""
import crypt
import os
import pathlib
import re
import secrets
import stat
import subprocess

from flask import render_template

from kit import Room, flag

# Ordinary words people pick when told to choose something memorable. Each one sits near the top of rockyou.txt,
# so hydra finds it in seconds. The lab picks one; the student does not know which.
PASSWORDS = ["sunshine", "princess", "butterfly", "chocolate", "football", "superman", "babygirl",
             "jennifer", "michelle", "jordan", "monkey", "soccer", "bubbles", "flower", "purple"]
PASSWORD = secrets.choice(PASSWORDS)

room = Room("Spare Key", access=("In the clerk's seat", "Log in as the night clerk over SSH."),
            root=("Keys to the building", "Turn the clerk's account into root."))


def setup_machine() -> None:
    """Runs once, as root, before the website starts: the password, the flags and the SSH server."""
    # The password hash goes straight into the shadow file (a symlink into /tmp); no PAM, which a read-only
    # root filesystem would not let write.
    shadow = pathlib.Path("/tmp/shadow")
    hashed = crypt.crypt(PASSWORD, crypt.mksalt(crypt.METHOD_SHA512))
    shadow.write_text(re.sub(r"^nightclerk:[^:]*:", f"nightclerk:{hashed}:",
                             pathlib.Path("/etc/shadow.tmpl").read_text(), flags=re.M))
    shadow.chmod(0o600)

    # The clerk's home and flag.
    clerk = pathlib.Path("/tmp/nightclerk")
    clerk.mkdir(exist_ok=True)
    note = clerk / "access.txt"
    note.write_text(f"Night shift hand-over.\n\nDoor codes are in the binder. The master key is in the office,\n"
                    f"which only the manager (root) can open.\n\nClerk badge: {flag('access')}\n")
    (clerk / "notes.txt").write_text("Remember to pick a better password than the others keep using.\n")
    subprocess.run(["chown", "-R", "nightclerk:nightclerk", str(clerk)], check=True)

    # Root's home and flag: 0600 and owned by root, so the clerk cannot read it without becoming root.
    root_home = pathlib.Path("/tmp/roothome")
    root_home.mkdir(exist_ok=True)
    root_home.chmod(0o700)
    master = root_home / "root.txt"
    master.write_text(f"Master key to Marlow Self-Storage.\n\n{flag('root')}\n")
    master.chmod(stat.S_IRUSR | stat.S_IWUSR)

    subprocess.Popen(["/usr/sbin/sshd", "-D", "-e", "-o", "PidFile=/tmp/sshd.pid"],
                     stderr=subprocess.DEVNULL)


@room.app.get("/")
def home():
    return render_template("index.html")


if os.getuid() == 0:
    setup_machine()
room.run(80)
