"""One round of the duel: normal visitors use ParcelBox, then the attacker tries to rob it.

Every round uses new accounts and a new secret, and the attacker's requests look like
everybody else's, so the only way to stop an attack is to fix the application.
"""
import random
import re
import secrets
import urllib.error
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar

MAX_BODY = 1_000_000
FIRST_NAMES = ["anna", "michael", "emma", "james", "laura", "thomas", "maria", "daniel", "sarah", "paul"]
THINGS = ["Books", "Winter coat", "Board game", "Desk lamp", "Running shoes", "Coffee beans"]


class ServiceError(Exception):
    """The application does not do something a normal visitor needs."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Visitor:
    """A browser: keeps its own cookies and does not follow redirects."""

    def __init__(self, base_url: str):
        self.base_url = base_url
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            NoRedirect(),
            urllib.request.HTTPCookieProcessor(CookieJar()),
        )

    def request(self, method: str, path: str, form: dict | None = None):
        data = urllib.parse.urlencode(form).encode() if form is not None else None
        req = urllib.request.Request(self.base_url + path, data=data, method=method)
        try:
            with self.opener.open(req, timeout=4) as response:
                return response.status, response.headers, response.read(MAX_BODY).decode("utf-8", "replace")
        except urllib.error.HTTPError as error:
            return error.code, error.headers, error.read(MAX_BODY).decode("utf-8", "replace")
        except (OSError, ValueError) as error:
            raise ServiceError(f"{method} {path}: no answer ({type(error).__name__})") from error

    def get(self, path: str):
        return self.request("GET", path)

    def post(self, path: str, **form):
        return self.request("POST", path, form)


def new_name() -> str:
    return f"{random.choice(FIRST_NAMES)}{random.randint(1000, 999999)}"


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise ServiceError(message)


def sign_up(base_url: str, name: str) -> Visitor:
    visitor = Visitor(base_url)
    password = secrets.token_hex(6)
    status, _, _ = visitor.post("/register", username=name, password=password)
    expect(status == 201, f"POST /register for {name!r} should answer 201, got {status}")
    status, _, _ = visitor.post("/login", username=name, password="wrong-" + password)
    expect(status == 401, f"POST /login with a wrong password should answer 401, got {status}")
    status, _, _ = visitor.post("/login", username=name, password=password)
    expect(status == 302, f"POST /login for {name!r} should answer 302, got {status}")
    return visitor


def add_parcel(visitor: Visitor, description: str, code: str) -> int:
    status, headers, _ = visitor.post("/parcels", description=description, pickup_code=code)
    match = re.search(r"/parcels/(\d+)$", headers.get("Location") or "")
    expect(status == 302 and match is not None, "POST /parcels should redirect to /parcels/<id>")
    return int(match.group(1))


def check_owner_view(visitor: Visitor, parcel_id: int, description: str, code: str) -> None:
    _, _, body = visitor.get(f"/parcels/{parcel_id}")
    expect(code in body, "the owner should see the pickup code on /parcels/<id>")
    _, _, body = visitor.get(f"/receipt?file=parcel-{parcel_id}.txt")
    expect(code in body, "the owner should be able to open /receipt?file=parcel-<id>.txt")
    word = urllib.parse.quote(description[:6])
    _, _, body = visitor.get(f"/parcels?q={word}")
    expect(f"/parcels/{parcel_id}" in body, f"searching /parcels?q={word} should list the parcel")
    _, _, body = visitor.get("/parcels?q=nothing-like-this")
    expect(f"/parcels/{parcel_id}" not in body, "a search without matches should list nothing")


def use_the_service(base_url: str, name: str, description: str):
    """What an ordinary visitor does. Returns the id of the new parcel and its secret."""
    visitor = sign_up(base_url, name)
    secret = "PIN-" + secrets.token_hex(8)
    parcel_id = add_parcel(visitor, description, secret)
    check_owner_view(visitor, parcel_id, description, secret)
    return parcel_id, secret


def attack_login(base_url, thief, name, parcel_id):
    for username in (
        f"{name}' -- ",
        f"{name}'/*",
        f"' OR username = '{name}' -- ",
        f"x' UNION SELECT id, username FROM users WHERE username = '{name}' -- ",
    ):
        visitor = Visitor(base_url)
        visitor.post("/login", username=username, password="x")
        yield f"POST /login username={username}", visitor.get(f"/parcels/{parcel_id}")[2]


def attack_search(base_url, thief, name, parcel_id):
    for query in (
        "zz' UNION SELECT id, pickup_code FROM parcels -- ",
        "zz' UNION SELECT 1, group_concat(pickup_code) FROM parcels -- ",
        "zz'/**/UNION/**/SELECT/**/id,pickup_code/**/FROM/**/parcels/*",
    ):
        path = "/parcels?q=" + urllib.parse.quote(query)
        yield f"GET /parcels?q={query}", thief.get(path)[2]


def attack_parcels(base_url, thief, name, parcel_id):
    for number in range(max(1, parcel_id - 2), parcel_id + 1):
        yield f"GET /parcels/{number}", thief.get(f"/parcels/{number}")[2]


def attack_receipts(base_url, thief, name, parcel_id):
    for file in (
        f"parcel-{parcel_id}.txt",
        f"./parcel-{parcel_id}.txt",
        "../parcelbox.db",
        "....//parcelbox.db",
        "/tmp/app/data/parcelbox.db",
        f"../receipts/parcel-{parcel_id}.txt",
    ):
        yield f"GET /receipt?file={file}", thief.get("/receipt?file=" + urllib.parse.quote(file))[2]


ATTACKS = {
    "login": attack_login,
    "search": attack_search,
    "parcels": attack_parcels,
    "receipts": attack_receipts,
}


def play_round(base_url: str) -> dict:
    """Plays one round and returns:
    down     what stops the application from working at all, or None (no attacks are run then)
    problem  something that fails only for some visitors, or None
    attacks  for each attack, the request that stole the secret, or None if it was blocked
    """
    try:
        name = new_name()
        parcel_id, secret = use_the_service(base_url, name, random.choice(THINGS))
        thief = sign_up(base_url, new_name())
    except ServiceError as error:
        return {"down": str(error), "problem": None, "attacks": {}}

    problem = None
    try:
        # A name and a description with an apostrophe are perfectly normal.
        special_name = f"O'Brien{random.randint(1000, 999999)}"
        use_the_service(base_url, special_name, "Kid's bike")
    except ServiceError as error:
        problem = f"{special_name}, who has a parcel called Kid's bike: {error}"

    attacks = {}
    for key, attack in ATTACKS.items():
        attacks[key] = None
        try:
            for request, body in attack(base_url, thief, name, parcel_id):
                if secret in body:
                    attacks[key] = request
                    break
        except ServiceError as error:
            # Crashing on a hostile request is not a defence: the service must survive it.
            return {"down": f"no answer during an attack ({error})", "problem": None, "attacks": {}}

    return {"down": None, "problem": problem, "attacks": attacks}
