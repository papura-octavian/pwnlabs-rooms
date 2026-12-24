"""Grandma's Recipe: three recipe cards in classic codes. What one card says opens the next."""
import secrets

from flask import render_template

from kit import Room

SPICES = ["CINNAMON", "CARDAMOM", "NUTMEG", "ALLSPICE", "TARRAGON", "MARJORAM", "ROSEMARY", "FENNEL"]
FRUITS = ["QUINCE", "APRICOT", "MULBERRY", "CHERRY", "RHUBARB", "DAMSON", "MEDLAR"]
SECRETS = ["SAFFRON", "BUTTERMILK", "CHESTNUT", "ELDERFLOWER", "MOLASSES", "JUNIPER", "HAZELNUT", "VERMOUTH"]
MORSE = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (
    ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --..").split()))
A = ord("A")

spice, fruit, secret = (secrets.choice(words) for words in (SPICES, FRUITS, SECRETS))
turn = 3 + secrets.randbelow(20)


def caesar(text: str, by: int) -> str:
    return "".join(chr((ord(c) - A + by) % 26 + A) if c.isalpha() else c for c in text)


def vigenere(text: str, key: str) -> str:
    """Every letter is moved by the next letter of the key; spaces and dots do not use one up."""
    out, i = [], 0
    for c in text:
        if c.isalpha():
            c, i = caesar(c, ord(key[i % len(key)]) - A), i + 1
        out.append(c)
    return "".join(out)


def atbash(text: str) -> str:
    return "".join(chr(A + 25 - (ord(c) - A)) if c.isalpha() else c for c in text)


CARDS = {
    "jar": caesar(f"MY DEAR CHILD. FIRST WARM THE BUTTER AND STIR IN THE {spice}. WRITE THAT WORD ON THE JAR, YOU WILL NEED IT.", turn),
    "bowl": vigenere(f"PEEL THE {fruit} AND LET IT REST FOR AN HOUR. DO NOT TELL YOUR UNCLE. THE LAST CARD IS WRITTEN IN A MIRROR.", spice),
    "oven": " / ".join(" ".join(MORSE[c] for c in word) for word in atbash(f"THE SECRET IS {secret}").split()),
}
ANSWERS = {"jar": spice, "bowl": fruit, "oven": secret}
ORDER = list(CARDS)

room = Room("Grandma's Recipe", jar=("The jar", "Read the first card and name the spice."),
            bowl=("The bowl", "Read the second card and name the fruit."),
            oven=("The secret", "Read the last card and name what nobody was ever told."))
room.answers({key: [word.lower()] for key, word in ANSWERS.items()}, wait=3)


@room.app.get("/")
def kitchen():
    # A card stays in the box until the one before it was read. The server decides, not the page.
    shown = [key for i, key in enumerate(ORDER) if i == 0 or ORDER[i - 1] in room.found]
    return render_template("index.html", cards={key: CARDS[key] for key in shown}, morse=MORSE)


room.run()
