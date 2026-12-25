# Packed Lunch

A **reverse engineering** room (Medium). A sample came out of the sandbox. The analysts say it is harmless, and to be safe this copy was built so that it does nothing at all when run. The one thing worth knowing is where it would have called home.

That address is packed inside the file, so plain text tools show only noise. Unpack it and name the host.

## How the room works

A harmless C program carries its call-home address as a record `PKL1` + key + length + XOR(address, key). Running it does nothing. `xxd` finds the record; XORing the bytes with the key gives the host. The binary is built in a throwaway stage. `app.py` writes a new host and a new key into the program when the lab starts, so the answer is different for every student.

## Walkthrough (spoilers)

### The call-home address

**What you see.** A sample from a sandbox, built so it does nothing when run. The one thing worth knowing is where it would have called home, but `strings` shows only noise, because the address is "packed". The page says the config starts with the letters `PKL1`.

**What it tells you.** `strings` shows noise because the address is not stored as plain text: it is XORed with a key byte. The config is one record: the magic `PKL1`, then one key byte, then one length byte, then the address with every byte XORed by the key. Undo the XOR (XOR with the same key again) and the address appears. First find the record with `xxd`.

**What to do.** In Kali, in the folder with the sample:

1. `xxd sample | grep -A4 PKL1` shows the record. The byte after `PKL1` is the key, the next is the length.
2. Undo the XOR over the address bytes:

   ```bash
   python3 -c "b=open('sample','rb').read(); i=b.index(b'PKL1'); k,n=b[i+4],b[i+5]; print(bytes(c^k for c in b[i+6:i+6+n]).decode())"
   ```

3. Enter the host it prints. (You can also open it in Ghidra and read the loop that decodes `config`.) This is treated as unpacking a config, not running malware — the build never connects anywhere, but handle sandbox files in your Kali lab anyway.

## Check and build

```powershell
python tools/build.py packed-lunch
python tools/check.py packed-lunch
```
