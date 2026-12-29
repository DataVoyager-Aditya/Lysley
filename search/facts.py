"""Looks for mistakes in what an AI wrote, and corrects them, before a learner reads it.

In our first real course, Sarvam 105B wrote that one lowers the presser foot of a sewing machine to thread it. It is the other way round.
It finds this mistake itself if we ask it to look for mistakes, but it also calls right things wrong. GLM 5.3 Flash doesn't. In a test with
35 lines about five subjects, asked twice, it found 17 of 18 mistakes that we had hidden, and never called a right line wrong. So Sarvam
105B writes, and GLM corrects.
"""

import json

from brain import SECOND_OPINION, TEXT, explain, form, many, one_of
from sarvam import SarvamError

MOST_ROUNDS = 2

CHECK = """Is there a mistake in {what}? It is for a lesson about {name} ({subject}). Learners will believe every word of it, and do exactly
what it says.

{text}

Go through it line by line as somebody who has done this many times, and picture what really happens.

- A mistake is something that is false or that works the other way round. It is also one if it is only true for some cases, tools or machines,
  but said about all of them.
- It is one as well if a line doesn't fit {name}, but only something similar that is done in another way or with other things.
- It is a mistake too if something comes too early or too late, so that somebody who goes from the top to the bottom gets stuck, or if something is
  missing without which one would fail or get hurt.
- Wording and style are no mistakes, and neither is something that one could say more exactly. Don't list what is right.
- Under "mistakes", say what is wrong and what is right instead. If there is none, leave the list empty.
- Under "corrected", hand in the whole text again, in the same form. Correct the mistakes in it, but change nothing else. If there is no mistake, repeat it."""

SERIOUS = '"yes" if a learner who believes it would do something wrong, get stuck or get hurt. Otherwise "no"'


def corrected(text, its_form, what, name, subject, brain, check=lambda text: None):
    """The text without its mistakes.

    text   what an AI filled into its_form
    check  says in words what is wrong with the shape of a text, or None

    A second round makes sure that the correction didn't bring in anything new. A third one hardly found anything but details.
    """
    for _ in range(MOST_ROUNDS):
        found, _ = brain.think(CHECK.format(what=what, name=name, subject=subject, text=json.dumps(text, ensure_ascii=False, indent=1)), form(
            mistakes=many(form(wrong=TEXT, right=TEXT, serious=explain(one_of("yes", "no"), SERIOUS))), corrected=its_form),
            lambda found: check(found["corrected"]), models=SECOND_OPINION)
        if check(found["corrected"]):
            raise SarvamError("The AI couldn't correct a text.")
        text = found["corrected"]
        if all(one["serious"] == "no" for one in found["mistakes"]):
            break
    return text
