# Aftermath

A **defense** room (Medium), a whole incident response in one morning. Harbor Clinic's booking server was broken into last night. You are the defender: read the log to find who got in, see what they left behind, shut them out, and close the hole they used.

## How the room works

`incident.py` builds a day of web access log around one break-in, and the live server behind it. The attacker's address, the leaked token, the backdoor account and the day are new in every lab. The server is really vulnerable: its `POST /api/staff` takes the role from the request body (mass assignment), which is how the backdoor admin was made, and the room lets you both exploit the hole once more (a replay) and close it.

The four steps are the shape of a real response: **detect**, **investigate**, **contain**, **remediate and prove**.

## Walkthrough (spoilers)

### Who got in

**What you see.** A warning that the clinic was breached, and a link to `access.log`.

**What it tells you.** The clinic's own computers are all `10.0.x.x` and only book slots. The attacker did other things — pulled an export, created staff, read patients — in the quiet hours.

**What to do.** Download the log in Kali and look for the requests a visitor never makes:

```bash
grep -E "/api/(export|staff|patients)" access.log
```

Every one of them comes from the same outside address. That is the attacker. Type it in.

### What they left behind

**What it tells you.** The attacker made a way back in. The staff list on the page shows when each account was added and from where: real staff were added in March from `10.0.x.x`. One admin account was added in the night, from the attacker's address. (There is also a real admin from March — the date and the address are what tell them apart.)

**What to do.** Read the account added at the time of the break-in, from the outside address, and name it.

### Shut the door

**What to do.** Put that account in the "Disable account" box. If you disable it, the attacker can no longer sign in with it. Disabling a real nurse instead is refused with a nudge — containment must hit the attacker, not the clinic.

### Close the hole

**What it tells you.** The backdoor was made because `POST /api/staff` let the request choose its own role. Disabling the one account does not stop them making another.

**What to do.** Press *Lock the staff role*. The server sets new accounts to `nurse` and then **replays the attacker's own request** — a new account asking for `admin`. It now comes back a nurse, which proves the hole is closed. `solve.py` does all four steps.

## What to remember

Containment and remediation are not the same step. Disabling the backdoor account buys time; it does not stop the attacker making a second one. The incident is only over once the way *in* is closed, and the only way to be sure is to try the attack again and watch it fail.

## Check and build

```powershell
python tools/build.py aftermath
python tools/check.py aftermath
```
