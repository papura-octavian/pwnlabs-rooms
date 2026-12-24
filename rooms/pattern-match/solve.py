"""SPOILERS. Checks that the room can be solved from the samples alone: python solve.py http://127.0.0.1:<port>"""
import io
import json
import re
import sys
import urllib.error
import urllib.request
import zipfile

BASE = sys.argv[1].rstrip("/")
archive = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(BASE + "/samples.zip").read()))
files = {name.split("/")[-1].split(".")[0]: archive.read(name) for name in archive.namelist()}


def test(family, rule):
    request = urllib.request.Request(BASE + "/api/test", json.dumps({"family": family, "rule": rule}).encode(),
                                     {"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(request))
    except urllib.error.HTTPError as error:
        return json.load(error)


def summary(result):
    return result.get("error") or f"{result['caught']}/{result['infected']} caught, {result['falseAlarms']} false alarms, flag={result['flag']}"


def rule(strings, condition):
    return "rule r { strings: " + " ".join(strings) + " condition: " + condition + " }"


# Magpie: the long strings all ascii samples share.
texts = [set(re.findall(rb"[\x21-\x7e]{8,}", files[f"magpie-{n}"])) for n in (1, 2, 3)]
mutex, gate = sorted((t.decode() for t in set.intersection(*texts) if b"PRNTJOB" not in t and not t.isalpha()), key=lambda t: "gate" in t)
a, b = ('$a = "%s"' % mutex.replace("\\", "\\\\"), '$b = "%s"' % gate)
print("only one string:  ", summary(test("magpie", rule([a + " ascii wide"], "$a"))))
print("ascii only:       ", summary(test("magpie", rule([a, b], "$a and $b"))))
final = test("magpie", rule([a + " ascii wide", b + " ascii wide"], "$a and $b"))
print("magpie:           ", summary(final))
assert final["flag"]

# Cuckoo: the bytes the last 64 bytes of all samples share.
tails = [files[f"cuckoo-{n}"][-64:] for n in (1, 2, 3, 4)]


def shared(length):
    return [tails[0][i:i + length] for i in range(65 - length) if all(tails[0][i:i + length] in t for t in tails)]


head = shared(4)[0]
end = next(s for s in shared(3) if s not in head)
print("head only:        ", summary(test("cuckoo", rule(["$a = { %s }" % head.hex(" ")], "$a"))))
print("jump too long:    ", summary(test("cuckoo", rule(["$a = { %s [3-20] %s }" % (head.hex(" "), end.hex(" "))], "$a"))))
final = test("cuckoo", rule(["$a = { %s [3-6] %s }" % (head.hex(" "), end.hex(" "))], "$a"))
print("cuckoo:           ", summary(final))
assert final["flag"]

print("include:          ", summary(test("magpie", 'include "/app/app.py"')))
