# Behind the Printer

A **pivoting** room (Easy). Every office has a printer, and nobody thinks about it. This one has a small web panel, and its password is still the one it came with.

Get into the printer, then use it to reach the file server behind it. That server has no password at all, because the only machine that should ever reach it is the printer.

## How the room works

The printer's panel takes the default password admin/admin (first flag). Its admin "test scan" feature fetches any address the player gives, from inside the office network. The file server `backend` holds the second flag and trusts anybody who reaches it, which only the printer can.

## Walkthrough (spoilers)

### Into the printer

**What you see.** A login form, and next to it the sticker of the printer: user `admin`, password `admin`, "please change me!".

**What it tells you.** Devices leave the factory with a known password, and many keep it for years. With a device you always try that one first, before anything clever.

**What to do.** Log in with `admin` / `admin`.

### Through the printer

**What you see.** After the login, a form sends a "test scan" to an address and shows the reply. The text under it says that the file server is called `backend`, that the printer reaches it and that you do not. The address is already filled in: `http://backend:8080/`.

**What it tells you.** The request leaves from the printer, not from your computer. So the printer can fetch pages for you from a network you are not on. This is called server-side request forgery (SSRF).

**What to do.** Send the scan as it is. The file server answers with a list of files and with the address of one of them: `/files/door-codes.txt`. Put it behind the address, `http://backend:8080/files/door-codes.txt`, and send again. The code of the server room is the flag.

## Check and build

```powershell
python tools/build.py behind-the-printer
python tools/check.py behind-the-printer
```
