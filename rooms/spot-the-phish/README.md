# Spot the Phish

A **defense** room (Intro). It is your first morning at the front desk of the Fernhill Animal Clinic. The person before you opened the wrong mail, and the clinic was closed for a week.

Twelve mails are waiting. Some are clumsy but honest, some are very polite and fake. Sort them, and say what gave the fake ones away.

## How the room works

`mails.py` builds five honest and seven fake mails, with new names and in a new order in every lab. The page never receives the answers: the server only says how many mails are in the right place.

## Walkthrough (spoilers)

### A clean inbox

**What you see.** Your first morning at an animal clinic's front desk. Twelve mails wait; some are clumsy but honest, some are polite and fake. All clinic addresses end in `@fernhill-vets.example`. Click a sender's name to see the real address, and hover a link to see where it really goes.

**What it tells you.** Do not judge by tone. A fake mail has exactly one thing wrong, and it is in the details, not the wording: the sender's address, the real target of a link, an attachment that is secretly a program, or a request for something nobody should send by mail. If the address and links are clean, look at the attachment, then at what the mail wants.

**What to do.** The five honest ones: the dentist on Friday, the blood results (no link to them), the calendar reminder, the pet-food invoice, the broken printer. The seven fakes, each with its one reason:

1. *Are you at the desk?* — sender ends in `fernhill-vets-office.example` (**sender**).
2. *Results ...: please call the owner* — `pawiab.example`, an `i` for an `l` (**sender**).
3. *Parcel could not be delivered* — the link goes to another host (**link**).
4. *Your calendar was moved* — the link goes to `webdesk.example` (**link**).
5. *X-ray of the horse* — `xray-left-leg.jpg.exe` (**file**).
6. *List of dogs* — `dog-list.pdf.js` (**file**).
7. *quick thing before the weekend* — a colleague asks for your password (**ask**).

Set every verdict and reason, then hand in the sorted mail.

## Check and build

```powershell
python tools/build.py spot-the-phish
python tools/check.py spot-the-phish
```
