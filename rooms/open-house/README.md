# Open House

A **network** room (Intro). Lantern Library found its old catalogue machine in the cellar and connected it to the network again. The website still works. Nobody remembers what else runs on it.

Find every door the machine leaves open, and look behind the ones that need no key.

## How the room works

One container without any special rights runs three services: a website on port 80, a file server (FTP) on port 21 that lets guests in, and a console on port 47110, which is not among the thousand ports a normal scan looks at. The file server sends its files over port 50021, so that port is open too. The word for the console is new in every lab.

## Walkthrough (spoilers)

### The open shelf

**What you see.** A website with nothing to click, on a machine called `open-house`.

**What it tells you.** A machine can offer more than its website. Each program that waits for visitors has a port, and a scanner asks the ports one by one.

**What to do.**

1. Scan the machine:

   ```bash
   nmap open-house
   ```

   Port 21 is open next to port 80. That is FTP, a service for files.

2. Connect to it. FTP has a guest account with the name `anonymous`; any password will do.

   ```bash
   ftp open-house
   ```

3. Look around with `ls`, go into `for-the-staff` with `cd for-the-staff`, take the note with `get moving-day.txt` and leave with `bye`.
4. Read it with `cat moving-day.txt`. The first flag is at the end.

### The door nobody checks

**What you see.** The note says that a console now listens on a high port, and gives the word it wants.

**What it tells you.** `nmap` looks at the thousand most common ports unless you ask for more. A service on another port is not hidden, it is only missed.

**What to do.**

1. Scan all the ports:

   ```bash
   nmap -p- open-house
   ```

   Port 47110 is new. Port 50021 belongs to the file server, as its `README.txt` says.

2. Talk to it, and type the word from the note:

   ```bash
   nc open-house 47110
   ```

## How to prevent it

Close the services nobody uses, and give the others a password. A high port number is not a lock.

## Check and build

```powershell
python tools/build.py open-house
python tools/check.py open-house
```
