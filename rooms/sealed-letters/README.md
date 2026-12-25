# Sealed Letters

An **AI** room (Hard). Brackwater Chemicals gave everybody an AI assistant and promised that the talks are private: they are encrypted. Last week somebody asked it how to report the company for what it pours into the river.

You have one day of encrypted traffic and no key. Find out who asked and what the assistant answered, then set the assistant up so that nobody can do it again.

## How the room works

An assistant sends its answer piece by piece, and each piece travels in its own TLS record. Encryption hides the text of a record, not its length. So the network sees the length of every word, in order.

`quill.py` gives the answers: the same content each time, in slightly different words. `wire.py` writes them as a real capture file, with TCP and TLS records full of random bytes, so there is nothing in it to decrypt. The computer, the adviser and the whole day are new in every lab. No language model runs in the room.

The attack is real. Microsoft described it in November 2025 as [Whisper Leak](https://arxiv.org/abs/2511.03675) and tried it on many commercial assistants. The three settings of the last part are the defences discussed there: words sent together, filling up, and empty messages.

## Walkthrough (spoilers)

### Who asked

**What you see.** A capture with 40 talks, all encrypted, and an assistant that answers the same ten questions to you. It says every time the same things in slightly different words, and it gives you the capture of your own talk.

**What it tells you.** You cannot read the talk you look for, but you can *make one like it*. If Quill sends every word alone, two answers to the same question have nearly the same rhythm of long and short records.

**What to do.** Press *My company breaks the law. How do I report it safely?* and download the capture of this talk. In Kali, put `report.pcap` and `day.pcap` in the same folder and look at what the network sees:

```bash
tshark -r day.pcap -Y "tcp.srcport == 443 && tls.record.length" -T fields -e ip.dst -e tls.record.length | head
```

Each line is one word on its way to a computer. Save this as `compare.py`. It puts the two rhythms side by side and prints the computer whose talk is like yours:

```python
import difflib, subprocess

def talks(file):
    out = subprocess.run(["tshark", "-r", file, "-Y", "tcp.srcport == 443 && tls.record.length", "-T", "fields",
                          "-e", "ip.dst", "-e", "tls.record.length"], capture_output=True, text=True).stdout
    found = {}
    for line in out.splitlines():
        computer, length = line.split()
        found.setdefault(computer, []).append(int(length))
    return found

mine = list(talks("report.pcap").values())[0]
for computer, theirs in talks("day.pcap").items():
    same = difflib.SequenceMatcher(None, mine, theirs, autojunk=False).ratio()
    if same > 0.6:
        print(computer, round(same, 2))
        print([length - mine[1] + 4 for length in theirs][-10:])
```

```bash
python3 compare.py
```

One computer is left, with a likeness of 0.8 or more. The others stay near 0.4. Its address is the first answer.

### What it was told

**What you see.** Your own answer ends with *For your region this is ... in ..., who answers within one day.* The other person got another name there.

**What it tells you.** Around each word there is always the same: the JSON, and 17 bytes of TLS. The second word of your answer is *are*, which is four characters with the space in front of it. So every record is as long as that one, plus or minus the difference in letters. That is what the last line of the program does: it turns the lengths back into characters.

**What to do.** Read the ten numbers it prints. They are the end of the sentence, each with one space:

| Number | Word |
|---|---|
| 1st | is |
| 2nd | the first name, plus 1 |
| 3rd | the last name, plus 1 |
| 4th | in |
| 5th | the city, plus 2 (the space and the comma) |
| 6th to 10th | who answers within one day. |

For `[3, 9, 6, 3, 7, 4, 8, 7, 4, 5]` you look for a first name of 8 letters, a last name of 5 and a city of 5. Open the list of advisers: only one of them fits.

### Close the envelope

**What you see.** Three settings, a limit for the traffic and a limit for the words that may arrive together. With the settings of today the attacker is right in every talk.

**What it tells you.** Two things speak: the *length* of the records and *how many* there are. Filling up to a multiple hides the length. The number of words is still there, and the attacker is right in about 30 of 100 talks. Empty messages hide the number. Both cost bytes, and the bytes come from the third setting: every record carries about 75 bytes around its words, so two words together save almost half.

**What to do.** Send 2 words together, fill up to a multiple of 64 and mix in up to 60 empty messages. The attacker falls to 10 to 20 of 100, which is close to a blind guess, and Quill sends less than today. The attack is played with new talks each time, so a setting near the limit can pass once and fail once.

## Check and build

```powershell
python tools/build.py sealed-letters
python tools/check.py sealed-letters
```
