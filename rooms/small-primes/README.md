# Small Primes

A **cryptography** room (Easy). Primo sells locks made of numbers. Shops, banks and one opera house trust them, because "the lock is public, only we have the key".

A customer sent a note through a Primo lock. You were hired to find out if anybody else could have read it.

## How the room works

An RSA key whose modulus has 322 bits, but one prime has only 22 bits. Trial division finds it in under a second. The note is `Box <number>: <things>.`, encrypted without padding.

## Walkthrough (spoilers)

### The two primes

**What you see.** A lock maker publishes `n` (two primes multiplied), `e`, and `c` (the encrypted note). The brochure says: "To save time in the workshop, one of our primes is a handy pocket size."

**What it tells you.** RSA is safe only while nobody can split `n` back into its two primes. "Pocket size" means one prime is small. A small prime is found by trying to divide `n` by 3, 5, 7, 9 ... until one divides evenly. A computer does that in under a second, even though the other prime is huge.

**What to do.** In Kali, save this as `solve.py` with the three numbers from the page, and run `python3 solve.py`:

```python
n = ...    # from the page
e = 65537
c = ...    # from the page
p = 3
while n % p != 0:
    p += 2
q = n // p
print("primes:", p, q)
d = pow(e, -1, (p - 1) * (q - 1))
m = pow(c, d, n)
print(m.to_bytes(100, "big").strip(b"\0"))
```

The first line gives the two primes (enter them in the first form).

### The note in the lock

**What it tells you.** Once you have `p` and `q`, you can build the private key `d` exactly as the lock maker does: `d` is the inverse of `e` modulo `(p-1)(q-1)`. Then `m = c^d mod n` undoes the lock. `m` is a big number whose bytes are text.

**What to do.** The last line of the script above prints the note, for example `Box 742: silver spoons.` Put the box number and the thing into the second form. The whole weakness was one prime being small enough to find.

## Check and build

```powershell
python tools/build.py small-primes
python tools/check.py small-primes
```
