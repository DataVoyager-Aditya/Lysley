"""Puts what we wrote into the learner's language: the names, goals, steps and questions.

We write and check everything in English first, once for all languages. Then Sarvam 105B translates it, without thinking first. In
December 2026, we compared four ways to put the same cards into Hindi. This one took two seconds and had the clearest sentences.
When it thinks first, it leaves half of the words in English, and Mayura, Sarvam's translator, cost 160 times as much and mixed up the
eye of a needle with its tip.

The memory keeps every translation, so nothing is translated twice. Titles from YouTube stay as they are. YouTube wants that.
"""

import json

from brain import TEXT, form
from languages import name_of
from sarvam import SarvamError
from words import plain, signs

TRANSLATE = """Put these lines of a lesson into {language}, for somebody who learns this for the first time.

- Write the way a friendly teacher in India speaks: whole, natural sentences in {language}, in its own letters.
- Keep a technical word that people in India also say in English, such as the name of a part or of a key, but write it in the letters of {language},
  and don't add the English word after it. Code, formulas and numbers stay as they are.
- Say exactly the same as the English line: the same direction, the same order, nothing more and nothing less.
- Under each number, hand in the translation of the line with this number.
{known}
THE LINES TO TRANSLATE
{lines}"""

KNOWN = """
FROM THE SAME LESSON
These lines are translated already. Don't hand them in. Only look up here what every thing is called, and call it the same.
{lines}
"""


class Translator:
    def __init__(self, brain, memory):
        self.brain = brain
        self.memory = memory

    def lines(self, lines, language, known=()):
        """English lines in the learner's language, in the same order.

        known  [(English, translation)] of other lines, so that a thing has the same name in the whole lesson
        """
        lines = list(lines)
        if language == "en" or not lines:
            return lines
        about = f"in {language}: {json.dumps(lines, ensure_ascii=False)}"
        answer = self.memory.recall(about)
        if answer is None:
            def check(found):
                return _wrong_lines(list(found.values()), lines, [other for _, other in known])
            numbered = {str(number): line for number, line in enumerate(lines, 1)}  # in a plain list, the AI sometimes left one out
            found, model = self.brain.think(TRANSLATE.format(
                language=name_of(language), known=KNOWN.format(lines="\n".join(f"{one} = {other}" for one, other in known)) if known else "",
                lines=json.dumps(numbered, ensure_ascii=False, indent=1)), form(**dict.fromkeys(numbered, TEXT)), check, quickly=True)
            if check(found):
                raise SarvamError("The AI didn't translate all lines.")
            answer = {"lines": [found[number] for number in numbered]}
            self.memory.remember(about, answer, model)
        return answer["lines"]


def _wrong_lines(found, lines, known):
    """What is wrong with a translation, as far as our code can see it, in words for the AI, or None."""
    if len(lines) > 1 and set(found) <= set(known):
        return "These are the lines that were translated already. Translate the others."
    if not all(one.strip() for one, line in zip(found, lines) if line.strip()):
        return "One of the lines is empty."
    different = len({(plain(line), signs(line)) for line in lines})
    if len(set(found)) < different:  # two answers to choose from must not become the same
        return "Two lines that say different things in English are the same now."
    return None
