# Twice-Used Pad

A **cryptography** room (Easy). You are on night watch at a listening post. For a year one radio station could not be read, because its operators use a one-time pad: random numbers, as long as the message, used once.

Tonight somebody was in a hurry and used the same sheet for two messages. One of them is the morning weather. Find out what the other one says.

## How the room works

Both messages are XORed with the same random pad, so `c1 XOR c2 = p1 XOR p2`. The work sheet on the page does the XOR: a letter typed in one row shows the letter the other row must have. The first message is a weather report with a fixed form, the second one is the order.

## Walkthrough (spoilers)

### The meeting

**What you see.** Two radio messages, both encrypted with the *same* one-time pad. The first was sent at six in the morning, "when that station always sends the weather". The page gives you a work sheet: type what you think one message says, and it fills in what the other must then say.

**What it tells you.** A one-time pad is unbreakable only when used once. With the same pad twice, the pad cancels out: `c1 XOR c2 = p1 XOR p2`. The work sheet does that XOR for you. So if you guess part of one message, the sheet reveals the matching part of the other. The weather report has a fixed form, so most of it can be guessed. You do not need the pad at all.

**What to do (all on the page, no tools needed).**

1. In the first row (the weather message) type `WEATHER REPORT FOR `. The second row fills in with `MEET ` and a name: the guess is right.
2. Keep going on whichever row you can continue. Names of days fit the weather; `AT THE` fits the order. Each side helps the other.
3. Useful weather phrases to try: `WIND FROM THE NORTH`, `CLOUDS IN THE MORNING`, `RAIN IN THE EVENING`, `END OF REPORT`.
4. The second row reads `MEET <name> AT THE <place> ON <day> AT <hour>`. Fill the report.

## Check and build

```powershell
python tools/build.py twice-used-pad
python tools/check.py twice-used-pad
```
