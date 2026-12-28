"""The vault server. Importing kit strips the flag environment and hands the values back safely. The admin
account has a weak password (hydra finds it through the relay tunnel); root reuses the relay's password."""
import crypt
import os
import pathlib
import re
import secrets
import subprocess

from kit import flag  # noqa: E402  (importing kit removes the flag env vars first)

# Same list the other machines use: near the top of rockyou, so hydra through the tunnel is quick.
PASSWORDS = ["sunshine", "princess", "butterfly", "chocolate", "football", "superman", "babygirl",
             "jennifer", "michelle", "jordan", "monkey", "soccer", "bubbles", "flower", "purple"]
ADMIN_PASSWORD = secrets.choice(PASSWORDS)
# Reused from the relay (see the relay's hand-over note). Must match SHARED_PASSWORD there.
ROOT_PASSWORD = "orion-relay-2019"


def set_password(user: str, password: str, template: str) -> str:
    hashed = crypt.crypt(password, crypt.mksalt(crypt.METHOD_SHA512))
    return re.sub(rf"^{user}:[^:]*:", f"{user}:{hashed}:", template, flags=re.M)


def main() -> None:
    template = pathlib.Path("/etc/shadow.tmpl").read_text()
    template = set_password("admin", ADMIN_PASSWORD, template)
    template = set_password("root", ROOT_PASSWORD, template)
    shadow = pathlib.Path("/tmp/shadow")
    shadow.write_text(template)
    shadow.chmod(0o600)

    admin_home = pathlib.Path("/tmp/admin")
    admin_home.mkdir(exist_ok=True)
    (admin_home / "user.txt").write_text(f"Orros vault, admin desk.\n\n{flag('vault')}\n")
    subprocess.run(["chown", "-R", "admin:admin", str(admin_home)], check=True)

    root_home = pathlib.Path("/tmp/roothome")
    root_home.mkdir(exist_ok=True)
    root_home.chmod(0o700)
    (root_home / "root.txt").write_text(f"Orros vault master.\n\n{flag('root')}\n")
    (root_home / "root.txt").chmod(0o600)

    # Foreground sshd keeps the companion alive.
    os.execv("/usr/sbin/sshd", ["/usr/sbin/sshd", "-D", "-e", "-o", "PidFile=/tmp/sshd.pid"])


main()
