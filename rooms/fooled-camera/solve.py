"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import json
import re
import sys

import requests

url = sys.argv[1]
page = requests.get(url, timeout=10).text
fox = json.loads(re.search(r"const fox = (\[[\d, ]+\])", page)[1])
step = int(re.search(r"Change no pixel by more than (\d+)", page)[1])
model = requests.get(url + "/model.json", timeout=10).json()
hen, was = (model["weights"][model["classes"].index(name)] for name in ("hen", "fox"))
gain = [h - f for h, f in zip(hen, was)]  # above zero: a brighter pixel here looks more like a hen


def look(pixels):
    return requests.post(url + "/api/look", json={"pixels": pixels}, timeout=10).json()


# A few pixels, a lot: always the one that helps most.
picture = list(fox)
for i in sorted(range(256), key=lambda i: -max(gain[i] * (255 - fox[i]), -gain[i] * fox[i])):
    picture[i] = 255 if gain[i] > 0 else 0
    if (answer := look(picture))["open"]:
        print(answer)
        break

# All pixels, a little.
print(look([max(0, min(255, v + (step if g > 0 else -step))) for v, g in zip(fox, gain)]))
