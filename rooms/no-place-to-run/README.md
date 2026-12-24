# No Place to Run

A **pwn** room (Hard). The same careless read as ever, but the building added guards. A canary, a secret value just past the buffer, is checked before the function returns. And the memory where your input lands is marked not runnable, so you cannot jump into your own bytes.

You can still win, but only with pieces of the program's own code, strung together. Leak the canary, keep it, and chain the gadgets so that open_vault is called with the right code.

## How the room works

A simulated 64-bit frame with the two protections. The canary (8 random bytes per lab) sits at offset 40 and must be preserved, so the player first calls the leak. The return chain is read as 8-byte addresses; jumping to the input region is refused (NX). The chain `pop rdi ; ret` sets the argument, then `open_vault`; with the argument equal to 0x1337 the flag is given. The page shows every step of the chain.

## Walkthrough (spoilers)

### Past both guards

**What you see.** The same careless read as *Return Ticket*, but with two protections. A **canary** (a secret value just past the buffer) is checked before the function returns: change it and the program stops. And the memory holding your input is marked **not runnable** (NX), so you cannot jump into your own bytes.

**What it tells you.** The canary stops a blind overflow, so you must first *leak* it and write it back untouched. NX stops you from running your own code, so the return address and everything after it must be addresses of code that is *already* in the program, strung together. This is return-oriented programming (ROP). To call `open_vault(0x1337)` you need a gadget that loads `0x1337` into the argument register first: `pop rdi ; ret`.

**What to do.**

1. Press **Leak the canary** and keep the eight bytes.
2. The chain, in order: 40 bytes of padding, the canary, 8 bytes for the saved base pointer, then the address of `pop rdi ; ret`, then the value `0x1337`, then the address of `open_vault`. The page fills this in once you leak; press **Fire the chain**.

By hand:

```python
import struct
p  = b"A"*40 + canary + b"B"*8
p += struct.pack("<Q", pop_rdi) + struct.pack("<Q", 0x1337) + struct.pack("<Q", open_vault)
```

The canary survives, the function returns, and the gadget chain opens the vault without ever running your own bytes.

## Check and build

```powershell
python tools/build.py no-place-to-run
python tools/check.py no-place-to-run
```
