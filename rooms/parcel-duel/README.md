# Parcel Duel

Two students, two copies of ParcelBox (the website of [Patch Under Fire](../patch-under-fire)), each with the same four holes. A player repairs their own copy and attacks the other one. **Spoilers below.**

## Containers

| Container | What it does |
|---|---|
| main (`app.py`, `duel.py`, `visitors.py`) | the arena: page, rounds, points, and the way to the rival's website |
| `site1`, `site2` (`pwnlabs/code-runner`) | the code of each player, each on a closed network of its own |

The first player comes in on port 8360 and the second on 8361. The platform lets each student through one of them only, so the arena knows who is who without a password.

## Rules

- 2 minutes to prepare, then at most 20 minutes of rounds of 30 seconds. The first to 10 points wins.
- Each round, visitors bring a new parcel with a new pickup code. Stealing it gives one point, once a round.
- A website that does not work for an ordinary visitor gives the rival one point in that round. Failing only for O'Brien (the apostrophe) is a warning, because the original code already does that.
- A deploy empties the database, so visitors bring new parcels at once, and the next deploy has to wait 10 seconds.
- A draw has no winner.
- Minutes the teacher adds make the duel longer, but it always ends 90 seconds before the lab does. Time given to one player counts once the other one has it too.
- While the session is paused the clock stands still, nobody scores, and deploys and `/rival/` are refused.

The platform tells the arena about both by adding a line to `/tmp/pwnlabs-clock` in its container, which the players cannot reach.

## Attacks on the rival

Everything goes through `/rival/`, which counts the robberies and shows the rival what was sent. The four holes and their repairs are the ones in `patch-under-fire/solve.py`. For example, signed in: `/rival/receipt?file=../parcelbox.db`.

## What keeps a player from cheating

- The code of a player cannot reach the arena (refused by address), the other website or its runner (another network).
- The page of the rival is shown without scripts (`Content-Security-Policy: sandbox`), so it cannot act for the player who opens it.
- Both players' requests reach the website with the same headers as the visitors' requests.

## Walkthrough (spoilers)

### First robbery

**What you see.** Two players, two copies of the ParcelBox website (from *Patch Under Fire*), each with the same four holes. You repair your own copy and attack the rival's through `/rival/`. Each round, stealing the newest pickup code is a point.

**What it tells you.** Your rival started with the same code you did, so a mistake you find at home is probably open next door. The four holes and their attacks are exactly those of `patch-under-fire/solve.py`: SQL injection in the login and the search, a missing owner check on a parcel, and a receipt reader that escapes its folder.

**What to do.** Use the form (or your own tools) against `/rival/`. For example, after signing in on the rival: `/rival/receipt?file=../parcelbox.db`, or the search `UNION` injection to dump the pickup codes. Any one stolen code gives the first flag.

From the terminal in Kali it is two commands. The first signs in on the rival's site, the second downloads its database, with the newest codes in it:

```bash
curl -c jar.txt --data-urlencode "username=' OR 1=1 -- " -d password=x http://parcel-duel/rival/login
curl -b jar.txt "http://parcel-duel/rival/receipt?file=../parcelbox.db" -o rival.db
```

The arena sees the code in the answer and counts the point by itself. New parcels come every 30 seconds, so repeat the second command.

### Winner

**What it tells you.** Close first what you would attack first: patch your own four holes in the editor and deploy, while you keep stealing from the rival who has not. The list of requests to your own site shows what your rival is trying, so fix exactly that. A site that breaks for ordinary visitors gives the rival a point, so keep yours working.

**What to do.** Repair your copy (the four fixes from *Patch Under Fire*), deploy, and reach 10 points before the rival. The rival's page is shown without scripts and your attacks arrive with the same headers as visitors, so the only real defence is fixing the code.

## Try it without the platform

`PREPARE_SECONDS`, `DUEL_SECONDS` and `ROUND_SECONDS` shorten a duel, and `SITE1_HOST` and `SITE2_HOST` point the arena at the two runners. `python -m unittest test_duel` checks the clock.
