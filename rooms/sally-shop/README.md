# Sally's Shop

A deliberately vulnerable training room: the staff login is open to **SQL injection**,
which lets a visitor sign in without a password and read the flag from the staff area.

This image is a lab target, not production code. The vulnerability is intentional.

## The vulnerability

`app.py` builds the login query by pasting the form input straight into the SQL text:

```python
query = "SELECT username FROM users WHERE username = '%s' AND password = '%s'" % (username, password)
```

Because the input is treated as part of the query instead of as data, a username of

```
' OR '1'='1' --
```

turns the condition into something always true and comments out the password check, so
the query returns the `admin` row and the app logs the visitor in. The staff page then
shows the flag.

The fix (not applied here, on purpose) is a parameterised query:
`conn.execute("... WHERE username = ? AND password = ?", (username, password))`.

## Flag

The flag comes from the `PWNLABS_FLAG_MAIN` environment variable (the room declares one flag, key `main`, in `room.json`), injected by the platform
(one value per lab). It is never stored in the database and never shown before login. After it, the bar at the bottom of every
page shows the flag until the visitor signs out.

## Runtime notes

The platform runs every room with a read-only root filesystem, all Linux capabilities
dropped, no new privileges, a memory and PID limit, and an isolated network. To fit:

- the SQLite database is created at startup in `/tmp` (the only writable path);
- the app runs as a non-root user and listens on port `8349` (capabilities are dropped,
  so a port below 1024 could not be bound).

The pages (`templates/`) are built on the image `pwnlabs/room-base`, which comes with pwnlabs.

## Walkthrough (spoilers)

### Staff only

**What you see.** A small candle-and-soap shop with a staff login. The staff area keeps the flag; you need to get past the login without a password.

**What it tells you.** When a login builds its database query by pasting your input straight into the SQL text, your input becomes part of the query instead of data. This is SQL injection. A username that closes the string and makes the condition always true logs you in as the first user (`admin`) and comments out the password check.

**What to do.** On `/login`, enter this as the **username** (any password):

```
' OR '1'='1' --
```

The query's `WHERE username = '...'` becomes always true, `--` comments out the rest, and you are logged in as `admin`. The staff page then shows the flag. The fix (left out on purpose) is a parameterised query with `?` placeholders.

## Build

```powershell
python tools/build.py sally-shop
```

The catalogue room (`sally-shop`) references the image `pwnlabs/sally-shop:latest`. The
orchestrator does not pull images, so the image must be built on the Docker host before a
lab can start.

## Run it on its own (without the platform)

```powershell
docker run --rm -e PWNLABS_FLAG_MAIN="pwnlabs{demo}" -p 8349:8349 pwnlabs/sally-shop:latest
```

Then open http://localhost:8349/login and sign in with the injection above.
