# pwnlabs rooms

Practical cybersecurity rooms for **pwnlabs**, a framework for teachers. A room is a small thing to break into: a website, a file, a locked program. In a class each student gets a private copy with flags of their own.

[See all the rooms](https://papura-octavian.github.io/pwnlabs-rooms/)

> **Spoilers:** every room has its solution here, in `README.md` and `solve.py`. The flags are different in every lab, so nobody can copy them.

## Use them

Teachers do not download anything from here. The **Store** page of pwnlabs reads the list this repository publishes, and installs a room with one click: the server downloads its package, compares the checksum, builds it and tests it.

## What is in a room

```
rooms/night-shift/
  room.json       title, description, category, flags and hints, version
  Dockerfile      the machine the student reaches
  solve.py        gets every flag from a running copy; proves that the room can be solved (optional)
  README.md       how the room works, with a walkthrough
  cover.webp      a picture of its first page, 16:9
  companions/     optional: the other machines, one folder with a Dockerfile for each
```

The flags come as environment variables: the flag with the key `main` is `PWNLABS_FLAG_MAIN`.

## Work on a room

You need Docker, Python 3.12 and the base images `pwnlabs/room-base` and `pwnlabs/solver-base`, which come with pwnlabs. The rooms are vulnerable on purpose: run them only on your own computer or in a closed network.

```powershell
python tools/build.py night-shift    # builds its images
python tools/check.py night-shift    # starts it like a real lab and runs solve.py
python tools/pack.py                 # checks every room and makes the store in site/
```

When you change a room, raise `"version"` in its `room.json` (a room without it has version 1). Teachers who installed it then see **Update**. If you forget, the check on GitHub says so. Only `README.md` and `cover.webp` can change without a new version.

Every merge into `main` publishes the store again.

## License

[MIT](LICENSE)
