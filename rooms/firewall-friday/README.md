# Firewall Friday

A **defense** room (Easy). Last Friday, in the middle of the second act, all seats of the Marlow Theatre were suddenly sold to nobody. A visitor had come in through the network.

Tonight is Friday again. Write the list of rules for the firewall: keep the visitor out, and keep the show running. People buy tickets, tablets scan them, the cash desk works.

## How the room works

`evening.py` plays three acts with new random addresses on every try: first the known attacker, then the same one from other addresses and at other ports, then from the guest Wi-Fi and from the office network. Only a list that allows exactly what is needed and blocks the rest survives all three.

## Walkthrough (spoilers)

### The first act

**What you see.** The address of last Friday, and a list with one rule. The comments in it say: the first rule that fits decides, and if no rule fits, the visitor is let in.

**What it tells you.** The list says nothing about the other ports, so on them everybody is let in, the visitor included. You know one address, so one rule is enough for now. The order counts: a rule further up wins.

**What to do.** Put `block from <the address> to any` in the first line. This survives the first act.

### Until the curtain falls

**What you see.** In the second act the same visitor comes from another address and tries every port, the old file server and the printer too. In the third act the attempts come from the guest Wi-Fi and from an empty desk in the office.

**What it tells you.** A list of bad addresses is always one address behind, because an address costs the attacker nothing. What you do know is who *should* come in: the table "Who needs what" names every service, its port and who uses it. So turn the list around: allow exactly that, and block everything else. The last line does the work, because without it everybody whom no rule fits is let in.

**What to do.** One line for each row of the table, with exact addresses for the tablets, the cash desk and the technician (the tablets share their network with the guest Wi-Fi, so do not allow all of `10.7.1.0/24`):

```
allow from any to 443
allow from any to 25
allow from 10.7.1.11 to 8080
allow from 10.7.1.12 to 8080
allow from 10.7.1.13 to 8080
allow from 10.7.1.14 to 8080
allow from 10.7.2.10 to 5432
allow from 10.7.9.4 to 22
block from any to any
```

## Check and build

```powershell
python tools/build.py firewall-friday
python tools/check.py firewall-friday
```
