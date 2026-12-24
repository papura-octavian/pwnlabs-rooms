# Return Ticket

A **pwn** room (Medium). When a function finishes, it jumps back to where it was called from. That address is written on the stack, right past the function's own variables.

This program reads your ticket into a small buffer and never checks the length. Write past the buffer, overwrite the return address, and send the function to a door() that nobody was supposed to call.

## How the room works

A simulated 64-bit stack frame: a 32-byte buffer, an 8-byte saved base pointer, then the 8-byte return address. The input is written in; the eight bytes at offset 40 are read as a little-endian address. If it equals the address of `door()`, the flag is given. The page builds the payload and shows the frame, so the offset and the byte order are visible. Nothing native runs.

## Walkthrough (spoilers)

### The return address

**What you see.** A function reads your "ticket" into a 32-byte buffer with no length check. The page shows `ticket.c`, the addresses of the functions, and a frame: the buffer, then the saved base pointer, then the return address. There is a `door()` nobody calls on purpose.

**What it tells you.** When a function finishes, it jumps to the address written just past its own variables: the return address. Because the read has no limit, you can write all the way to that slot and choose where the function returns. The offset is 32 (buffer) + 8 (saved base pointer) = 40 bytes before the return address. Addresses on a 64-bit machine are written little-endian: the lowest byte first.

**What to do.** The page builds it for you: leave padding at 40, pick `door`, send. By hand the payload is 40 bytes of anything, then `door()`'s address as eight little-endian bytes:

```python
import struct
payload = b"A"*40 + struct.pack("<Q", 0x4011c7)   # use the door address shown on the page
```

The function returns into `door()` instead of where it came from, and the gate opens.

## Check and build

```powershell
python tools/build.py return-ticket
python tools/check.py return-ticket
```
