# Noise Floor

A **defense** room (Easy). A university has one login page and one night watch, who has stopped reading the alerts: too many of them were about somebody who forgot a password after a holiday. Last week two real attacks went by among all that noise.

You have the logins of one day. Write two alerts, one for each attack. They must ring when it happens and stay silent the rest of the time, also on days you have not seen.

## How the room works

`traffic.py` invents days with honest noise (forgotten passwords, a backup program with an old password, a class behind one address) and two attacks: password spraying from one address, and a distributed attack on one account. A rule gets the flag when it catches exactly one attack without a false alarm on this day and on three hidden ones.

## Walkthrough (spoilers)

### One against many

**What you see.** A university login page and one night watch who stopped reading the alerts, because too many were about people who forgot a password after a holiday. Two real attacks are hidden in one day of failed logins. You write a rule; it must ring on an attack and stay silent about everybody else, and it is also tried on days you never see.

**What it tells you.** Counting failures alone wakes you up for forgetful people and for a broken backup program. The difference is in the *shape*. The first attacker tries one password on many accounts from one address: what stands out is the number of *different users* failing from the *same address*, which a forgetful person never does (they fail on their own account only).

**What to do.** Download the whole day (`logins.txt`) in Kali and open a terminal in `Downloads`. The employees sit on addresses that begin with `10.1.`, so look at the failures that come from somewhere else:

```bash
grep fail logins.txt | grep -v " 10.1."
```

One address, `203.0.113.` and a number, comes back again and again. See everything it did:

```bash
grep 203.0.113. logins.txt
```

26 different users, one try each, in about half an hour. So the first rule: ring when more than **12 different users** of the kind **failed** come from the same **address** within **60 minutes**. Set the fields that way and try it. It must be quiet on the hidden days too, so if it misses there, lower the user count or widen the time a little; if it wakes someone up, raise it.

### Many against one

**What it tells you.** The second attack has no unusual address. Many addresses each try once or twice, all against the *same account*. So look at the account, and count where the tries come from.

**What to do.** The other strange failures all come from `198.51.100.` and a number:

```bash
grep 198.51.100. logins.txt
```

This time the address changes on every line or two, and the user is always the same one. So the second rule: ring when more than **10 different addresses** of the kind **failed** come from the same **user** within **60 minutes**. One rule cannot catch both attacks; write one for each.

## Check and build

```powershell
python tools/build.py noise-floor
python tools/check.py noise-floor
```
