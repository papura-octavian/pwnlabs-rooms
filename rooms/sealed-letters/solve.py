"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import difflib
import struct
import sys

import requests

url, http = sys.argv[1], requests.Session()


def lengths(pcap: bytes) -> dict[str, list[int]]:
    """For each computer, the lengths of the TLS records it got from Quill."""
    talks, at = {}, 24
    while at < len(pcap):
        size = struct.unpack("<I", pcap[at + 8:at + 12])[0]
        packet, at = pcap[at + 16:at + 16 + size], at + 16 + size
        if struct.unpack(">H", packet[34:36])[0] == 443 and len(packet) > 54:
            talks.setdefault(".".join(map(str, packet[30:34])), []).append(struct.unpack(">H", packet[57:59])[0])
    return talks


mine = http.post(url + "/api/ask", json={"question": "report"}, timeout=10).json()
rhythm, = lengths(http.get(url + mine["file"], timeout=10).content).values()
around = rhythm[1] - len(" " + mine["text"].split()[1])  # what comes on top of the letters of a word
day = lengths(http.get(url + "/day.pcap", timeout=10).content)
writer = max(day, key=lambda computer: difflib.SequenceMatcher(None, rhythm, day[computer], autojunk=False).ratio())
print(writer, http.post(url + "/api/answer", json={"key": "writer", "answers": [writer]}, timeout=10).json())

# "... this is <first> <last> in <city>, who answers within one day."
letters = [n - around - 1 for n in day[writer]]
first, last, _, city = letters[-9:-5]
for line in http.get(url + "/advisers.txt", timeout=10).text.splitlines():
    name, town, _ = line.split(", ")
    if [len(part) for part in name.split()] + [len(town) + 1] == [first, last, city]:
        print(name, town, http.post(url + "/api/answer", json={"key": "adviser", "answers": [name]}, timeout=10).json())

for _ in range(3):
    result = http.post(url + "/api/seal", json={"together": 2, "multiple": 64, "empty": 60}, timeout=60).json()
    print(result)
    if result["ok"]:
        break
print(http.get(url + "/api/flags", timeout=10).json())
