"""Picture Perfect: a prize-winning photo tells more than it shows (EXIF: place, date, and the uncut thumbnail)."""
import io
import secrets
from datetime import date, timedelta

import piexif
from flask import Response, render_template
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from kit import Room

PLACES = [("Aldra marsh reserve", 52.4183, 4.8127), ("Port Sorrel zoo", 51.9282, 4.4490), ("Heronsgate bird park", 50.9871, 5.9402),
          ("Lake Miren reserve", 53.0714, 6.2219), ("Castle Ruhl aviary", 51.3069, 7.0085), ("Windmere city zoo", 52.0910, 5.6613)]
KEEPERS = ["Doris", "Pim", "Frederik", "Olga", "Hugo", "Marit"]
place = secrets.choice([p for p in PLACES if "reserve" not in p[0]])
day = date(2026, 1, 8) + timedelta(days=secrets.randbelow(45))  # the contest asks for a photo from May
aviary, keeper = 10 + secrets.randbelow(80), secrets.choice(KEEPERS)


def scene() -> Image.Image:
    """A heron at the water, 1600 x 900, with the sign the photographer cut off on the right."""
    picture = Image.new("RGB", (1600, 900))
    draw = ImageDraw.Draw(picture)
    for y in range(900):
        t = y / 560 if y < 560 else (y - 560) / 340
        a, b = (((246, 190, 140), (250, 226, 190)) if y < 560 else ((205, 178, 158), (92, 118, 128)))
        draw.line((0, y, 1600, y), fill=tuple(int(p + (q - p) * t) for p, q in zip(a, b)))
    draw.ellipse((330, 300, 470, 440), fill=(255, 240, 214))
    for base, colour, height in ((560, (170, 150, 150), 120), (562, (120, 124, 130), 70)):
        points, x = [(0, base)], 0
        while x < 1700:
            points.append((x, base - 20 - secrets.randbelow(height)))
            x += 90 + secrets.randbelow(110)
        draw.polygon([*points, (1700, base)], fill=colour)
    picture = picture.filter(ImageFilter.GaussianBlur(5))
    draw = ImageDraw.Draw(picture)
    for _ in range(150):  # reeds
        x, top = secrets.randbelow(1040), 560 + secrets.randbelow(160)
        draw.line((x, 900, x + secrets.randbelow(40) - 20, top), fill=(58, 66, 54), width=4)
    ink = (52, 60, 72)
    draw.line((690, 640, 684, 850), fill=ink, width=9)
    draw.line((730, 640, 736, 850), fill=ink, width=9)
    draw.ellipse((590, 480, 830, 660), fill=(104, 118, 134))
    draw.polygon([(560, 640), (640, 520), (800, 560), (720, 660)], fill=(78, 90, 106))
    draw.line([(800, 540), (850, 470), (806, 400), (840, 320)], fill=(214, 214, 210), width=34, joint="curve")
    draw.ellipse((800, 270, 886, 340), fill=(222, 222, 218))
    draw.polygon([(872, 290), (1010, 316), (872, 324)], fill=(224, 158, 62))
    draw.line((790, 268, 850, 286), fill=ink, width=10)
    draw.ellipse((848, 292, 862, 306), fill=(20, 20, 20))
    for x in range(1120, 1600, 34):  # the fence, and the sign on it
        draw.line((x, 0, x, 900), fill=(74, 82, 80), width=6)
    draw.rectangle((1150, 250, 1580, 560), fill=(28, 94, 66), outline=(240, 236, 220), width=10)
    draw.text((1365, 345), f"AVIARY {aviary}", fill=(250, 246, 232), font=ImageFont.load_default(82), anchor="mm")
    draw.text((1365, 460), f"keeper: {keeper}", fill=(250, 246, 232), font=ImageFont.load_default(58), anchor="mm")
    return picture


def degrees(value: float) -> tuple:
    minutes = (value % 1) * 60
    return (int(value), 1), (int(minutes), 1), (round(minutes % 1 * 60 * 100), 100)


def jpeg(picture: Image.Image, quality: int, **more) -> bytes:
    out = io.BytesIO()
    picture.save(out, "JPEG", quality=quality, **more)
    return out.getvalue()


full = scene()
when = f"{day:%Y:%m:%d} {8 + secrets.randbelow(3):02}:{secrets.randbelow(60):02}:{secrets.randbelow(60):02}".encode()
north, east = (value + (secrets.randbelow(9) - 4) / 10000 for value in place[1:])
PHOTO = jpeg(full.crop((0, 0, 1090, 900)), 88, exif=piexif.dump({
    "0th": {piexif.ImageIFD.Make: b"Lumora", piexif.ImageIFD.Model: b"Field 7", piexif.ImageIFD.Software: b"QuickCrop 2.1",
            piexif.ImageIFD.Artist: b"B. Lindqvist", piexif.ImageIFD.ImageDescription: b"A wild moment"},
    "Exif": {piexif.ExifIFD.DateTimeOriginal: when, piexif.ExifIFD.FocalLength: (85, 1), piexif.ExifIFD.ISOSpeedRatings: 200},
    "GPS": {piexif.GPSIFD.GPSLatitudeRef: b"N", piexif.GPSIFD.GPSLatitude: degrees(north), piexif.GPSIFD.GPSLongitudeRef: b"E", piexif.GPSIFD.GPSLongitude: degrees(east)},
    "1st": {piexif.ImageIFD.Compression: 6}, "thumbnail": jpeg(full.resize((480, 270)), 80)}))

room = Room("Picture Perfect", taken=("Where and when", "Where and on which day was the photo really taken?"),
            cut=("The part that was cut off", "What stood next to the bird?"))
room.answers({"taken": [place[0].lower(), day.isoformat()], "cut": [str(aviary), keeper.lower()]})


@room.app.get("/")
def contest():
    return render_template("index.html", places=PLACES)


@room.app.get("/entry-17.jpg")
def entry():
    return Response(PHOTO, mimetype="image/jpeg")


room.run()
