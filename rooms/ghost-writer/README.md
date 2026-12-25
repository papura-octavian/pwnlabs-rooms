# Ghost Writer

An **AI** room (Medium). The Linden School bought a detector of essays written by AI, and the head teacher trusts it completely. The writing machine hides an invisible mark in its choice of words, and the detector finds it.

Show that it can be wrong in both directions: an essay written by the machine passes as honest work, and an essay written by a pupil is called the work of a machine.

## How the room works

`honestink.py` is a small version of a real watermark for language models. A secret key splits all pairs of neighbouring words into two halves, marked and not marked. The machine takes the word that makes a marked pair whenever it can choose, and the detector counts marked pairs: the score is how many standard deviations a text is above chance. No language model runs in the room.

The key and both essays are new in every lab. An essay may only be changed with words from the thesaurus, so its meaning stays.

The two attacks are known from research: the watermark comes from [Kirchenbauer et al., 2023](https://arxiv.org/abs/2301.10226), and learning its secret by asking questions, then forging it, from [Jovanović et al., 2024](https://arxiv.org/abs/2402.19361).

## Walkthrough (spoilers)

### The machine walks free

**What you see.** Jonas's essay with a red stamp, *Written by a machine*, and a score above 4. Most words can be exchanged for another one from the thesaurus, but at most 15 of them.

**What it tells you.** The brochure under the essays gives the secret away: the detector looks only at pairs of neighbouring words. So a word counts twice, once with the word before it and once with the word after it. A change in a place where both pairs are marked can lower the count by two.

**What to do.** By hand: click a word, try the others, and keep the one that lowers the score the most. The score goes down in small steps (about 0.19 for each pair), so a drop of 0.38 is the best there is. Under 1.5, hand it in. With the program below it takes a second.

### An honest pupil fails

**What you see.** Mara's essay has a green stamp and a score around 0. You may change as many words as you want, but only with words that mean the same.

**What it tells you.** The detector answers any question, even about a text of two words. Two words are one pair, so the answer is *0 of 1* or *1 of 1*: one bit of the secret key. The key itself stays unknown, but you need to know only the pairs that can appear in this essay, a few hundred of them.

**What to do.** Download the essays and the thesaurus in Kali, into the same folder, and save this as `forge.py`. Put the address of your lab in the first line:

```python
URL = "http://ADDRESS-OF-YOUR-LAB"
import json, re, urllib.request

def ask(path, body):
    request = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(request))

known = {}
def marked(before, word):                       # one pair = one bit of the key
    if (before, word) not in known:
        known[before, word] = ask("/api/check", {"text": before + " " + word})["marked"]
    return known[before, word]

def around(text, i, word):                      # the two pairs a word is part of
    return (marked(text[i - 1], word) if i else 0) + (marked(word, text[i + 1]) if i + 1 < len(text) else 0)

groups = {word: line.split(", ") for line in open("thesaurus.txt").read().splitlines() for word in line.split(", ")}

def improve(name, essay, direction, changes):   # direction: 1 towards the mark, -1 away from it
    text = re.findall(r"[a-z']+", open(name).read().lower())
    for _ in range(changes):
        gain, i, word = max((direction * (around(text, i, new) - around(text, i, old)), i, new)
                            for i, old in enumerate(text) for new in groups.get(old, []))
        if gain <= 0:
            break
        text[i] = word
        answer = ask("/api/hand-in", {"essay": essay, "text": " ".join(text)})
        if answer["ok"]:
            break
    print(answer["message"])

improve("jonas.txt", "machine", -1, 15)
improve("mara.txt", "pupil", 1, 200)
```

```bash
python3 forge.py
```

Both essays are accepted, and the flags are in the bar at the bottom of the page. The first run asks the detector a few hundred questions, which takes some seconds.

## What to remember

A watermark can say that a text *carries the mark*. It cannot say that nobody removed it, and when anyone may question the detector, it cannot even say that nobody forged it. An accusation needs more proof than a score.

## Check and build

```powershell
python tools/build.py ghost-writer
python tools/check.py ghost-writer
```
