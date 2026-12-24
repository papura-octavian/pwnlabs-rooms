"""The nightly backup server. It only talks to the website, and only with the token the website keeps. The
token is stored in the website's database, so whoever reads that database can speak for the website."""
import os

from flask import Flask, request

app = Flask(__name__)
TOKEN = os.environ.get("BACKUP_TOKEN", "bkp-shared-token-42")
FLAG = os.environ.get("PWNLABS_FLAG_BACKUP", "pwnlabs{local_backup}")


@app.get("/latest")
def latest():
    if request.headers.get("X-Backup-Token") != TOKEN:
        return "Wrong or missing backup token.\n", 403, {"Content-Type": "text/plain"}
    return (f"backup 2026-12-23 03:00\naccounts: 412 rows\nmaster recovery phrase: {FLAG}\n"), 200, {"Content-Type": "text/plain"}


app.run(host="0.0.0.0", port=8080)
