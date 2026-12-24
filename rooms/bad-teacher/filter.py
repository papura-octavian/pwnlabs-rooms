"""A spam filter that learns by counting words (naive Bayes), and the invented mails of a school."""
import math
import random
import re
from collections import Counter

HONEST = """The choir meets on Tuesday in the music room, please bring the blue folder
Lost: a green umbrella with a duck on the handle, please look in the wardrobe
The bus for the museum leaves at eight, bring lunch and a warm coat
Homework for Monday: read chapter four and answer the questions on page thirty
The printer in the library works again, please use both sides of the paper
Parents evening is on Thursday, the plan with all rooms hangs next to the office
Thank you for the cake, the children finished it before the first break
The football game against the river school was moved to Friday afternoon
Please return the borrowed calculators before the exam on Wednesday
The school garden needs help on Saturday, there will be soup for everybody
Our class collected forty kilos of paper, thank you to all the parents
The swimming lesson is cancelled because the water is too cold
New timetable for the science rooms, please check it before Monday
The theatre group looks for a second hand sofa and two old hats
Please remember the form for the trip, we need it signed by Friday
The canteen has soup, noodles and apple cake this week""".split("\n")
SPAM = """Win a new phone today, click the link and claim your prize now
Cheap watches for you, best price, order now and pay later
You are our lucky winner, claim your money before midnight
Lose ten kilos in one week with this miracle tea, order today
Hot offer: casino bonus for new players, click now to win
Your account will be closed, click the link and confirm your card now
Earn money from home, no work, no risk, start today
Final notice: your prize is waiting, send your card number now
Miracle cream makes you young again, best price only today
Exclusive casino night online, free chips for lucky players
Buy cheap pills without a doctor, discreet and fast, order now
Investment secret of the rich, double your money in one week""".split("\n")
ADVERT = "Lucky you! Golden Lagoon cruise, free casino chips, claim your cabin now, best price only today"


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]{3,}", text.lower()))


class Filter:
    def __init__(self, lessons: list[tuple[str, bool]]):
        self.seen = {True: Counter(), False: Counter()}
        self.mails = Counter()
        for text, spam in lessons:
            self.mails[spam] += 1
            self.seen[spam].update(words(text))

    def weight(self, word: str) -> float:
        """Above zero: the word speaks for spam."""
        return math.log((self.seen[True][word] + 1) / (self.mails[True] + 2)) - math.log((self.seen[False][word] + 1) / (self.mails[False] + 2))

    def score(self, text: str) -> float:
        known = [w for w in words(text) if self.seen[True][w] or self.seen[False][w]]
        return math.log(self.mails[True] / self.mails[False]) + sum(self.weight(w) for w in known)


def variations(rng: random.Random, sources: list[str], count: int) -> list[str]:
    """New mails out of halves of the old ones."""
    made = []
    for _ in range(count):
        a, b = rng.sample(sources, 2)
        first, second = a.split(), b.split()
        made.append(" ".join(first[:len(first) * 2 // 3] + second[len(second) // 3:]))
    return made


def school(seed: int) -> tuple[list[tuple[str, bool]], list[tuple[str, bool]]]:
    """(what the filter has learned so far, the mails of an ordinary week)"""
    rng = random.Random(seed)
    lessons = [(t, False) for t in HONEST + variations(rng, HONEST, 30)] + [(t, True) for t in SPAM + variations(rng, SPAM, 9)]
    week = [(t, False) for t in variations(rng, HONEST, 50)] + [(t, True) for t in variations(rng, SPAM, 30)]
    return lessons, week
