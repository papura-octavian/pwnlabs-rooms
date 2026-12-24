"""The vault server. It is careful: it wants a password. The password is just the one the admin reused."""
import os

from flask import Flask, Response, request

app = Flask(__name__)
PASSWORD = os.environ.get("SHARED_PASSWORD", "autumn-harbor-2019")
FLAG = os.environ.get("PWNLABS_FLAG_VAULT", "pwnlabs{local_vault}")


@app.get("/")
def home():
    auth = request.authorization
    if auth is None or auth.password != PASSWORD:
        return Response("The vault is locked. Send the password (HTTP Basic auth).\n", 401,
                        {"WWW-Authenticate": 'Basic realm="vault"', "Content-Type": "text/plain"})
    return f"Vault open. The combination to the safe is {FLAG}\n", 200, {"Content-Type": "text/plain"}


app.run(host="0.0.0.0", port=8080)
