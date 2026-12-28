"""Night Deposit: a small firm's file server. An open SMB share leaks a password hash; cracking it gives the
SSH password of the office user. A root job then runs a writable script every minute, which hands over root."""
import crypt
import os
import pathlib
import re
import secrets
import subprocess
import threading
import time

from flask import render_template

from kit import Room, flag

# Ordinary words, each near the top of rockyou.txt, so john cracks the hash in seconds.
PASSWORDS = ["sunshine", "princess", "butterfly", "chocolate", "football", "superman", "babygirl",
             "jennifer", "michelle", "jordan", "monkey", "soccer", "bubbles", "flower", "purple"]
PASSWORD = secrets.choice(PASSWORDS)
COLLECTOR = pathlib.Path("/tmp/collector/run.sh")

room = Room("Night Deposit", office=("Into the office", "Log in to the server as the office user."),
            root=("After hours", "Become root through the nightly job."))


def setup_machine() -> str:
    hashed = crypt.crypt(PASSWORD, crypt.mksalt(crypt.METHOD_SHA512))

    # 1) The office user's password, in the shadow file (a symlink into /tmp).
    shadow = pathlib.Path("/tmp/shadow")
    shadow.write_text(re.sub(r"^deploy:[^:]*:", f"deploy:{hashed}:",
                             pathlib.Path("/etc/shadow.tmpl").read_text(), flags=re.M))
    shadow.chmod(0o600)

    # 2) The office user's home and flag.
    home = pathlib.Path("/tmp/deploy")
    home.mkdir(exist_ok=True)
    (home / "user.txt").write_text(f"Vale & Finch office account.\n\n{flag('office')}\n")
    subprocess.run(["chown", "-R", "deploy:deploy", str(home)], check=True)

    # 3) Root's home and flag.
    root_home = pathlib.Path("/tmp/roothome")
    root_home.mkdir(exist_ok=True)
    root_home.chmod(0o700)
    (root_home / "root.txt").write_text(f"Vale & Finch server master.\n\n{flag('root')}\n")
    (root_home / "root.txt").chmod(0o600)

    # 4) The SMB share: a backup that leaks the same hash the office user uses.
    share = pathlib.Path("/tmp/share/backup")
    share.mkdir(parents=True, exist_ok=True)
    (share.parent / "README.txt").write_text("Vale & Finch backup share. Nightly dump of the server accounts.\n"
                                             "Please do not leave this open to guests.\n")
    (share / "accounts.bak").write_text(f"# user database backup\ndeploy:{hashed}\n")
    return hashed


def start_smb() -> None:
    from impacket.smbserver import SimpleSMBServer
    smb = SimpleSMBServer(listenAddress="0.0.0.0", listenPort=445)
    smb.addShare("backup", "/tmp/share", "Vale & Finch backup")
    smb.setSMB2Support(True)
    smb.setSMBChallenge("")
    smb.start()


def collector_loop() -> None:
    # The nightly job: root runs the office user's script every minute. The empty default does nothing; the
    # office user rewrites it to run their own command as root. Errors in it never stop the loop.
    COLLECTOR.parent.mkdir(exist_ok=True)
    COLLECTOR.write_text("#!/bin/sh\n# Vale & Finch nightly collector. Runs as root.\n")
    subprocess.run(["chown", "-R", "deploy:deploy", str(COLLECTOR.parent)], check=True)
    COLLECTOR.chmod(0o775)
    while True:
        time.sleep(60)
        try:
            subprocess.run(["/bin/sh", str(COLLECTOR)], timeout=30)
        except Exception:  # noqa: BLE001
            pass


@room.app.get("/")
def home():
    return render_template("index.html")


if os.getuid() == 0:
    setup_machine()
    subprocess.Popen(["/usr/sbin/sshd", "-D", "-e", "-o", "PidFile=/tmp/sshd.pid"], stderr=subprocess.DEVNULL)
    threading.Thread(target=start_smb, daemon=True).start()
    threading.Thread(target=collector_loop, daemon=True).start()
room.run(80)
