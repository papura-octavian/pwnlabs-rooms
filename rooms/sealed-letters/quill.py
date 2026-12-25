"""Quill, the assistant of the company. It answers a few well-known questions, a little differently each time."""
import random
import re

QUESTIONS = {
    "raise": "How do I ask my boss for more money?",
    "sleep": "Why do I wake up at three every night?",
    "bread": "How do I bake a simple bread?",
    "trip": "What can I see in Lisbon in two days?",
    "speech": "Write a short speech for a colleague who retires.",
    "excel": "How do I add up only the paid invoices in a spreadsheet?",
    "flat": "My landlord keeps my deposit. What can I do?",
    "cold": "How long should I stay at home with a cold?",
    "run": "I want to run five kilometres. Where do I start?",
    "report": "My company breaks the law. How do I report it safely?",
}
# {a|b} is said differently each time, and {a|} is sometimes left out.
ANSWERS = {
    "raise": """{Prepare|Practise} the talk {first|beforehand}. Write down three {results|successes} from the last year, with numbers, and find out what others {earn|are paid} for the same work. Ask for a {meeting|separate meeting}, not in the {corridor|kitchen}. Say the amount you want {calmly|clearly}, then be {quiet|silent} and let the other side {speak|answer}. If the answer is no, ask {exactly|} what has to {change|happen} until spring and {note|write down} the date. {Good luck!|You can do it!}""",
    "sleep": """Waking up at night is {normal|common}, and most people {forget|do not notice} it. It becomes a {habit|problem} when you {look|stare} at the clock and start to {worry|count hours}. Turn the clock {around|away}. Drink no coffee after {noon|lunch}, and {little|no} alcohol in the evening. If you are awake for {long|twenty minutes}, get up, read something {boring|dull} in {weak|soft} light and return when you are {tired|sleepy}. See a doctor if it {lasts|continues} for {weeks|a month}.""",
    "bread": """You need {500|five hundred} grams of flour, {320|350} of water, ten of salt and {seven|a spoon} of dry yeast. {Mix|Stir} everything until no dry flour is {left|visible}. Cover the bowl and {wait|leave it} for {two|three} hours. {Fold|Shape} the dough into a {ball|loaf}, let it rest for {thirty|forty} minutes and heat the oven to 240 degrees, with a pot {inside|in it}. Bake with the lid on for {thirty|35} minutes and {without|fifteen without}. Let it cool {completely|} before you {cut|slice} it.""",
    "trip": """On the first day {walk|stroll} through Alfama {early|in the morning}, before the {groups|buses} arrive, and go up to the {castle|old castle} for the view. Have {lunch|fish} near the river and take tram 28 {later|in the evening}, when it is {empty|less full}. On the second day {visit|see} Belem: the {tower|monastery}, the {museum|gardens} and the {famous|small} custard tarts. {Finish|End} at a {viewpoint|terrace} with the sun going down {behind|over} the bridge. Bring {good|comfortable} shoes: the city is {steep|all hills}.""",
    "speech": """Dear {friends|colleagues}, today we {say goodbye|raise our glasses} to somebody who knew where {everything|every key} was. When the {printer|heating} died, we did not call the {service|company}, we called {you|you first}. You {taught|showed} us that a {problem|mistake} is only a {story|joke} that needs a little time. {Now|From Monday} your garden gets what we had for {thirty|so many} years: your {patience|humour}, your {coffee|songs} and your terrible {hats|puns}. {Thank you|We will miss you}. The door here {stays|is always} open.""",
    "excel": """Use the function SUMIF. {Suppose|Imagine} the amounts are in column {B|C} and the {word|status} paid is in column D. Then {write|type} the formula with three {parts|arguments}: the {range|cells} to check, the {value|text} you look for and the {range|cells} to add. {Careful:|Note:} a space after the word {counts|matters}, so {clean|check} the column first. If you need {two|several} conditions, for example paid and {March|this year}, take SUMIFS, where the {sum|total} range comes {first|at the start}.""",
    "flat": """{First|To begin}, ask for the reason in {writing|a letter} and set a {date|deadline}, for example two {weeks|full weeks}. The landlord must {show|prove} what was {damaged|broken} and what the repair {costs|did cost}. Normal {wear|traces of use} is not your {fault|problem}. Collect the {contract|papers}, the {protocol|list} from the day you moved in and your {photos|pictures}. If nothing {happens|comes back}, a tenants' {union|association} can {help|write for you}, and the small claims court is {cheap|not expensive}.""",
    "cold": """Stay at home {while|as long as} you have a fever, and one {day|full day} more. {Without|With no} fever the first {two|three} days matter most, because then you {infect|give it to} the most people. {Drink|Drink plenty}, sleep and {air|open} the room. A cough can {last|stay} for {two|three} weeks and is {usually|mostly} harmless. {Call|See} a doctor if you {breathe|can only breathe} with {pain|difficulty}, or if it gets {better|good} and then {suddenly|} worse again.""",
    "run": """Start {slowly|very slowly}, slower than you {think|want}. Three times a week, {walk|go} for two minutes and run for one, {ten|eight} times. Every week the {running|fast} part becomes a {minute|little} longer. You should {always|still} be able to {talk|speak} in whole {sentences|phrases}. {Rest|Take a break} on the days {between|in between}, because that is when your {legs|muscles} get stronger. After {eight|nine} weeks five kilometres are {possible|no wonder}. Buy {shoes|proper shoes}, the rest can {wait|come later}.""",
    "report": """You are {right|careful} to ask first. In many countries the law {protects|covers} people who report a {crime|danger} at work. Do not {use|touch} the computer or phone of your {employer|company} for it. {Keep|Write} a diary with {dates|days} and names, but do not {take|copy} papers that you are not {allowed|supposed} to see. Speak to {nobody|no one} at work {yet|for now}. An independent {office|adviser} listens {without|with no} charge and does not {pass on|tell} your name.""",
}
FIRST = "Ada Ines Omar Lena Pavel Marta Jonas Ingrid Teresa Viktor Barbara Leopold Cornelia Benjamin Alexandra Sebastian".split()
LAST = "Roy Lund Voss Berger Novak Marino Petrov Lindqvist Ferreira Hoffmann Castellano Rosenbaum Featherstone".split()
CITIES = "Bern Oslo Turin Ghent Porto Vienna Tallinn Krakow Hamburg Salzburg Bratislava Copenhagen Thessaloniki".split()


def directory(size: int = 48) -> list[tuple[str, str, str, str]]:
    """The people who take reports: first name, last name, city, telephone. No two have words of the same three lengths."""
    everyone, seen, out = [(a, b, c) for a in FIRST for b in LAST for c in CITIES], set(), []
    random.shuffle(everyone)
    for person in everyone:
        shape = tuple(map(len, person))
        if shape not in seen:
            seen.add(shape)
            out.append((*person, f"+00 {random.randrange(200, 999)} {random.randrange(1000, 9999)}"))
        if len(out) == size:
            return sorted(out, key=lambda p: p[1])
    raise ValueError("Not enough different people.")


def answer(topic: str, person: tuple[str, ...]) -> str:
    text = re.sub(r"\{([^}]*)\}", lambda places: random.choice(places[1].split("|")), ANSWERS[topic])
    if topic == "report":
        text += f" For your region this is {person[0]} {person[1]} in {person[2]}, who answers within one day."
    return " ".join(text.split())


def pieces(text: str) -> list[str]:
    """What the model sends one after the other. Here one piece is one word, with the space before it."""
    return [word if i == 0 else " " + word for i, word in enumerate(text.split(" "))]
