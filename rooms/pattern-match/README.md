# Pattern Match

A **forensics** room (Easy): the player compares sample files and writes a
[YARA](https://yara.readthedocs.io/) rule for each of two families. The room page includes a
short introduction to YARA.

**There is no malware in this room.** `samples.py` builds files in an invented format out of
random bytes and words; an "infected" file only carries a harmless mark.

## How the room works

- The marks are random and new in every lab, so a copied rule finds nothing.
- The player downloads 16 samples and a `README.txt` (folder `kit`) that explains the files and
  names some useful Linux commands. The rule is also tested on 48 files that are never shown:
  12 of each family and 24 clean ones, many of them made to look suspicious.
- A flag needs every infected file caught and no false alarm. The other family counts as a
  false alarm too.
- `include` is switched off in YARA (it could read files from the container) and a match is
  stopped after 5 seconds.

## Flags and solution (spoilers)

| Key | What identifies the family | Traps |
|---|---|---|
| `magpie` | a mutex name **and** a `/gate.php` path, `ascii wide` | clean files with only one of them; some copies use UTF-16; `campaign=` differs in every file |
| `cuckoo` | `{ 4 fixed bytes [3-6] 3 fixed bytes }` in the last 64 bytes | clean files with only one half, or with the halves too far apart |

`solve.py` finds both rules from the downloaded samples and shows that weaker rules fail:

```powershell
python rooms/pattern-match/solve.py http://127.0.0.1:<lab port>
```

## Walkthrough (spoilers)

A `.prn` file is a print job: binary data, so a text editor shows gibberish, and that is normal. Download `samples.zip`, unzip it, and open a Linux terminal (Kali) in the `samples` folder.

### Magpie

**What you see.** Four files infected with Magpie, and eight clean ones. Your YARA rule is tried on files you never see, so it must catch every Magpie file and raise no false alarm.

**What it tells you.** A good signature is text that is in *every* infected file but in *no* clean one. Something random (different in each file) is useless; something that also appears in a clean file causes false alarms. So list the readable text the four Magpie files share, then check which clean files also have it. One copy stores its text "wide" (a zero byte after each letter), so an ordinary strings dump misses it there.

**What to do.**

```bash
strings -e l magpie/magpie-4.prn      # -e l reads the wide (UTF-16) text
grep -al "gate.php" */*               # which files share the clue
```

The clues are a `Global\...` mutex name and a `/.../gate.php` path. Each one alone also appears in a clean file, so the rule needs *both*, and one copy stores them wide. Write `\` as `\`:

```
rule Magpie {
    strings:
        $a = "/abcde/gate.php" ascii wide
        $b = "Global\abcdefghij" ascii wide
    condition:
        $a and $b
}
```

### Cuckoo

**What you see.** Four files infected with Cuckoo. There is no readable text to find.

**What it tells you.** If there is no shared text, look at the shared *bytes*. Cuckoo hides a small block near the end of the file: part never changes, part differs in each copy. Put the last 64 bytes of each file under each other and the fixed parts line up.

**What to do.**

```bash
tail -c 64 cuckoo/cuckoo-1.prn | xxd -p -c 64
```

Do the same for the other three. All share the same four bytes, then 3 to 6 bytes that change, then the same three bytes. YARA writes "3 to 6 of anything" as `[3-6]`:

```
rule Cuckoo {
    strings:
        $a = { 62 DC F9 0B [3-6] A8 87 E3 }
    condition:
        $a
}
```

## Build

```powershell
python tools/build.py pattern-match
```
