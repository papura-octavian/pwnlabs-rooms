# Guestbook

A **web** room (Easy). Skerry Light is a guest house on a rock in the sea: six rooms, one lamp, no television. Before you leave, you sign the book in the hall.

The keeper reads every new entry in their own browser, the moment it is written. Keepers can open one page that guests cannot.

## How the room works

A signed entry is stored and shown back with `| safe`, so HTML and `<script>` in it run (stored XSS). A headless browser (the `page-reader` companion) visits the keeper's page after every new entry; that browser has a `keeper` cookie the player's does not. The payload runs as the keeper, reads `/keeper` and writes the flag back into the book.

## Walkthrough (spoilers)

### The keeper's note

**What you see.** Three things on the page. "Bold and italics are fine", and one entry really has a bold word. The keeper opens the book *in a browser* each time somebody signs. And a link to the keeper's note, which tells you that you are only a guest.

**What it tells you.**

1. If `<b>` in an entry becomes bold, the book puts your text into the page as HTML. Test how far this goes: sign with `<script>alert(1)</script>`. A window opens, so scripts run too. This is stored XSS.
2. The script runs in every browser that opens the book, and the keeper's browser is one of them. There it can do what the keeper can do, for example open `/keeper`.
3. You do not see the keeper's screen, so the script has to bring the note to a place you can read. The book is such a place: everybody can sign it. How it is signed you see in the source of the page (Ctrl+U): the form sends `name` and `text` with `POST` to `/sign`.

**What to do.** Sign with a script that does these steps: open the note, take its text, sign the book with it.

```html
<script>
fetch('/keeper').then(r => r.text()).then(t => fetch('/sign', {method: 'POST', body: new URLSearchParams({name: 'copy', text: t})}))
</script>
```

Wait a few seconds until the page says that the keeper has read everything. New entries by "copy" appear in the book. One says "Only for the keeper": that is your own browser, which ran the script as well, as a guest. The other one is from the keeper's browser and has the flag.

## Check and build

```powershell
python tools/build.py guestbook
python tools/check.py guestbook
```
