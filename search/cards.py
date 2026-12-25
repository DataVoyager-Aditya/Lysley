"""A card for each goal: what a good explanation has to say, and one task with its solution.

  card_for       the card: steps, task, solution, answer and the usual mistake. The judge holds every clip against it,
                 so it doesn't have to know the subject itself
  levels_of      at which level learners meet each goal, from school to graduate
  words_for      for each step of a card, the words that give it away
  questions_for  two questions that show if a learner has understood
  cards_of       the cards of all goals of a concept, with levels and words

A card with a mistake would be worse than none. So both of our models solve the task without seeing
the card. If they come to another answer, the AI has to write a new card. The test questions have to
pass the same check.

The AI remembers each part on its own. So we can add a part without writing the cards again: the exam
in exam.py is made of the first ones.
"""

from brain import MODELS, TEXT, BrainError, BrainStops, form, many, one_of
from judge import MAY_BE_MISSING
from understand import LANGUAGES, SCRIPTS, id_of, work_out
from words import alphabets, mentions_any, plain, signs

MOST_TRIES = 3
FEWEST_STEPS, MOST_STEPS = 3, 6
QUESTIONS_WE_NEED = 2  # for each goal
FEWEST_SAYINGS = 3     # lines for each step, to try the words on
FUNCTIONS = {"sin", "cos", "tan", "cot", "sec", "csc", "log", "exp", "lim", "sqrt"}  # they look like words in a formula

CARD = """A learner watches one short clip to reach this goal:

<goal>{goal}</goal>

It belongs to {name} ({subject}). Write a card that says what a good clip about it explains. We will use it to check clips of
many teachers, so it must fit every good way to explain this goal, and not only one.

- knows: what somebody who starts with this goal knows already, in one sentence.
- steps: the three to six things that every good explanation of this goal has to say or do, in order, one short sentence each.
  No two may say the same, and no step may already be done by doing another one. Leave out what is only nice to have, such as greetings, history, reasons or a second example.
- task: one typical task for this goal that has exactly one right answer. If the goal is to explain something, ask a question
  about it that has a short answer.
- solution: how to solve the task, step by step.
- answer: only the final answer.
- mistake: what learners often get wrong here, in one sentence."""

CARD_FORM = form(knows=TEXT, steps=many(TEXT), task=TEXT, solution=TEXT, answer=TEXT, mistake=TEXT)

SOLVE = """Solve this task from {subject}. Work it out carefully, and then give only the final answer.

{task}"""

SAME = """Three people solved this task from {subject}:

{task}

Their answers:
1. {first}
2. {second}
3. {third}

Do all three say the same? Another way to write the same thing is fine, such as 6x(x^2 + 1)^2 and 6x(1 + x^2)^2. If one of them is
different, wrong or says less than the task asks for, answer "no"."""


def card_for(goal, name, subject, memory, brain):
    """The card for one goal, or None if our models couldn't agree on a right answer. We ask for each card only once."""
    about = f"the card for {name} ({subject}): {goal}"
    answer = memory.recall(about)
    if answer is None:
        card, model, tried = _new_card(goal, name, subject, brain)
        if not tried:
            raise BrainError("The AI wrote no card that we could try.")
        answer = {"card": card}
        memory.remember(about, answer, model)
    return answer["card"] and {**answer["card"], "goal": goal}


def _new_card(goal, name, subject, brain):
    """(card, model, True if our models could try to solve at least one). The card is None if three of them were no good."""
    task = question = CARD.format(goal=goal, name=name, subject=subject)
    tried = False
    for _ in range(MOST_TRIES):
        card, model = brain.think(question, CARD_FORM, wrong_card)
        if wrong_card(card) is not None:
            continue
        tried = True
        if _all_agree(card, subject, brain):
            return card, model, tried
        question = (f"{task}\n\nWe had this task before, but not everybody who solved it came to the same answer. "
                    f"Choose another one that is easier to get right: {card['task']}")
    return None, model, tried


def _all_agree(card, subject, brain):
    solved = [brain.think(SOLVE.format(subject=subject, task=card["task"]), form(answer=TEXT), only=model)[0]["answer"]
              for model in MODELS]
    said, _ = brain.think(SAME.format(subject=subject, task=card["task"], first=card["answer"], second=solved[0], third=solved[1]),
                          form(same=one_of("yes", "no")))
    return said["same"] == "yes"


def wrong_card(card):
    """What is wrong with the shape of a card, in words for the AI, or None."""
    if not FEWEST_STEPS <= len(card["steps"]) <= MOST_STEPS:
        return f"The card has {len(card['steps'])} steps. It must have {FEWEST_STEPS} to {MOST_STEPS}."
    if len({plain(step) for step in card["steps"]} - {""}) < len(card["steps"]):
        return "Two of the steps are the same, or one is empty."
    if not all(card[part].strip() for part in ("knows", "task", "solution", "answer", "mistake")):
        return "One part of the card is empty."
    return None


# The level. The AI looks at all goals of a concept at once, because it is easier to say which one is harder than how hard one is.

LEVELS = {"school": "pupils learn it before the end of school", "college": "it comes in the first two years at a college or university",
          "advanced": "it comes in the later years of a first degree", "graduate": "it comes in a master's degree or after it"}

LEVEL = """These are the small goals of a lesson about {name} ({subject}), in the order to learn them:

{goals}

At which level do most learners meet each goal for the first time? Give one level for each number:

{levels}

Think of what schools and universities in many countries teach. If it is between two levels, take the lower one."""


def levels_of(name, subject, goals, memory, brain):
    """At which level learners meet each goal, as {goal: level}."""
    about = f"levels of {id_of(name, subject)}"
    answer = memory.recall(about)
    if answer is None or not set(goals) <= set(answer["levels"]):
        numbers = _numbers(goals)
        chosen, model = brain.think(LEVEL.format(name=name, subject=subject, goals=_numbered(goals), levels="\n".join(
            f"- {level}: {when}" for level, when in LEVELS.items())), form(**{number: one_of(*LEVELS) for number in numbers}))
        answer = {"levels": {goal: chosen[number] for number, goal in zip(numbers, goals)}}
        memory.remember(about, answer, model)
    return {goal: answer["levels"][goal] for goal in goals}


# The words. If no AI passes the exam for checking clips, our own code looks for these words instead (judge.py).

SAYINGS = """Three teachers explain the same thing, each in a clip of their own. What do they say?

The goal: {goal}
The subject: {subject}
The steps of a good explanation:
{steps}

For each step, write down three lines, one from each teacher: what this teacher says or writes on the board during this step. The
first one is as exact as a textbook, the second one talks like a friend, and the third one says as little as possible. Each has an
example of their own. In each line, say only what belongs to this step, and not how to do another one.

Language: {language}{scripts}."""

STEP_WORDS = """A program has to find out if a clip from a lesson explains every step. It doesn't understand the clip. It can only look for
words in what the teacher says and shows. Which words should it look for?

The goal: {goal}
The subject: {subject}
The steps of a good explanation:
{steps}

For each step, list the words that give it away. The program thinks that a clip explains a step if one line of the clip has one of
the step's words in it. So every good explanation of the step must have at least one of them, whoever gives it.

- Think of a teacher who is as exact as a textbook, of one who talks like a friend, and of one who says very little and only writes on
  the board. What does each of them say at this step? Rather list ten ways than two: technical words, short everyday words, verbs,
  and what stands on the board, such as "dy/du".
- Leave out words that come up all the time in lessons about {subject}, because they don't show that this step is there.
- Leave out what belongs to one example only, such as "3x + 1".
- Language of the clips: {language}{scripts}.

This is how the program looks for words:

- Capital letters, punctuation and signs such as "=" or "+" don't count.
- If there are several words, they must stand next to each other, in the same order. So one word is mostly better than three.
- Every word may go on: "multipl" finds "multiply" and "multiplied". So cut words short. Only words of one or two letters must be
  the same to the end.
- Three dots allow other words in between: "bring ... down" finds "bring the power down".

Our code tries your lists on some lines from lessons. If it finds mistakes, it tells you, and you correct the lists."""


def words_for(card, subject, language, memory, brain):
    """For each step of a card, words of which at least one is in nearly every good explanation, as a list of lists."""
    about = {"goal": card["goal"], "subject": subject, "steps": _numbered(card["steps"]), "language": LANGUAGES[language],
             "scripts": SCRIPTS.get(language, "")}
    which = f"in {language} for: {card['goal']} {card['task']}"
    steps = _numbers(card["steps"])
    lists = form(**{step: many(TEXT) for step in steps})
    # The lines come first and in a question of their own. Otherwise the AI would write lines that fit its words.
    sayings = work_out(f"what teachers say {which}", memory, brain, SAYINGS.format(**about), lists, too_few_sayings, steps)
    answer = memory.recall(f"words of the steps {which}")
    if answer is None:
        answer, model = brain.think(STEP_WORDS.format(**about), lists, lambda answer: wrong_step_words(answer, sayings, language))
        answer = {step: [word for word in _with_words(answer[step]) if not _in_most_other_steps(word, step, sayings)] for step in steps}
        # We remember these lists for good. With such a list, every clip or no clip would pass.
        if not all(answer.values()):
            raise BrainError("The AI found no words for one of the steps.")
        if len(_steps_without("DEVANAGARI", answer, language)) > MAY_BE_MISSING:
            raise BrainError(f"The AI didn't write the words in the letters of {LANGUAGES[language]}.")
        memory.remember(f"words of the steps {which}", answer, model)
    return [answer[step] for step in steps]


def too_few_sayings(sayings):
    short = [step for step, lines in sayings.items() if len(_with_words(lines)) < FEWEST_SAYINGS]
    return f"These steps need {FEWEST_SAYINGS} lines each: {', '.join(short)}." if short else None


def wrong_step_words(words, sayings, language="en"):
    """What the lists get wrong, in words for the AI, or None. We try them on the lines it wrote before."""
    words = {step: _with_words(found) for step, found in words.items()}
    wrong = [f"Step {step} has no words in {letters} letters." for letters, script in (("Hindi", "DEVANAGARI"), ("English", "LATIN"))
             for step in _steps_without(script, words, language)]
    for step, lines in sayings.items():
        wrong += [f'Step {step} has no word for this line: "{line}"' for line in lines
                  if _more_than_a_formula(line) and not mentions_any(line, words[step])]
        wrong += [f'"{word}" doesn\'t show that step {step} is there. It is also in lines of most other steps.' for word in words[step]
                  if _in_most_other_steps(word, step, sayings)]
    return "Please correct the lists and hand them in again, for all steps.\n" + "\n".join(wrong) if wrong else None


def _in_most_other_steps(word, step, sayings):
    """One word may well come up in two steps. We tried to forbid that, and then the lists missed half of the good clips."""
    others = [other for other, lines in sayings.items() if other != step and any(mentions_any(line, [word]) for line in lines)]
    return len(others) > 1 and 2 * len(others) >= len(sayings) - 1


def _steps_without(script, words, language):
    """In Hindi, the steps without a word in one of the two scripts. They would miss every line that is written in it."""
    return [step for step, found in words.items() if language == "hi" and script not in alphabets(" ".join(found))]


def _more_than_a_formula(line):
    """False for "y = 16x - 31" or "3 sin^2 x cos x". No list of words can find a line like that."""
    return any(len(word) > 2 and word not in FUNCTIONS and not any(c.isdigit() for c in word) for word in plain(line).split())


# The test questions. A learner gets one after the clip. The answers show if the clip teaches (step 5 in DESIGN.md).

QUESTIONS = """After a clip from a lesson, we ask the learner a question. The answer shows if the learner has understood this goal:

<goal>{goal}</goal>

The subject: {subject}
The learner knew before: {knows}
The usual mistake: {mistake}

Write two questions, in this language: {language}. For each one:

- question: it tests exactly this goal and nothing that the learner hasn't learned yet. It has exactly one right answer, and a short
  one: a number, a formula or a few words. If the goal is to explain something, ask about a case in which only somebody who has
  understood it gets the right answer. Everything that the learner needs stands in the question. It doesn't speak of a clip.
- solution: how to get to the answer, step by step.
- answer: only the final answer.

Both are about as hard as this task, but have other numbers or another example: {task}
Somebody who makes the usual mistake must come to a wrong answer."""

QUESTIONS_FORM = form(questions=many(form(question=TEXT, solution=TEXT, answer=TEXT)))


def questions_for(card, subject, language, memory, brain):
    """Two questions with their solutions and answers. Fewer, if our models couldn't agree on the right answers."""
    about = f"test questions in {language} for: {card['goal']} {card['task']}"
    answer = memory.recall(about)
    if answer is None:
        good, bad, model = _new_questions(card, subject, language, brain)
        if not good and not bad:
            raise BrainError("The AI wrote no question that we could try.")
        answer = {"questions": good}
        memory.remember(about, answer, model)
    return answer["questions"]


def _new_questions(card, subject, language, brain):
    """(the questions with a sure answer, the others, model)"""
    task = question = QUESTIONS.format(**{part: card[part] for part in ("goal", "knows", "mistake", "task")}, subject=subject,
                                       language=LANGUAGES[language])
    good, bad = [], []
    for _ in range(MOST_TRIES):
        def check(answer):
            return wrong_questions(answer["questions"], [card["task"], *(one["question"] for one in good + bad)])
        answer, model = brain.think(question, QUESTIONS_FORM, check)
        if check(answer) is None:
            for one in answer["questions"][:QUESTIONS_WE_NEED]:
                agreed = _all_agree({"task": one["question"], "answer": one["answer"]}, subject, brain)
                (good if agreed else bad).append(one)
        if len(good) >= QUESTIONS_WE_NEED:
            break
        if good or bad:
            question = f"{task}\n\nWe had these questions before. Write two others that are easier to get right:\n" + "\n".join(
                one["question"] for one in good + bad)
    return good[:QUESTIONS_WE_NEED], bad, model


def wrong_questions(questions, had_before):
    """What is wrong with the shape of the test questions, in words for the AI, or None."""
    if len(questions) < QUESTIONS_WE_NEED:  # some AIs like to write a third one. We only take the first two
        return f"There are {len(questions)} questions. We need {QUESTIONS_WE_NEED}."
    questions = questions[:QUESTIONS_WE_NEED]
    if not all(part.strip() for one in questions for part in one.values()):
        return "One part of a question is empty."
    asked = [(plain(text), signs(text)) for text in (*had_before, *(one["question"] for one in questions))]
    if len(set(asked)) < len(asked):
        return "One of the questions is the same as the task or as another question."
    return None


def cards_of(concept, memory, brain, note):
    """The cards of a whole concept, as {goal: card}. A goal for which we couldn't get one has None."""
    try:
        levels = levels_of(concept.name, concept.subject, concept.goals, memory, brain)
    except BrainStops:
        raise
    except BrainError as problem:  # the cards are still good without
        note(f"We don't know the levels of {concept.name} yet. {problem}")
        levels = {}
    cards, again = dict.fromkeys(concept.goals), []
    todo = list(enumerate(concept.goals, 1))
    for number, goal in todo:  # it may grow
        units = brain.units
        try:
            card = card_for(goal, concept.name, concept.subject, memory, brain)
            cards[goal] = card and {**card, "level": levels.get(goal, ""),
                                    "words": words_for(card, concept.subject, concept.language, memory, brain)}
        except BrainStops:
            raise
        except BrainError as problem:  # one bad goal must not block the others
            if goal not in again:  # one strange answer is no reason to watch all videos without this goal
                again.append(goal)
                todo.append((number, goal))
            else:
                note(f"Goal {number} has to wait. {problem}")
        if brain.units > units:  # the AI had to think, so this took a while
            note(f"{sum(card is not None for card in cards.values())} of {len(concept.goals)} cards are ready.")
    return cards


def _with_words(lines):
    """Only the lines that have words in them. Signs alone, such as "=", would be found in every line there is."""
    return [line for line in lines if plain(line)]


def _numbers(lines):
    return [str(number) for number in range(1, len(lines) + 1)]


def _numbered(lines):
    return "\n".join(f"{number}. {line}" for number, line in enumerate(lines, 1))
