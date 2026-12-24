"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys
import time

import requests
from bs4 import BeautifulSoup

url = sys.argv[1]
MORSE = dict(zip((".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --..").split(),
                 "ABCDEFGHIJKLMNOPQRSTUVWXYZ"))


def card(key):
    return BeautifulSoup(requests.get(url, timeout=10).text, "html.parser").find(id="card-" + key).get_text().strip()


def answer(key, word):
    print(requests.post(url + "/api/answer", json={"key": key, "answers": [word]}, timeout=10).json())
    time.sleep(3.2)


def back(c, by):
    return chr((ord(c) - 65 - by) % 26 + 65) if c.isalpha() else c


first = next(t for by in range(26) if (t := "".join(back(c, by) for c in card("jar"))).startswith("MY DEAR"))
spice = re.search(r"STIR IN THE (\w+)", first)[1]
answer("jar", spice)

letters, second = 0, ""
for c in card("bowl"):
    second += back(c, ord(spice[letters % len(spice)]) - 65)
    letters += c.isalpha()
answer("bowl", re.search(r"PEEL THE (\w+)", second)[1])

third = " ".join("".join(chr(155 - ord(MORSE[c])) for c in word.split()) for word in card("oven").split("/"))
answer("oven", third.split()[-1])
