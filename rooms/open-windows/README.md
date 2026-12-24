# Open Windows

A **defense** room (Intro). A bakery sells cakes online. Its server was set up on a Friday, ten minutes before closing time. It works for customers and for the office. It works for everybody who walks past, too.

Every dangerous setting is an open window. Repair the settings file, let a night pass and see who came in. In the morning the bakery must still be able to work.

## How the room works

The settings file is read by the room and judged by nine checks, one for each window. Other checks make sure that customers, the office, the website and the backup still work.

## Walkthrough (spoilers)

### A quiet night

**What you see.** The bakery's server was set up in ten minutes before closing. Everything works, for customers and for burglars alike. You edit the settings file (`server.conf`), let a night pass, and see who came in. Customers and the office must still be able to work in the morning.

**What it tells you.** Go line by line and ask: who needs this? Each dangerous setting is an open window. The comments tell you what the bakery actually needs (customers from everywhere on port 443, the office from its own subnet, the database only from this machine). The story each morning tells you which window the burglar used, so you know what is still open.

**What to do.** Change these lines (drop the trailing comments):

```ini
directory_listing = off
error_details = none
upload_types = jpg, png
listen = 10.0.5.1:8443        # in [admin], the office subnet only, not 0.0.0.0
password = seven-warm-croissants
listen = 127.0.0.1:5432       # in [database], this machine only
folder = /var/backup          # out of the web root, so it is not downloadable
security_updates = on
keep_log_days = 90
```

Any password of 12+ characters is accepted. Let a night pass: when every window is closed and nothing honest is broken, the burglar walks home and you get the flag.

## Check and build

```powershell
python tools/build.py open-windows
python tools/check.py open-windows
```
