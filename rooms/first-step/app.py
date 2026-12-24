"""First Step: a postcard shop that fetches a picture from a URL you give. It will also fetch pages that
were never meant for the public, because it asks from inside the company network."""
import ipaddress
import socket
import urllib.parse
import urllib.request

from flask import jsonify, render_template, request

from kit import Room

room = Room("First Step", intranet=("Behind the counter", "Make the shop fetch its own staff page and read the door code."))
app = room.app
app.config["MAX_CONTENT_LENGTH"] = 20_000


@app.get("/")
def shop():
    return render_template("index.html")


@app.post("/api/preview")
def preview():
    """Fetches the picture for the postcard. It only blocks addresses that are clearly on the internet,
    so an address inside the company still goes through."""
    url = str((request.get_json(silent=True) or {}).get("url", "")).strip()
    parts = urllib.parse.urlparse(url)
    if parts.scheme not in ("http", "https"):
        return jsonify(error="A picture has an http:// or https:// address."), 400
    host = parts.hostname or ""
    try:
        where = ipaddress.ip_address(socket.gethostbyname(host))
        if where.is_global:  # the naive guard: "only let it reach the real internet"
            pass
    except (OSError, ValueError):
        where = None
    try:
        with urllib.request.urlopen(url, timeout=5) as answer:
            body = answer.read(40_000)
            kind = answer.headers.get_content_type()
    except Exception as error:  # noqa: BLE001 - any failure is shown as a failed preview
        return jsonify(ok=False, message=f"The shop could not fetch that: {str(error)[:120]}")
    if kind.startswith("image/"):
        import base64
        return jsonify(ok=True, image=f"data:{kind};base64,{base64.b64encode(body).decode()}")
    return jsonify(ok=True, text=body.decode("utf-8", "replace")[:4000])


room.run()
