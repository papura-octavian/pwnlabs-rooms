# Dependency Hell

A **defense** room (Medium). The ticket kiosk of the planetarium has run for three years without an update, because the last person who tried one had to stay until midnight. This morning the city sent a list of known holes, and five of its six libraries are on it.

The doors open at eight. Choose versions that have no known holes, that fit together, and with which the kiosk still works.

## How the room works

Everything is simulated in `packages.py`: an index with versions and their needs, a list of holes, and the functions each version offers. There is exactly one honest combination. A second one contains `payqr 1.0.1`, published by a stranger, which steals card numbers. `python packages.py` prints both.

## Walkthrough (spoilers)

### No known holes

**What you see.** A list of holes with the versions they are in, and for each library its versions with what they need. With the newest version of everything the build installs, but half of the buttons are broken, because functions are gone.

**What it tells you.** Two things pull in different directions: the holes push the versions up, and big jumps (2 to 3, 1 to 2) break the kiosk. So do not start from the newest version. Start from the holes, and take the *lowest* version that repairs each one: it changes the least.

**What to do.** Write down that lowest version for each library, build, and read which need is not met. Change only the library it names, then build again. You arrive at:

```
webstand==2.3.2
ink==2.9.1
moonlib==1.5.0
numgrid==1.2.3
payqr==1.0.0
cryptbox==4.0.2
```

### Doors open at eight

**What you see.** The build is safe now, but a button of the kiosk crashes. There is also a newer `payqr 1.0.1`. It fits just as well, but after a night of testing with it card numbers leave the building.

**What it tells you.** A crash after an update is often a function with a new name, and the notes of the version say so. And `payqr 1.0.1` is worth a second look: read who published it, and at what time. It is not the team that published the others. A version that repairs everything and comes from a stranger is an attack on the supply chain.

**What to do.** Keep `payqr==1.0.0`. Its note says that the function is called `code` now, so in `kiosk.py` change `payqr.qr(receipt)` to `payqr.code(receipt)`, and build.

## Check and build

```powershell
python tools/build.py dependency-hell
python tools/check.py dependency-hell
```
