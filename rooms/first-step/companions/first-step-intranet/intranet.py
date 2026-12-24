"""The company's internal page. It trusts anybody who can reach it, because only staff machines can.
That is the whole point of the lab: a server in front of it can be tricked into reaching it."""
import os

from flask import Flask

app = Flask(__name__)
FLAG = os.environ.get("PWNLABS_FLAG_INTRANET", "pwnlabs{local_intranet}")


@app.get("/")
def home():
    return ("<h1>Sunset Post &mdash; staff intranet</h1>"
            "<p>Hello colleague. Only machines in the office can open this page, so there is nothing secret about the address.</p>"
            "<ul><li><a href='/holidays'>Who is on holiday</a></li><li><a href='/key'>Door code of the back office</a></li></ul>")


@app.get("/holidays")
def holidays():
    return "<p>Marianne is away until Friday. Please water the big plant.</p>"


@app.get("/key")
def key():
    return f"<p>The door code of the back office is <b>{FLAG}</b>. Do not write it on a postcard.</p>"


app.run(host="0.0.0.0", port=8080)
