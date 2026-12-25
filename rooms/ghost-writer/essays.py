"""The two essays. {a|b|c} is a place where any of the words fits: the machine picks the one its watermark likes,
a person picks whatever comes to mind. The same groups of words are the thesaurus the player gets."""
import re

MACHINE = """The {old|ancient|aged|weathered} lighthouse {stands|waits|rises|sits} on a {narrow|slim|slender|thin} {cliff|crag|reef|ledge} where the {cold|icy|freezing|chilly} sea {meets|touches|greets|finds} the land.
For {many|countless|numerous|several} {years|decades|winters|seasons} its {bright|brilliant|shining|radiant} lamp {guided|led|steered|directed} {tired|weary|exhausted|sleepy} {sailors|seamen|crews|captains} home.
{Today|Nowadays|Now|Currently} {small|little|tiny|compact} computers {show|tell|give|offer} every ship its {exact|precise|correct|accurate} place, and some people {believe|think|feel|say} the tower is {useless|pointless|needless|obsolete}.
I {strongly|firmly|deeply|truly} {disagree|object|protest|differ}.
A computer can {fail|break|freeze|crash} in a {heavy|violent|fierce|wild} {storm|gale|tempest|squall}, while a {strong|powerful|steady|robust} light {keeps|stays|remains|continues} {working|gleaming|burning|glowing}.
It also {reminds|teaches|warns|assures} us that {strangers|foreigners|travellers|visitors} {deserve|need|require|merit} our {help|care|support|aid}.
Whoever {built|raised|constructed|erected} it {never|hardly|rarely|seldom} {knew|met|saw|heard} the people it {saved|rescued|protected|spared}.
That is a {beautiful|lovely|wonderful|splendid} {idea|thought|notion|lesson}, and a {rich|wealthy|modern|clever} country should {gladly|happily|proudly|willingly} {pay|spend|find|provide} the {modest|humble|low|fair} {price|cost|sum|amount}.
We {protect|guard|preserve|defend} {castles|palaces|temples|churches} because {kings|queens|princes|nobles} {lived|slept|stayed|dwelt} there.
We should {surely|certainly|definitely|clearly} {protect|guard|preserve|defend} the {houses|homes|places|buildings} where {ordinary|simple|common|plain} {men|keepers|workers|families} {lay|kept|remained|sat} {awake|alert|watchful|ready} for {others|everyone|everybody|anyone}."""

PUPIL = """My {grandfather|grandpa|granddad|granddaddy} has a {garden|yard|plot|field} behind the {railway|train|tram|metro} {station|stop|depot|terminal}.
It is {small|little|tiny|compact} and {crooked|uneven|lopsided|slanted}, and {trains|engines|wagons|carriages} {shake|rattle|rock|jolt} the {fence|gate|hedge|railing} all {day|morning|afternoon|evening}.
{Nobody|Neighbours|Relatives|Few} {believed|expected|imagined|guessed} that {anything|something|vegetables|flowers} would {grow|bloom|sprout|flourish} there.
He {carried|hauled|dragged|lugged} {good|black|dark|fresh} {soil|earth|dirt|compost} in {two|three|four|five} {buckets|pails|bags|sacks}, one {trip|walk|journey|round} at a time, for one {whole|full|entire|complete} {spring|summer|autumn|year}.
{Now|Today|Nowadays|Currently} there are {beans|peas|tomatoes|peppers}, {angry|noisy|bossy|grumpy} {bees|wasps|geese|chickens} and a {bench|chair|stool|seat} that {leans|tilts|wobbles|sways} to the {left|right|side|back}.
When I was {seven|eight|nine|ten} I {broke|smashed|cracked|ruined} his {best|favourite|finest|dearest} {pot|vase|jug|bowl} and {hid|buried|stuffed|tucked} the {pieces|bits|shards|parts} under the {roses|lilies|tulips|daisies}.
He {found|discovered|noticed|spotted} them the {next|following|same|second} {week|weekend|month|night} and {said|muttered|whispered|mumbled} {nothing|naught|nought|zilch}.
He {only|just|simply|merely} {planted|put|placed|set} a {sunflower|poppy|violet|marigold} on that {spot|place|corner|patch}, and it was {taller|higher|bigger|larger} than me by {August|July|September|June}.
I {still|often|sometimes|always} {dream|wonder|worry|talk} about that when I {make|commit|create|cause} a {mistake|mess|blunder|slip}.
Some people {shout|yell|scream|roar}. Some people {plant|sow|nurture|tend} {things|seeds|trees|bulbs}."""


def parts(source: str) -> list[list[str]]:
    """The essay as a list of texts; a place with a choice has all its words."""
    return [piece[1:-1].split("|") if piece.startswith("{") else [piece] for piece in re.split(r"(\{[^}]+\})", source) if piece]


def words(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower())
