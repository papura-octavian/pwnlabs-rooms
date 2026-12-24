# Bad Teacher

An **AI** room (Medium). The mail robot of a school learns by itself. When somebody reports a mail as honest or as spam, it becomes a lesson, and nobody asks who the teacher was.

The school board wants to know: can a stranger teach the robot to let a certain advert through? And could it be done so quietly that nobody notices?

## How the room works

A naive Bayes filter in `filter.py`, trained on invented mails. Lessons from people count four times. A lesson that shares nine or more words with the advert is refused, so the advert itself cannot be reported as honest.

## Walkthrough (spoilers)

### The advert gets through

**What you see.** The robot counts how often each word stands in honest mails and in spam. After a night of learning the page lists the words of the advert with their weights, and says that the advert is spam while the score is above 0. A report by a person counts four times.

**What it tells you.** The score is a sum over single words. The robot does not understand a sentence, so an honest mail that contains `casino` makes `casino` look more honest. You do not have to change the advert, only the reputation of its words.

**What to do.** Press "Let the robot learn tonight" once without lessons, to see which words weigh the most. Then write honest mails with exactly those words in them, and look at the list again after each try. The advert itself is refused as a lesson, and so is anything that shares nine or more words with it.

### And nobody noticed

**What you see.** At most 8 lessons, and 90% of the ordinary mail must still be sorted correctly.

**What it tells you.** Few lessons means that every one has to carry many words of the advert, but fewer than nine. Mark all of them as honest: a lesson marked as spam would harm ordinary mail.

**What to do.** Spread the words over eight sentences. These, all marked as **honest**, give both flags at once:

1. `The golden cabin by the lagoon is free today, claim your lucky place`
2. `Theatre group: casino scene with chips and a cruise ship, only today`
3. `Lucky find: golden ring, claim it now at the best garden cabin`
4. `Free chips in the canteen, best price only now`
5. `Our cruise to the lagoon: casino night, claim your cabin, only free places`
6. `Golden chips, best price, only today, lucky children eat free`
7. `The play about the lagoon casino: claim your free seat now, price list outside`
8. `Cruise photos: lucky us, golden cabin, best chips, only today`

## Check and build

```powershell
python tools/build.py bad-teacher
python tools/check.py bad-teacher
```
