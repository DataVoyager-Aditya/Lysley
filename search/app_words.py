"""Puts the words of the app, such as "Next lesson", into all languages. Sarvam 105B translates them, and GLM corrects its mistakes.

    python search/app_words.py                 all languages
    python search/app_words.py --language hi   only one

You only change app/words/en.json. Then run this again. The memory keeps every translation, so only what is new costs something.
"""

import argparse
import hashlib
import json
import re
import sys
from contextlib import closing
from pathlib import Path

from brain import MODELS, SECOND_OPINION, TEXT, Brain, form
from languages import LANGUAGES, name_of
from memory import Memory, open_memory
from purse import Purse, limit_from
from sarvam import KEY, Sarvam, SarvamError
from settings import api_keys, secret
from store import open_library
from together import all_at_once
from words import printable

FOLDER = Path(__file__).resolve().parent.parent / "app" / "words"

TASK = """Lysley is an app in which people in India learn anything they want, such as sewing or programming, from good parts of YouTube videos.
Put the words that stand on its pages and buttons into {language}. The name before each one says what it is for.

- Write what a well made app in {language} would say: short, warm and natural, and polite to grown-ups. Don't translate word by word.
- Use the letters of {language}. Only Lysley, YouTube and Sarvam stay in English letters.
- Everyday English words that everybody says, such as video, course or part, may stay, but always in the letters of {language}.
- The app puts something else in the place of {{n}}, {{all}} and {{language}}. Keep them exactly so, in curly brackets and English letters, where they belong
  in the sentence.
- A button stays as short as it is in English. No sentence gets a second meaning, and none gets left out.

{words}"""

CORRECT = """

Somebody has translated them already:

{found}

Go through all of them as an editor whose own language is {language}. Look for words with the wrong meaning or a wrong letter in them, for different words
for the same thing, for sentences that nobody would say like that, and for anything rude. Hand in all the words, with these mistakes corrected. Leave alone what is good."""


def app_words_in(language, english, memory, brain):
    """The words of the app in this language, as {name: words}."""
    about = f"the words of the app in {language}: {hashlib.sha256((TASK + CORRECT + json.dumps(english, sort_keys=True)).encode()).hexdigest()[:16]}"
    answer = memory.recall(about)
    if answer is None:
        def check(found):
            return wrong_words(found, english)
        task, shape = TASK.format(language=name_of(language), words=json.dumps(english, ensure_ascii=False, indent=1)), form(**dict.fromkeys(english, TEXT))
        found, model = brain.think(task, shape, check, quickly=True, models=MODELS[:1])
        found, _ = brain.think(task + CORRECT.format(language=name_of(language), found=json.dumps(found, ensure_ascii=False, indent=1)), shape, check,
                               models=SECOND_OPINION)
        if check(found):
            raise SarvamError(f"The AI didn't translate all words into {name_of(language)}. {check(found)}")
        answer = {name: words.strip() for name, words in found.items()}
        memory.remember(about, answer, model)
    return answer


def wrong_words(found, english):
    """What is wrong with a translation, in words for the AI, or None."""
    for name, words in english.items():
        if not found[name].strip():
            return f'"{name}" is empty.'
        if sorted(re.findall(r"\{.*?\}", words)) != sorted(re.findall(r"\{.*?\}", found[name])):
            return (f'"{name}" must have exactly these in curly brackets, as in English: {", ".join(re.findall(r"{.*?}", words))}' if "{" in words
                    else f'"{name}" must have no curly brackets, because it has none in English.')
        if left := re.search(r"[A-Za-z]+", re.sub(r"\{.*?\}|Lysley|YouTube|Sarvam|AI", "", found[name])):
            return f'"{name}" still has the English word "{left[0]}". Translate it, or write it in the letters of the other language.'
    return None


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    options = argparse.ArgumentParser(description="Puts the words of the app into all languages.")
    options.add_argument("--language", choices=[language for language in LANGUAGES if language != "en"])
    chosen = options.parse_args().language
    english = json.loads((FOLDER / "en.json").read_text(encoding="utf-8"))
    with closing(open_memory()) as thoughts, closing(open_library()) as library:
        purse = Purse(library, limit_from(secret("SARVAM_BUDGET")))
        before = purse.spent()
        try:
            brain, memory = Brain(Sarvam(api_keys(KEY), purse)), Memory(thoughts)

            def translate(language):
                words = app_words_in(language, english, memory, brain)
                (FOLDER / f"{language}.json").write_text(json.dumps(words, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
                print(f"{name_of(language)} is ready.", flush=True)

            all_at_once(translate, [chosen] if chosen else [language for language in LANGUAGES if language != "en"])
        except SarvamError as problem:
            sys.exit(f"\n{printable(str(problem), 500)}")
        finally:
            print(f"\nThis run cost about {purse.spent() - before:.2f} rupees.")


if __name__ == "__main__":
    main()
