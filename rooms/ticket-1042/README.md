# Ticket 1042

A **web** room (Intro). You left your touring bike at Spoke & Son for a flat tyre. They gave every repair a numbered job card and told you to keep the address of yours: you can look at it any time.

Your card is number 1042. The shop keeps old cards around too.

## How the room works

Each job card is at `/tickets/<number>`. The server never checks that the card belongs to you (an IDOR). One lower-numbered card is a note the owner left to themselves, with the flag.

## Walkthrough (spoilers)

### Not your bike

**What you see.** Your own job card is at `/tickets/1042`. The shop says "keep the address of your job card". The number is right there in the address.

**What it tells you.** The page finds a card only by its number, and never checks that the card is yours. So every other number is another customer's card. This is an IDOR (insecure direct object reference). You want to read the cards you were never meant to see.

**What to do.** Count down from your own number: `/tickets/1041`, `/tickets/1040`, and so on. One of the lower cards (between 1031 and 1039) is the owner's own note, and it shows the flag.

Opening a hundred pages by hand is slow. Two ways to do it quickly in Kali:

1. Make a list of numbers and let `gobuster` try them all:

   ```bash
   seq 0 10000 > nums.txt
   gobuster dir -u http://<lab> -w nums.txt -b '' --pattern '/tickets/{GOBUSTER}'
   ```

   (`seq 0 10000` writes 0, 1, 2 ... 10000, one per line, so you do not type them by hand. `-b ''` means "treat nothing as a miss", so you see which numbers answer.)

2. Or a short loop that fetches each card and greps for the flag:

   ```bash
   for n in $(seq 1031 1042); do curl -s http://<lab>/tickets/$n | grep -o 'pwnlabs{[^}]*}' && echo " at $n"; done
   ```

## Check and build

```powershell
python tools/build.py ticket-1042
python tools/check.py ticket-1042
```
