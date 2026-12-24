"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import sys

import requests

url = sys.argv[1]


def blocks(name):
    card = requests.post(url + "/api/card", json={"name": name}, timeout=10).json()["card"]
    return [card[i:i + 32] for i in range(0, len(card), 32)]


# "name=" + 11 letters fill block 0. With padding by hand not allowed (only plain characters), "editor" is
# followed by the rest of the card: editor&zine=glue&role=reader. The last role wins, so put that block
# where the text after "editor" is harmless: "role=" + "editor&zine=glue" + a last block that holds only "er".
start = blocks("a" * (48 - len("name=" + "&zine=glue&role=")))      # ...&role= ends exactly at a block border
middle = blocks("a" * 11 + "editor")                                 # block 1 is "editor&zine=glue"
tail = blocks("a" * (16 - 5 + 16 - len("&zine=glue&role=read") % 16))  # the last block is "er" and the padding
print(requests.post(url + "/api/enter", json={"card": "".join(start[:3] + middle[1:2] + tail[-1:])}, timeout=10).json())
