"""The ordinary visitors of ParcelBox. They leave the parcels worth stealing and notice when a
website stops working. The same visitors as in rooms/patch-under-fire (battle.py)."""
import random
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar

MAX_BODY = 1_000_000
MAX_VISIT_SECONDS = 10
patience = threading.local()  # .until: when the visitors of this thread give up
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
        if time.time() > getattr(patience, "until", float("inf")):
            raise ServiceError("the website is too slow")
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


def visit(base_url: str) -> tuple[str, str | None, str | None]:
    """Two people use the website. Returns the pickup code of the new parcel, what does not work at
    all, and what fails only for some visitors."""
    patience.until = time.time() + MAX_VISIT_SECONDS
    try:
        _, secret = use_the_service(base_url, new_name(), random.choice(THINGS))
    except ServiceError as error:
        return "", str(error), None

    # A name and a description with an apostrophe are perfectly normal. The original code fails
    # here, so this is only a warning.
    name = f"O'Brien{random.randint(1000, 999999)}"
    try:
        use_the_service(base_url, name, "Kid's bike")
    except ServiceError as error:
        return secret, None, f"{name}, who has a parcel called Kid's bike: {error}"
    return secret, None, None
