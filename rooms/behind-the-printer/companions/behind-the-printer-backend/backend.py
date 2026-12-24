"""The back-office file server. It trusts every request, because the only machine that can reach it is
the printer. That trust is the point of the lab."""
import os

from flask import Flask

app = Flask(__name__)
FLAG = os.environ.get("PWNLABS_FLAG_BACKEND", "pwnlabs{local_backend}")


@app.get("/")
def home():
    return ("Back-office file server. For printers only.\n\n"
            "Files: payslips.pdf, suppliers.csv, door-codes.txt\n"
            "Open door-codes.txt at /files/door-codes.txt")


@app.get("/files/door-codes.txt")
def door_codes():
    return f"Front door: 4471\nServer room: {FLAG}\n", 200, {"Content-Type": "text/plain"}


app.run(host="0.0.0.0", port=8080)
