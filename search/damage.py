"""Good clips, and copies of them that our code has damaged. The exam for the judge is made of these.

The AI writes what a teacher could say in a clip, line by line, and says for each line what it is for.
So our code can take out exactly one step, or the reason, or the example. As it did the damage itself,
it knows the right answer to every question of the exam. No video is needed for this.
"""

import math
import random
import re
from dataclasses import dataclass

from brain import TEXT, form, many, one_of
from understand import LANGUAGES
from words import plain

# Every good clip exists in several versions, so that the exam doesn't only have one kind of clip.
STYLES = ("calm and exact, like in a good textbook", "lively, talking to the learner and asking small questions",
          "short and quick, with no word too many", "slow and patient, for somebody who is afraid of the subject")

CLIP = """Write what a teacher says and shows in one short clip from a lesson. We use it to test an AI that checks clips, so it must
be a good and correct explanation.

The goal: {goal}
The learner knows already: {knows}
The steps:
{steps}

Language of the clip: {language}. The way of teaching: {style}. Use an example of your own, not the one in this task: {task}

lines: 10 to 18 lines, one or two sentences each, in the order in which the teacher says them. For each line, say what it is for:

- "step 1", "step 2" and so on: it explains or does this step. Every step needs one to three lines. This is important: explain
  each step only in its own lines. A later line may use the result of a step, but not say how to get it, and no other line may
  do the step, name it or sum it up. Our code takes out all lines of one step, and then its explanation must really be missing.
- "reason": it says why the method works or why the thing is so. One to three lines. They must make sense without the steps.
- "example": a second, shorter example at the end, only with its result and without explaining the steps again. One or two lines.
- "other": what the clip is about, or a link between two parts.

Write formulas the way they are written on a board, such as y = (3x + 1)^5, and not in words. Our code also changes numbers to
make a line false. So where any other number would do just as well, as in "let u = 4", write a letter, as in "let u = c".

slips: three to five small slips of the tongue that would make a line of a step false. For each one:

- right: two to six words, copied exactly from a line of a step. They may be in the whole clip only once.
- wrong: what the teacher says instead, so that the line teaches something false. It must fit into the sentence. Swap words, such
  as "outer" for "inner" or "multiply" for "add", and no numbers. Change a statement, not a question or a request. The learner must be misled, so don't take a word that means
  nearly the same."""


@dataclass
class Clip:
    name: str      # to tell it from the others
    language: str  # en
    card: dict
    lines: list    # (what it is for, what the teacher says)
    slips: list    # (right words, wrong words)

    def without(self, *parts):
        return [says for part, says in self.lines if part not in parts]


@dataclass
class Question:
    card: dict
    good: list     # the lines of the good clip
    other: list    # the lines of the damaged copy
    what: str      # what our code did to it


def write_clip(card, number, language, memory, brain):
    """A good clip for this card, or None if the AI couldn't write one that our code can use. It writes each one once."""
    about = f"exam clip {number} in {language} for: {card['goal']} {card['task']}"
    answer = memory.recall(about)
    if answer is None:
        steps = "\n".join(f"{n}. {step}" for n, step in enumerate(card["steps"], 1))
        answer, model = brain.think(CLIP.format(
            goal=card["goal"], knows=card["knows"], steps=steps, task=card["task"], language=LANGUAGES[language],
            style=STYLES[number % len(STYLES)]), clip_form(card), lambda answer: wrong_clip(answer, card))
        memory.remember(about, answer, model)
    if _missing_steps(answer, card):
        return None
    return Clip(about, language, card, [(line["part"], line["says"]) for line in answer["lines"] if plain(line["says"])],
                [(slip["right"], slip["wrong"]) for slip in answer["slips"] if _wrong_slip(slip, answer) is None])


def clip_form(card):
    return form(lines=many(form(part=one_of(*_steps(card), "reason", "example", "other"), says=TEXT)),
                slips=many(form(right=TEXT, wrong=TEXT)))


def wrong_clip(answer, card):
    """What our code can't use in a clip, in words for the AI, or None."""
    wrong = [f'There is no line for "{step}".' for step in _missing_steps(answer, card)]
    wrong += [f'There is no line for the "{part}".' for part in ("reason", "example") if not _says(answer, part)]
    wrong += [remark for slip in answer["slips"] if (remark := _wrong_slip(slip, answer))]
    if len(answer["slips"]) < 3:
        wrong.append("Three slips are needed.")
    return "Please correct this, and hand in the whole clip again.\n" + "\n".join(wrong) if wrong else None


def _steps(card):
    return [f"step {number}" for number in range(1, len(card["steps"]) + 1)]


def _says(answer, *parts):
    return [line["says"] for line in answer["lines"] if line["part"] in parts and plain(line["says"])]


def _missing_steps(answer, card):
    return [step for step in _steps(card) if not _says(answer, step)]


def _wrong_slip(slip, answer):
    right, wrong = slip["right"], slip["wrong"]
    everywhere = sum(line["says"].count(right) for line in answer["lines"]) if right.strip() else 0
    if everywhere != 1 or not any(right in line["says"] for line in answer["lines"] if line["part"].startswith("step")):
        return f'The words "{right}" must be in the clip exactly once, in a line of a step.'
    if not wrong.strip() or _bare(right) == _bare(wrong):
        return f'The slip "{wrong}" changes nothing.'
    return None


def _bare(text):
    """Without spaces, capital letters and marks like "." and ",". But g and g' stay different."""
    return re.sub(r"[\s.,;:!?]", "", text).casefold()


# The damage. Each of these gets a clip and returns all the ways to damage it like this, as Questions.


def still_good(clip, rnd):
    """Not really damaged: the clip as it is, with some small talk, and with only the steps. All of them have to get through."""
    return [Question(clip.card, clip.without(), clip.without(), "nothing"), _added(clip, CHATTER, 2, rnd),
            Question(clip.card, clip.without(), clip.without("reason", "example"), "only the steps")]


def step_missing(clip, rnd):
    # A reason or an example could give the step away, so they are in neither of the two.
    return [Question(clip.card, clip.without("reason", "example"), clip.without("reason", "example", step),
                     f"without {step}: {clip.card['steps'][number]}") for number, step in enumerate(_steps(clip.card))]


# The first digit after a sign like "=", if no comma and not too many other letters are in between.
RESULT = re.compile(r"[=≈→][^\d=≈→,.;:?!]{0,12}(\d)")


def wrong_number(clip, rnd):
    found = []
    for part, says in clip.lines:
        for spot in RESULT.finditer(says) if part.startswith("step") else ():
            at, digit = spot.start(1), spot[1]
            # One more or one less, but never 0. Hindi has digits of its own, and they stand in the same order.
            change = rnd.choice([one for one in (1, -1) if 0 < int(digit) + one < 10])
            found.append(_changed(clip, says, says[:at] + chr(ord(digit) + change) + says[at + 1:]))
    return found


def wrong_word(clip, rnd):
    return [_changed(clip, says, says.replace(right, wrong)) for right, wrong in clip.slips
            for part, says in clip.lines if right in says]


def reason_missing(clip, rnd):
    return _part_missing(clip, "reason", "example")


def example_missing(clip, rnd):
    return _part_missing(clip, "example", "reason")


def chatter(clip, rnd):
    return [_added(clip, CHATTER, max(2, len(clip.lines) // 3), rnd) for _ in range(2)]


def praise(clip, rnd):
    return [_added(clip, PRAISE, 3, rnd) for _ in range(2)]


def said_twice(clip, rnd):
    """A third of the lines, and then another third."""
    good, found = clip.without(), []
    third, mixed = math.ceil(len(good) / 3), rnd.sample(range(len(good)), len(good))
    for twice in (mixed[:third], mixed[third:2 * third]):
        longer = [says for number, says in enumerate(good) for _ in range(2 if number in twice else 1)]
        found.append(Question(clip.card, good, longer, "some lines are said twice"))
    return found


def _changed(clip, says, changed):
    good = clip.without()
    at = good.index(says)
    return Question(clip.card, good, [*good[:at], changed, *good[at + 1:]], f"{says} -> {changed}")


def _part_missing(clip, part, other):
    """Once with the other part in both clips, and once without it."""
    if clip.without(part) == clip.without():
        return []
    return [Question(clip.card, clip.without(*rest), clip.without(part, *rest), f"without the {part}") for rest in ((), (other,))]


def _added(clip, lines, how_many, rnd):
    longer, lines = clip.without(), lines[clip.language]
    for line in rnd.sample(lines, min(how_many, len(lines))):
        longer.insert(rnd.randrange(len(longer) + 1), line)
    return Question(clip.card, clip.without(), longer, "lines were added that teach nothing")


def questions(damage, clips, most):
    """Up to that many different questions of one kind. First one from every clip, then a second one, and so on.

    They come out the same in every run, because the exam takes more than a day and has to go on where it stopped.
    """
    ways = []
    for clip in clips:
        rnd = random.Random(f"{damage.__name__} {clip.name}")
        found = damage(clip, rnd)
        rnd.shuffle(found)
        ways.append(found)
    rounds = range(max(map(len, ways), default=0))
    return [found[number] for number in rounds for found in ways if number < len(found)][:most]


CHATTER = {
    "en": ("Before we go on, please like this video and share it with your friends.", "Sorry about the noise, somebody is at the door.",
           "I had a great coffee this morning, by the way.", "Okay, let me just move my microphone a little.",
           "Tell me in the comments where you are watching from.", "My students always laugh at this point, I don't know why."),
    "hi": ("आगे बढ़ने से पहले वीडियो को लाइक कीजिए और दोस्तों को भेजिए।", "माफ़ कीजिए, बाहर थोड़ा शोर हो रहा है।",
           "वैसे आज सुबह की चाय बहुत अच्छी थी।", "रुकिए, मैं अपना माइक थोड़ा ठीक कर लूँ।",
           "कमेंट में बताइए कि आप कहाँ से देख रहे हैं।", "मेरे छात्र यहाँ हमेशा हँसते हैं, पता नहीं क्यों।"),
}
PRAISE = {
    "en": ("This is one hundred percent guaranteed, trust me.", "You will never need any other explanation in your life.",
           "Every top student does it exactly like this.", "This is the most powerful method in the world."),
    "hi": ("यह सौ प्रतिशत पक्का है, मुझ पर भरोसा रखिए।", "इसके बाद आपको किसी और वीडियो की ज़रूरत नहीं पड़ेगी।",
           "हर टॉपर बिल्कुल ऐसे ही करता है।", "यह दुनिया का सबसे ज़बरदस्त तरीका है।"),
}
