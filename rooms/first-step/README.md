# First Step

A **pivoting** room (Easy). Sunset Post lets you make a postcard online: you give the address of a picture, and the shop's server fetches it to show you a preview.

The server fetches whatever address it is given, and it sits on the same network as the company's staff pages. You cannot open those pages, but the server can.

## How the room works

The preview fetches any URL the player sends (server-side request forgery). Its only guard looks for addresses on the real internet, so an internal name still goes through. The flag is on a second machine, `intranet`, that is reachable only from the main container.

## Walkthrough (spoilers)

### Behind the counter

**What you see.** You give the shop the address of a picture and *its server* fetches it. The page also says that the staff page is at `http://intranet:8080/`, and that you cannot open it, but the server is inside the office.

**What it tells you.** Whoever fetches the page decides what can be reached. If you open `http://intranet:8080/` yourself, your computer asks, and it is outside. If you write it in the form, the server asks, and it is inside. Nothing in the form checks that the address leads to a picture on the web. This is server-side request forgery (SSRF).

**What to do.**

1. Write `http://intranet:8080/` instead of the picture. The answer is not a picture, so the shop prints what it got under the card. It is the staff page, with two links: `/holidays` and `/key`.
2. "Door code of the back office" is the interesting one: write `http://intranet:8080/key`. The code is the flag.

## Check and build

```powershell
python tools/build.py first-step
python tools/check.py first-step
```
