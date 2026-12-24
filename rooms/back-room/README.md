# Back Room

A **web** room (Intro). The Marlow Theatre has a small website: this winter's season, how to find the door, when to turn up if you are late.

The cast also uses it. Those pages are not meant for the public, but nothing stops you from reading them.

## How the room works

`/robots.txt` lists `/green-room` as disallowed. That page links to `rota.html`, and an old backup `rota.html.bak` sits next to it, served as plain text with the flag inside.

## Walkthrough (spoilers)

### Not on the bill

**What you see.** At the bottom of the home page, under "Search engines": "We ask them politely to skip the rooms that are not for the public."

**What it tells you.** A site asks search engines to skip pages in one place only: a text file with a fixed name, `/robots.txt`, at the start of the site. Everybody can open it, so it is also a list of what the owner would rather not show. It is one of the first things to look at on any site.

**What to do.** Open `/robots.txt`. It has two `Disallow:` lines. `/tickets/print` is empty, `/green-room` is the page of the cast, and it gives the first flag.

### The old copy

**What you see.** The green room links to the rota, but the rota says "We do not write names on the site any more". So there was an older version with names.

**What it tells you.** When a page says that something was removed, ask where the old version went. Look at the source too (Ctrl+U), because comments are not shown on the page. Here one says that the old page is still there, as `rota.html.bak`.

**What to do.** Put that name in place of the last part of the address: `/green-room/rota.html.bak`. Without the comment you would try the usual endings one by one: `.bak`, `.old`, `~`.

## Check and build

```powershell
python tools/build.py back-room
python tools/check.py back-room
```
