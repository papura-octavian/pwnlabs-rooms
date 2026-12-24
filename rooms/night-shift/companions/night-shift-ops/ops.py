"""The night operations dashboard, inside the closed network. It lists the other machines, because inside
the network everybody is trusted. Reaching it at all is already a foothold."""
import os

from flask import Flask

app = Flask(__name__)
FLAG = os.environ.get("PWNLABS_FLAG_GATEWAY", "pwnlabs{local_gateway}")


@app.get("/")
def home():
    return (f"NIGHT OPS DASHBOARD (inside the wall)\n\nYou made it onto the inside. Welcome token: {FLAG}\n\n"
            "Machines on this network:\n"
            "  ops     :8080   this dashboard\n"
            "  backup  :8080   nightly copies\n"
            "  safe    :9099   the document safe (quiet port, do not scan it, it logs)\n"), 200, {"Content-Type": "text/plain"}


@app.get("/backup")
def backup():
    return "Last copy 03:00. Nothing to see.\n", 200, {"Content-Type": "text/plain"}


app.run(host="0.0.0.0", port=8080)
