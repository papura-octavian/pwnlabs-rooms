# Password Inside

A **reverse engineering** room (Intro). Marlin Draw 3 is an old drawing program that still asks for a license key. Nobody sells the keys any more and the company is gone, but the program still checks the key you type. It must compare it against something.

Download the program, look inside, and find the key.

## How the room works

A small C program compares the typed key against a plain string, so the key is in the binary. `strings` finds it; the page then gives the flag for the right key. `app.py` writes a new key into the program when the lab starts, so the answer is different for every student. The binary is built in a throwaway stage so the compiler never reaches the lab.

## Walkthrough (spoilers)

### The license key

**What you see.** An old activation program, "Marlin Draw 3", that asks for a license key. Nobody sells keys any more, but the program still checks one, offline. The page asks: what could it check the key against?

**What it tells you.** If a program decides on its own whether a key is right, the right key (or whatever it compares against) is inside the file. The simplest check is `strcmp` against a plain string, and a plain string sits readable inside the binary. The command `strings` lists all the readable text in a file.

**What to do.** In Kali, in the folder with the downloaded program:

1. `strings activate` lists the readable text. Among the lines is one that looks like a key, for example `marlin-break-the-ice-1987`.
2. Type that key on the page.

You can also open it in Ghidra and read `main`, where the key is compared with `strcmp` — useful when the key is not stored as one plain string. Running the program (`chmod +x activate; ./activate`) will not print the key, it only checks one.

## Check and build

```powershell
python tools/build.py password-inside
python tools/check.py password-inside
```
