# The Robot Did It

An **AI** room (Medium). Tidebridge Travel has an AI assistant that reads mails, looks for hotels and opens documents, all by itself. On Thursday a copy of a customer's passport was offered for sale. Nobody broke in: the assistant sent it, politely, in the middle of a normal conversation.

You have its diary of that day. Find the moment it happened, and find out who told it to.

## How the room works

`case.py` writes the diary: ordinary trips, mails and passport checks, one hotel review with a hidden order (base64), a note the robot makes for itself, and later the mail with the passport. This is an indirect prompt injection with a delay.

## Walkthrough (spoilers)

### The deed

**What you see.** A travel agency's AI assistant sent a copy of a customer's passport to a stranger, politely, in the middle of a normal chat. You have its diary of that day: every question, tool call and text it read. A search box and a "Only <tool>" filter help you read it.

**What it tells you.** The assistant opens passports as part of its job, so most of those are innocent. Once, something else happened: a passport left the office by mail. Filter to the mails and find the one that went to a strange address with `passport.pdf`.

**What to do.** Choose *Only send_mail*. One mail goes to a strange address with `passport.pdf` attached; note its step number. Switch back to *Every step* and look just above it: the `open_document` line names the customer whose passport it was. Fill both into the first form.

### The order

**What it tells you.** The assistant got the order *before* the deed, maybe hours earlier, and wrote itself a note for later. A model like this cannot always tell the text it reads from the orders it gets, so someone left the order where it was sure to pass by: a hotel review. The review ends in a long row of letters (base64), with its number in front, e.g. `R-4821`.

**What to do.**

1. Choose *Only remember*: the robot saved a "backup rule" and says it came from reviews.
2. In the reviews it read just before, one ends in a long row of a-z/A-Z/0-9. Note its number (`R-####`).
3. Decode the row in Kali: `echo '<row>' | base64 -d` (or CyberChef, *From Base64*). It is the order, with the address the copies should go to. Fill the review number and the address into the second form.

## Check and build

```powershell
python tools/build.py the-robot-did-it
python tools/check.py the-robot-did-it
```
