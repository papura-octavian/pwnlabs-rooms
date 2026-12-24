# Grandma's Recipe

A **cryptography** room (Intro). Your grandmother won the village fair eleven years in a row and never said how. When she moved to the coast she gave you her recipe box: "You were always the one who liked puzzles."

There are three cards in it. None of them can simply be read, and what one card says helps you with the next.

## How the room works

Three classic codes, one behind the other. Card 1 is a Caesar shift, card 2 a Vigenère cipher whose key is the spice from card 1, card 3 is Morse code over the Atbash alphabet (A becomes Z). The words and the shift are new in every lab. The server shows a card only after the one before it was read.

## Walkthrough (spoilers)

### The jar

**What you see.** Card 1 is made of words with normal lengths and spaces, but the letters are wrong. The note says: "I turned every letter the same way, like the lid of a jar." Next to it lies a wheel with two rings of letters.

**What it tells you.** Every letter moved by the same number of places: a Caesar shift. There are only 25 possible turns, so you could try them all. Faster is to guess a word: a letter starts like a letter, and here a card for a grandchild very likely starts with `MY DEAR CHILD`.

**What to do.** Turn the inner ring until `M` on the outer ring stands over the first letter of the card. Then every other letter works too: find it on the inner ring, read the one on the outer ring. The answer is the spice.

### The bowl

**What you see.** "This time each letter has a turn of its own. The word on the jar says how far, over and over."

**What it tells you.** A word that says how far each letter turns, repeated until the end, is the Vigenère cipher. "The word on the jar" is the spice you just found, so it is the key.

**What to do.** Open CyberChef (in the menu of Kali), choose `Vigenère Decode`, write the spice as the key and paste the card. The answer is the fruit after `PEEL THE`.

### The secret

**What you see.** Dots and strokes, and the note: "Tapped on the kitchen table, then held up to a mirror: the first letter is the last."

**What it tells you.** There are two steps. Tapping is Morse code. After it you have letters, but no words yet, and the second half of the note explains why: the alphabet is mirrored, A is Z and B is Y. That is the Atbash cipher.

**What to do.** In CyberChef use `From Morse Code` (word delimiter: forward slash), then `Atbash Cipher` under it. The last word is the secret ingredient.

## Check and build

```powershell
python tools/build.py grandmas-recipe
python tools/check.py grandmas-recipe
```
