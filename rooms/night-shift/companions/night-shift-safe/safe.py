"""The document safe. It listens on an unusual port and trusts the network around it."""
import os

from flask import Flask

app = Flask(__name__)
FLAG = os.environ.get("PWNLABS_FLAG_SAFE", "pwnlabs{local_safe}")


@app.get("/")
def home():
    return f"DOCUMENT SAFE\nContents: the board's travel plans, and one sealed note.\nThe note reads: {FLAG}\n", 200, {"Content-Type": "text/plain"}


app.run(host="0.0.0.0", port=9099)
