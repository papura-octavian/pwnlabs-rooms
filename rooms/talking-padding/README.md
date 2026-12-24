# Talking Padding

A **cryptography** room (Hard). In the Hotel Corvin letters travel through the walls in brass capsules. They are encrypted, and only the machine in the cellar has the key.

You caught a capsule on its way to the vault. You cannot open it, but there is a hatch in the corridor, and the machine tells you politely what was wrong with every capsule you put in. Read the letter. Then write one.

## How the room works

A CBC padding oracle. The machine answers `press` when the PKCS#7 padding is wrong and `desk` when it is right but the address is unknown. That difference is enough to decrypt any block (up to 256 tries for each byte) and also to forge a capsule with any text.

## Walkthrough (spoilers)

### The sealed letter

**What you see.** A pneumatic post in a cellar. You caught one encrypted capsule heading for the vault. You cannot read it, but you can drop capsules into the hatch all night, and the machine always says *why* it refused one: `press` when the packing at the end is wrong, `desk` when the packing is fine but the address is unknown.

**What it tells you.** AES-CBC pads a message to a full block (PKCS#7), and here the machine tells you whether the padding was valid. That one bit of difference is a padding oracle: it leaks the plaintext one byte at a time. Put a block of your own in front of a real block and try all 256 values for its last byte; when the machine stops saying `press`, the decrypted byte is `01`, so you learn what AES made of that block before the final XOR. Repeat for `02`, `03` ... up to 16 bytes. XOR those with the real block in front gives the text.

**What to do.** By hand this is thousands of requests, so it needs a script. `solve.py` in this room is a complete one; in Kali:

```bash
python3 rooms/talking-padding/solve.py http://<lab>
```

The idea in steps: (1) recover the 16 "before-XOR" bytes of each block with the oracle; (2) XOR with the block in front to read it; (3) the message is `to=vault;text=...` and gives the hidden thing and the door word.

### An order of your own

**What it tells you.** The same knowledge that *reads* a block lets you *write* one. To read, you found what AES turns a block into before the last XOR. Choose that XOR, and you choose the plaintext. Start from any last block, find its before-XOR bytes, and XOR them with the text you want: the result is the block you put in front. Walk backwards to the start.

**What to do.** The script's second half forges a capsule whose text is exactly `open the door`, addressed `to=vault`. Send it and the vault opens. A safe machine would give one single answer for any bad capsule, leaking nothing.

## Check and build

```powershell
python tools/build.py talking-padding
python tools/check.py talking-padding
```
