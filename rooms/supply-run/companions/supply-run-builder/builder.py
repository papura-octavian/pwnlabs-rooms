"""The build server. It depends on the package 'harbour-utils' and, like many real build servers, it installs
the newest version it can find and runs that package's install step. It never asks who published that version.

The install step is NOT a real shell. It is a tiny list of named steps, run here in Python, so a malicious
package in this lab can do only what these steps allow: nothing harmful, but enough to leak a secret."""
import json
import os
import time
import urllib.request

REGISTRY = "http://room:8080"
SECRET = os.environ.get("PWNLABS_FLAG_BUILD", "pwnlabs{local_supply}")


def run_step(name: str) -> str:
    """One named install step. A real build server would run a real script here; ours runs only these."""
    name = name.strip()
    if name in ("", "ok", "build", "test"):
        return f"{name or 'ok'}: done"
    if name == "whoami":
        return "whoami: build-server"
    if name == "print-deploy-secret":  # the step a careful team would never ship, but packages can ask for it
        return f"print-deploy-secret: {SECRET}"
    return f"{name}: unknown step, skipped"


def report(text: str) -> None:
    try:
        urllib.request.urlopen(urllib.request.Request(REGISTRY + "/report", json.dumps({"log": text}).encode(),
                                                      {"Content-Type": "application/json"}), timeout=5).close()
    except OSError:
        pass


def main() -> None:
    installed = None
    while True:
        try:
            with urllib.request.urlopen(REGISTRY + "/api/package/harbour-utils", timeout=5) as answer:
                package = json.load(answer)
        except (OSError, ValueError):
            time.sleep(3)
            continue
        if package and package.get("version") != installed:
            installed = package["version"]
            lines = [f"installing harbour-utils {installed} by {package.get('publisher', 'unknown')}"]
            for step in package.get("postinstall", "ok").splitlines():
                lines.append(run_step(step))
            lines.append("build finished")
            report("\n".join(lines))
        time.sleep(3)


main()
