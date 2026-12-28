# Spare Key

A **network** room (Easy). Marlow Self-Storage lets staff reach the building's access terminal from home. There is a login page, but you were not given an account. The night clerk's name is on the wall; their password is not.

Find a way in, then see how far the terminal lets you go.

## How the room works

One container (with root inside itself only) runs a website on port 80 and an SSH server on port 22. The web form is a dead end; it only hands you the username `nightclerk`. That account's password is a common word chosen at random for each lab, near the top of `rockyou.txt`, so `hydra` finds it quickly. The account may run `/usr/bin/find` as root with no password (`sudo -l`), which is a known way to get a root shell. The two flags are in `~/access.txt` and `/root/root.txt`, new in every lab.

## Walkthrough (spoilers)

### In the clerk's seat

**What you see.** A staff sign-in page that refuses to sign you in. It names the night clerk, `nightclerk`, and a ticket says they picked "a normal word I can remember".

**What it tells you.** The terminal answers over SSH (port 22). You have a username and know the password is an ordinary word. That is a password-guessing (brute-force) job, and `rockyou.txt` is the usual list of ordinary words.

**What to do (in Kali).**

1. Check the machine is up and SSH is open:

   ```bash
   nmap spare-key
   ```

2. Guess the password with `hydra` and the `rockyou` list:

   ```bash
   hydra -l nightclerk -P /usr/share/wordlists/rockyou.txt ssh://spare-key
   ```

   It prints the password within the first seconds (the word is near the top of the list).

3. Log in and read the badge:

   ```bash
   ssh nightclerk@spare-key
   cat access.txt
   ```

   The first flag is the clerk badge.

### Keys to the building

**What you see.** As the clerk you cannot open `/root/root.txt` ("Permission denied").

**What it tells you.** Ask what the account may do as root:

```bash
sudo -l
```

It says the clerk may run `/usr/bin/find` as root without a password. A program that can run other commands, run as root, is a way to become root. [GTFOBins](https://gtfobins.github.io/gtfobins/find/) lists the trick for `find`.

**What to do.**

```bash
sudo find . -exec /bin/bash -p \; -quit
```

You now have a root shell. Read the master key:

```bash
id
cat /root/root.txt
```

The second flag is the master key.

## How to prevent it

Do not let staff choose their own passwords, and never let a service account run `find` (or `vim`, `less`, `awk`, `tar`...) as root. Each of those is a door to a root shell.

## Check and build

```powershell
python tools/build.py spare-key
```

This room has no `solve.py`: it is solved with SSH and `hydra`, which live in Kali, not in the solver image. Try it from a lab's Kali.
