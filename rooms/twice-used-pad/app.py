"""Twice-Used Pad: two radio messages, encrypted with the same one-time pad. Used once it is perfect."""
import secrets

from flask import render_template

from kit import Room

PLACES = ["OLD FERRY", "GLASS MARKET", "NORTH TUNNEL", "RIVER MILL", "PAPER BRIDGE", "WINTER GARDEN"]
DAYS = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY"]
HOURS = ["FIVE", "SIX", "SEVEN", "EIGHT", "NINE", "TEN"]
NAMES = ["HERON", "MAGPIE", "KESTREL", "PLOVER", "SPARROW", "CORMORANT"]

place, day, hour, name = (secrets.choice(words) for words in (PLACES, DAYS, HOURS, NAMES))
# The weather report is sent every morning in the same words, so most of it can be guessed.
WEATHER = f"WEATHER REPORT FOR {secrets.choice(DAYS)}. WIND FROM THE NORTH, CLOUDS IN THE MORNING, RAIN IN THE EVENING. END OF REPORT."
ORDER = f"MEET {name} AT THE {place} ON {day} AT {hour}. BRING THE SECOND SUITCASE AND BURN THIS MESSAGE AFTER READING."
length = max(len(WEATHER), len(ORDER))
WEATHER, ORDER = WEATHER.ljust(length), ORDER.ljust(length)

pad = secrets.token_bytes(length)
MESSAGES = [bytes(a ^ b for a, b in zip(text.encode(), pad)).hex() for text in (WEATHER, ORDER)]

room = Room("Twice-Used Pad", meeting=("The meeting", "Read the second message: who, where, which day and at what hour."))
room.answers({"meeting": [name.lower(), place.lower(), day.lower(), hour.lower()]})


@room.app.get("/")
def desk():
    return render_template("index.html", messages=MESSAGES)


room.run()
