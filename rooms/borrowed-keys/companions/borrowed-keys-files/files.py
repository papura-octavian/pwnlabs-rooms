"""An internal file share. It has no password because "only our own machines can reach it". It holds a note
in which an administrator admits reusing one password everywhere. All invented."""
import os

from flask import Flask

app = Flask(__name__)
# The admin's reused password. The vault next door takes the same one.
PASSWORD = os.environ.get("SHARED_PASSWORD", "autumn-harbor-2019")
FLAG = os.environ.get("PWNLABS_FLAG_NOTE", "pwnlabs{local_note}")


@app.get("/")
def home():
    return ("<h1>team share (no login)</h1><ul>"
            "<li><a href='/notes/todo.txt'>todo.txt</a></li>"
            "<li><a href='/notes/passwords.txt'>passwords.txt</a></li></ul>")


@app.get("/notes/todo.txt")
def todo():
    return "Fix the leaking tap in the server room. Buy coffee.\n", 200, {"Content-Type": "text/plain"}


@app.get("/notes/passwords.txt")
def passwords():
    return (f"I can never remember passwords, so I use the same one for everything: {PASSWORD}\n"
            "It opens the vault server, my mail, the coffee machine. Do not tell anyone. -- R.\n"
            f"PS the alarm code nobody is supposed to know: {FLAG}\n"), 200, {"Content-Type": "text/plain"}


app.run(host="0.0.0.0", port=8080)
