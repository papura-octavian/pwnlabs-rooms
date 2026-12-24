"""Two Front Doors: a doorman (proxy) and a house (server) that read the length of a request differently.

The doorman believes Content-Length, the house believes Transfer-Encoding. Both share one connection."""
import socket
import threading
import time
from collections import deque

from flask import Response, render_template, request

from kit import Room

room = Room("Two Front Doors", cellar=("The cellar", "Read the page the doorman lets nobody ask for."))
app = room.app

HOUSE = ("127.0.0.1", 9001)
LIMIT = 64_000
log: dict[str, deque] = {"doorman": deque(maxlen=7), "house": deque(maxlen=7)}


@app.get("/")
def hall():
    return render_template("index.html", log=log)


@app.post("/")
def message():
    return render_template("index.html", log=log, thanks=True)


@app.get("/cellar")
def cellar():
    return Response(f"The cellar\n\nEleven bottles, one bicycle and the good glasses.\nOn the shelf: {room.give('cellar')}\n", mimetype="text/plain")


class Closed(Exception):
    pass


class Reader:
    """Reads one request or answer after the other from a connection."""

    def __init__(self, connection: socket.socket):
        self.connection, self.data = connection, b""

    def more(self) -> None:
        part = self.connection.recv(65536)
        if not part or len(self.data) > LIMIT:
            raise Closed
        self.data += part

    def until(self, mark: bytes) -> bytes:
        while mark not in self.data:
            self.more()
        end = self.data.index(mark) + len(mark)
        found, self.data = self.data[:end], self.data[end:]
        return found

    def exactly(self, size: int) -> bytes:
        while len(self.data) < size:
            self.more()
        found, self.data = self.data[:size], self.data[size:]
        return found

    def head(self) -> tuple[bytes, str, dict[str, str]]:
        raw = self.until(b"\r\n\r\n")
        first, *lines = raw.decode("latin-1").strip().split("\r\n")
        headers = {name.strip().lower(): value.strip() for name, _, value in (line.partition(":") for line in lines)}
        return raw, first, headers

    def chunks(self) -> bytes:
        body = b""
        while size := int(self.until(b"\r\n").split(b";")[0], 16):
            body += self.exactly(size)
            self.exactly(2)
        self.until(b"\r\n")
        return body


def length(headers: dict[str, str]) -> int:
    size = int(headers.get("content-length", 0))
    if not 0 <= size <= LIMIT:
        raise ValueError
    return size


def heard(first: str, headers: dict[str, str], body: bytes, pieces: bool) -> tuple[str, str]:
    """A line for the page: the request, and how long its message was for the one who read it."""
    if not pieces and "content-length" not in headers:
        return first, "no message"
    return first, f"message of {len(body)} letters, " + ("heard piece by piece" if pieces else "counted")


def answer(status: str, body: bytes, kind: str = "text/plain; charset=utf-8", close: bool = False) -> bytes:
    return (f"HTTP/1.1 {status}\r\nContent-Type: {kind}\r\nContent-Length: {len(body)}\r\nCache-Control: no-store\r\n"
            f"Connection: {'close' if close else 'keep-alive'}\r\n\r\n").encode() + body


# ---------- the house ----------
def house(connection: socket.socket) -> None:
    reader = Reader(connection)
    with connection:
        try:
            while True:
                raw, first, headers = reader.head()
                method, path, _ = first.split(" ", 2)
                pieces = headers.get("transfer-encoding", "").lower() == "chunked"
                body = reader.chunks() if pieces else reader.exactly(length(headers))
                if not path.startswith(("/static", "/api")):
                    log["house"].append(heard(first, headers, body, pieces))
                got = app.test_client().open(path, method=method, data=body, headers={"Content-Type": headers.get("content-type", "")})
                connection.sendall(answer(got.status, got.data, got.headers["Content-Type"]))
        except (Closed, ValueError, OSError):
            pass


# ---------- the doorman ----------
class Doorman:
    def __init__(self):
        self.lock = threading.Lock()
        self.line: Reader | None = None  # the one connection to the house, used for every guest
        self.last = 0.0

    def ask_house(self, raw: bytes) -> bytes:
        with self.lock:
            if self.line is None or time.monotonic() - self.last > 15:
                self.hang_up()
                self.line = Reader(socket.create_connection(HOUSE, timeout=5))
            self.last = time.monotonic()
            try:
                self.line.connection.sendall(raw)
                head, _, headers = self.line.head()
                return head + self.line.exactly(int(headers["content-length"]))
            except (Closed, OSError, KeyError, ValueError):
                self.hang_up()
                return answer("502 Bad Gateway", b"The house does not answer the doorman.\n")

    def hang_up(self) -> None:
        if self.line:
            self.line.connection.close()
        self.line = None


doorman = Doorman()


def guest(connection: socket.socket) -> None:
    connection.settimeout(20)
    reader = Reader(connection)
    with connection:
        try:
            while True:
                raw, first, headers = reader.head()
                body = reader.exactly(length(headers))
                path = first.split(" ")[1]
                if not path.startswith(("/static", "/api")):
                    log["doorman"].append(heard(first, headers, body, False))
                if "cellar" in path.lower() or "%" in path:
                    connection.sendall(answer("403 Forbidden", b"Doorman: nobody goes to the cellar.\n"))
                elif path.startswith(("/static", "/api")):  # pictures and styles have a line of their own
                    got = app.test_client().get(path)
                    connection.sendall(answer(got.status, got.data, got.headers["Content-Type"]))
                else:
                    connection.sendall(doorman.ask_house(raw + body))
                if headers.get("connection", "").lower() == "close":
                    return
        except (Closed, ValueError, IndexError, OSError):
            pass


def listen(address: tuple[str, int], serve) -> None:
    with socket.create_server(address, backlog=32) as server:
        while True:
            connection, _ = server.accept()
            threading.Thread(target=serve, args=(connection,), daemon=True).start()


threading.Thread(target=listen, args=(HOUSE, house), daemon=True).start()
listen(("0.0.0.0", 8080), guest)
