# Lost Luggage

A **web** room (Easy). The lost luggage counter at the airport has four bags nobody collected tonight. Each has a paper tag you can download by name.

The counter staff keep their own notes in a back office, and the valuables are now in a separate vault.

## How the room works

`/tag?file=` joins the name under a `tags/` folder with no check (path traversal): `../office/handover.txt` escapes it. The `&copy=vault` path removes `../` a single time, so `....//` survives as `../`.

## Walkthrough (spoilers)

### The back office

**What you see.** Every tag has a link such as `/tag?file=LX-2207.txt`. At the bottom, under "Not here?", the page says that the night shift writes everything else down in the back office, and that "the tags lie in a folder called tags, right next to the folder office with their handover.txt".

**What it tells you.** The address holds the *name of a file*, and you can change it. So ask what the server does with it: most likely it takes the folder `tags` and puts your name behind it. In a path, `..` means "the folder above". The text gives you the map:

```
luggage/
    tags/      you start here
    office/
        handover.txt
```

From `tags`, one step up and then into `office` is `../office/handover.txt`. This is path traversal. If the page did not name the file, you would first check that `..` works at all, and then try likely names.

**What to do.** Open `/tag?file=../office/handover.txt`. The first flag is in it.

### The vault

**What you see.** The handover says: the valuables are in `vault/valuables.txt`, ask for it with `&copy=vault`, and "that one takes `../` out of the name, so nobody walks around in there".

**What it tells you.** It gives you the file, the address and the defence. First try the same trick, `/tag?file=../vault/valuables.txt&copy=vault`: there is no such file, because `../` was taken out and only `vault/valuables.txt` is left, inside `tags`.

Now think about the defence itself. It takes `../` out *once* and does not look at the result. So write a name that becomes `../` when the middle is taken out: put one `../` inside another.

```
....//   =   ..  ../  /   ->  take the middle out  ->  ../
```

**What to do.** Open `/tag?file=....//vault/valuables.txt&copy=vault`. The second flag is in it. A safe server would not repair the name, but check where the finished path leads.

## Check and build

```powershell
python tools/build.py lost-luggage
python tools/check.py lost-luggage
```
