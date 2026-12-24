# Cold Trail

A **forensics** room (Medium): the player gets the two log files of a break-in and works out
how it was done. No language model and no vulnerable application: the attack is already over.

## How the room works

`incident.py` writes both logs when the lab starts, from a random seed. The addresses, the
staff account, the stolen table, the planted file and its host are new in every lab, so an
answer copied from a colleague is wrong. The IP addresses come from the ranges reserved for
documentation and the host names end in `.example`: nothing in the logs is real.

| Log | Clock | Knows |
|---|---|---|
| `access.log` (about 1500 lines) | UTC | IP address, request, status, size |
| `app.log` (about 40 lines) | local time, UTC+2 | user name, exports, uploads |

An answer can be sent every 5 seconds and the room does not say which field is wrong, so the
addresses in the log cannot simply be tried one by one.

## Flags and solution (spoilers)

| Key | Questions | How |
|---|---|---|
| `entry` | attacker's IP, first stolen file | the `sqlmap` address is noise: it only got 403, 404 and 401. Look for `..%2F` answered with 200 |
| `loot` | staff account, table | take the sign-in of that IP, add two hours, find the same second in `app.log`. Without the two hours you land on an innocent colleague. The export is missing from `app.log`, so the table is only in `access.log` |
| `backdoor` | planted file, host | the only upload that is not a picture; it is called later from another IP with Base64 orders in `?c=` |

```powershell
python rooms/cold-trail/solve.py http://127.0.0.1:<lab port>
```

`solve.py` uses only the two log files, like a player.

## Walkthrough (spoilers)

Download `access.log` and `app.log` into one folder and open a terminal there (in Kali they land in `Downloads`). The values are different in every lab: replace the examples with what you find.

### 1. The way in

**What you see.** The story says that a visitor "asks the shop for a file that was never meant for customers", and that it takes "a few tries". Most of `access.log` is ordinary, and hundreds of lines say `sqlmap`.

**What it tells you.** `sqlmap` is a loud attack tool, so it draws the eye. But look at its status codes: 403, 404, 401, never 200. It was turned away every time. A file from outside the allowed folder means a path with `../` in it, and in an address the `/` is often written as `%2F`. That is what to search for.

**What to do.**

```bash
grep "\.\.%2F" access.log
```

Take the line with status `200`, the try that worked. It starts with the attacker's IP. The stolen file is what follows the last `..%2F`, for example `config/shop.ini`.

### 2. What they took

**What you see.** They come in "through the staff door, under the name of somebody who works there". `access.log` knows addresses but no names, `app.log` knows names but no addresses.

**What it tells you.** Only the time can connect the two logs. Before you match times, check the clocks: every line of `access.log` says `+0000`, and the first line of `app.log` says `local time (UTC+02:00)`. The same second is two hours later in `app.log`. Without this step you accuse an innocent colleague.

**What to do.** List everything that address did (keep the space after the IP):

```bash
grep "192.0.2.10 " access.log
```

The table is in the line with `/admin/export?table=`. For the account take the time of the `POST /admin/login` line and add two hours. For 03:41:10, search for 05:41:10:

```bash
grep "05:41:10" app.log
```

The account is after `user=`.

### 3. What they left behind

**What you see.** They hid something "among the pictures of the shop", and later somebody "at another address" gives it orders.

**What it tells you.** A place for pictures should hold only pictures. A file that takes orders is a program, and the shop runs PHP. So look for an upload that ends in `.php`, and then for requests to that file.

**What to do.**

```bash
grep "php" app.log
```

The planted file is the `.php` one, without `uploads/`. See what it was told to do:

```bash
grep "php?c=" access.log
```

The text after `c=` has only letters, digits and `%3D` (a `=`) at the end. That is what Base64 looks like. Copy the one from the last line, write `=` instead of every `%3D`, and decode it:

```bash
echo "PASTE_IT_HERE" | base64 -d
```

The host is between `http://` and the next `/`.

## Build

```powershell
python tools/build.py cold-trail
```
