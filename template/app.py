"""Old Invoices: the example room. The page shows any invoice you ask for by number."""
import os

from flask import Flask, abort, redirect, render_template

# Read the flag once and take it out of the environment, so it cannot be found there.
# The second value is used when you run the file on your own computer.
FLAG = os.environ.pop("PWNLABS_FLAG_INVOICE", "pwnlabs{local_test}")

INVOICES = {
    1: {"client": "The owner", "item": "Neon sign for the shop window", "note": FLAG},
    1042: {"client": "You", "item": "200 business cards", "note": "Paid in cash"},
}

app = Flask(__name__)


@app.get("/")
def home():
    return redirect("/invoices/1042")


@app.get("/invoices/<int:number>")
def invoice(number):
    # The mistake: nobody checks whose invoice this is.
    if number not in INVOICES:
        abort(404)
    return render_template("invoice.html", number=number, invoice=INVOICES[number])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
