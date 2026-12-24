"""An invented package index: versions, what they need, what they can do, and what is wrong with them."""
import itertools
import re

# version: (needs, functions, note)
INDEX = {
    "webstand": {"about": "Serves web pages.", "versions": {
        "2.1.0": ({"ink": ">=2.0,<3.0"}, {"serve", "page"}, "Small repairs."),
        "2.3.2": ({"ink": ">=2.9,<3.0"}, {"serve", "page"}, "Repairs a hole: files outside the public folder could be read."),
        "3.0.1": ({"ink": ">=3.0"}, {"serve", "view"}, "New and faster. page() is gone, everything is a view class now.")}},
    "ink": {"about": "Fills texts into templates.", "versions": {
        "2.7.0": ({}, {"fill"}, "Faster loops."),
        "2.9.1": ({}, {"fill"}, "Repairs a hole: names of visitors could contain code that was run."),
        "3.0.0": ({}, {"render"}, "fill() is called render() now.")}},
    "moonlib": {"about": "Knows where the moon is.", "versions": {
        "1.4.0": ({"numgrid": ">=1.0"}, {"phase", "rise"}, "Moonrise for the southern half of the world."),
        "1.5.0": ({"numgrid": ">=1.2,<2.0"}, {"phase", "rise"}, "Repairs a hole: a date was read with eval()."),
        "1.6.0": ({"numgrid": ">=2.0"}, {"phase", "rise"}, "Uses the new grids.")}},
    "numgrid": {"about": "Calculates with tables of numbers.", "versions": {
        "1.1.0": ({}, {"grid", "chart"}, "First version with charts."),
        "1.2.3": ({}, {"grid", "chart"}, "Smaller and faster."),
        "2.0.0": ({}, {"grid"}, "Charts moved out into a package of their own.")}},
    "payqr": {"about": "Makes the QR code for a payment.", "versions": {
        "0.9.2": ({"cryptbox": ">=3.0"}, {"qr"}, "Rounded corners."),
        "1.0.0": ({"cryptbox": ">=4.0,<5.0"}, {"code"}, "Repairs a hole: the amount could be changed after signing. qr() is called code() now."),
        "1.0.1": ({"cryptbox": ">=4.0,<5.0"}, {"code"}, "various improvments")}},
    "cryptbox": {"about": "Signs and encrypts.", "versions": {
        "3.9.0": ({}, {"sign"}, "Last version of the 3 series."),
        "4.0.1": ({}, {"sign"}, "New format of keys."),
        "4.0.2": ({}, {"sign"}, "Repairs a hole: an empty signature was accepted."),
        "4.1.0": ({"ink": ">=3.0"}, {"sign"}, "Prints nicer reports, for that it needs ink 3.")}},
}
PUBLISHED = {("payqr", "1.0.1"): "yesterday, 03:12, by quickfix-2291. All earlier versions are by the payqr team.", ("cryptbox", "4.1.0"): "last week, by the cryptbox team"}
ADVISORIES = [
    ("webstand", "<2.3.2", "Critical", "Reads any file of the server through ../ in the address."),
    ("ink", "<2.9.1", "Critical", "Runs code hidden in the text it fills in."),
    ("moonlib", "<1.5.0", "High", "Runs a date as Python code."),
    ("payqr", "<1.0.0", "High", "A visitor can change the price to 0.01."),
    ("cryptbox", "<4.0.2", "High", "Accepts a payment without a signature."),
]
KIOSK = '''"""The ticket kiosk of the planetarium."""
import cryptbox, ink, moonlib, numgrid, payqr, webstand


def ticket(visitor, price):
    receipt = cryptbox.sign({"visitor": visitor, "price": price})
    picture = payqr.qr(receipt)
    return ink.fill("ticket.txt", visitor=visitor, picture=picture)


def tonight(date):
    sky = numgrid.chart(moonlib.phase(date), moonlib.rise(date))
    return webstand.page("tonight.html", sky=sky)


webstand.serve(port=8000, pages=[ticket, tonight])
'''
REQUIREMENTS = "webstand==2.1.0\nink==2.7.0\nmoonlib==1.4.0\nnumgrid==1.1.0\npayqr==0.9.2\ncryptbox==3.9.0\n"


def number(version: str) -> tuple[int, ...]:
    parts = [int(p) for p in version.split(".")]
    return tuple(parts + [0] * (3 - len(parts)))


def fits(version: str, wanted: str) -> bool:
    for part in wanted.split(","):
        sign, than = re.fullmatch(r"(<=|>=|==|<|>)([\d.]+)", part.strip()).groups()
        a, b = number(version), number(than)
        if not {"<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b, "==": a == b}[sign]:
            return False
    return True


def read(text: str) -> dict[str, str]:
    """requirements.txt with exact versions. Raises ValueError with the first problem."""
    chosen = {}
    for line in text.splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        match = re.fullmatch(r"([a-z]+)\s*==\s*(\d+(?:\.\d+){1,2})", line)
        if not match:
            raise ValueError(f"{line[:50]!r}: write a name and one exact version, such as ink==2.7.0")
        name, version = match.groups()
        if name not in INDEX:
            raise ValueError(f"There is no package {name!r} in the index.")
        if version not in INDEX[name]["versions"]:
            raise ValueError(f"There is no version {version} of {name}.")
        chosen[name] = version
    return chosen


def conflicts(chosen: dict[str, str]) -> list[str]:
    found = []
    for name, version in chosen.items():
        for other, wanted in INDEX[name]["versions"][version][0].items():
            if other not in chosen:
                found.append(f"{name} {version} needs {other} {wanted}, but it is not in the list.")
            elif not fits(chosen[other], wanted):
                found.append(f"{name} {version} needs {other} {wanted}, but the list says {other} {chosen[other]}.")
    return found


def holes(chosen: dict[str, str]) -> list[str]:
    return [f"{name} {chosen[name]}: {text}" for name, affected, _, text in ADVISORIES if name in chosen and fits(chosen[name], affected)]


def crashes(chosen: dict[str, str], code: str) -> list[str]:
    """What the kiosk does when somebody presses the buttons."""
    code = "\n".join(line.split("#")[0] for line in code.splitlines())
    used = set(re.findall(r"\b(" + "|".join(INDEX) + r")\.(\w+)\(", code))
    found = [f"{name}.{function}() does not exist in {name} {chosen[name]}." if name in chosen else f"The kiosk needs {name}, which is not installed."
             for name, function in sorted(used) if name not in chosen or function not in INDEX[name]["versions"][chosen[name]][1]]
    needed = {"cryptbox": {"sign"}, "payqr": {"qr", "code"}, "ink": {"fill", "render"}, "numgrid": {"chart"}, "moonlib": {"phase"}, "webstand": {"page"}}
    found += [f"The kiosk does not use {name} for its job any more: {what}." for name, what in (
        ("cryptbox", "receipts are not signed"), ("payqr", "tickets have no payment code"), ("ink", "tickets are empty"), ("numgrid", "the picture of the sky is missing"),
        ("moonlib", "the moon is missing"), ("webstand", "the page of tonight is missing")) if not {f for n, f in used if n == name} & needed[name]]
    return found


def solutions() -> list[dict[str, str]]:
    """Used by a test of the room: there must be a way out, and only one without the strange version."""
    names = list(INDEX)
    code = KIOSK.replace("payqr.qr(", "payqr.code(")
    picks = (dict(zip(names, versions)) for versions in itertools.product(*(INDEX[n]["versions"] for n in names)))
    return [p for p in picks if not conflicts(p) and not holes(p) and not crashes(p, code)]


if __name__ == "__main__":
    print(*solutions(), sep="\n")
