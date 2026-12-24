# Visitor Badge

A **web** room (Intro). You are visiting Norrland Tower for the afternoon. A kiosk in the lobby printed you a badge, and every door in the building reads it when you walk up to it.

Most doors open for anyone. One does not. Get into the archive on the fourth floor.

## How the room works

The badge is kept in a cookie named `badge`, as `name=...&access=visitor`. Each door reads the cookie and compares the `access` field with what it needs. The archive needs `staff`. Nothing signs or checks the cookie, so the browser can send any value.

## Walkthrough (spoilers)

### Staff only

**What you see.** You get a visitor badge at the door and every door reads it. The café, gallery and roof open "to visitors"; the archive wants "staff". The page says "Your browser carries the badge for it, from page to page."

**What it tells you.** Something that travels with the browser from page to page is a cookie. The door reads what the badge *says*, not who printed it, and nothing signs it. So you can rewrite it. First look at where it lives.

**What to do.**

1. Open the site, then the browser's devtools (F12), tab **Application** (or **Storage**), and look at the cookies. There is one named `badge` with the value `name=Guest&access=visitor`.
2. Change `access=visitor` to `access=staff` and reload, or just open `/door/archive` with the edited cookie.
3. The archive opens and shows the flag. A safe site would sign the badge (and check the signature) so a changed one is refused.

## Check and build

```powershell
python tools/build.py visitor-badge
python tools/check.py visitor-badge
```
