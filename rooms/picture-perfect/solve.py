"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>

Place and day come from the EXIF data. A person would just look at the thumbnail; this script draws every
possible sign and takes the one that looks most like it."""
import io
import re
import struct
import sys
import time

import requests
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

url = sys.argv[1]
photo = requests.get(url + "/entry-17.jpg", timeout=10).content
base = photo.index(b"Exif\0\0") + 6  # piexif writes big-endian TIFF


def table(at):
    count = struct.unpack(">H", photo[base + at:base + at + 2])[0]
    entries = {}
    for i in range(count):
        tag, kind, size, value = struct.unpack(">HHII", photo[base + at + 2 + i * 12:base + at + 14 + i * 12])
        entries[tag] = (size, value)
    return entries, struct.unpack(">I", photo[base + at + 2 + count * 12:base + at + 6 + count * 12])[0]


def angle(at):
    n = struct.unpack(">6I", photo[base + at:base + at + 24])
    return n[0] / n[1] + n[2] / n[3] / 60 + n[4] / n[5] / 3600


main, second = table(8)
gps, taken = table(main[0x8825][1])[0], table(main[0x8769][1])[0][0x9003]
here = angle(gps[2][1]), angle(gps[4][1])
day = photo[base + taken[1]:base + taken[1] + 10].decode().replace(":", "-")
rows = re.findall(r"<th scope=\"row\">([^<]+)</th><td>([\d.]+) N, ([\d.]+) E", requests.get(url, timeout=10).text)
place = min(rows, key=lambda r: abs(float(r[1]) - here[0]) + abs(float(r[2]) - here[1]))[0]
print(requests.post(url + "/api/answer", json={"key": "taken", "answers": [place, day]}, timeout=10).json())

small = table(second)[0]
start, size = small[0x0201][1], small[0x0202][1]
sign = Image.open(io.BytesIO(photo[base + start:base + start + size])).convert("L").crop((345, 75, 474, 168))


def difference(line, text, font):
    """How far the sign is from one with this text, looking only at that line."""
    drawn = Image.new("L", (1600, 900), 80)
    ImageDraw.Draw(drawn).text((1365, line), text, fill=245, font=ImageFont.load_default(font), anchor="mm")
    box = (348, (line - 45) * 3 // 10, 471, (line + 45) * 3 // 10)
    seen = sign.crop(tuple(v - (345, 75)[i % 2] for i, v in enumerate(box)))
    return ImageStat.Stat(ImageChops.difference(drawn.resize((480, 270)).crop(box), seen)).sum2[0]


number = min(range(10, 90), key=lambda n: difference(345, f"AVIARY {n}", 82))
keeper = min(("Doris", "Pim", "Frederik", "Olga", "Hugo", "Marit"), key=lambda k: difference(460, f"keeper: {k}", 58))
time.sleep(5.2)
print(number, keeper, requests.post(url + "/api/answer", json={"key": "cut", "answers": [str(number), keeper]}, timeout=10).json())
