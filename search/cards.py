"""A card for each goal: what a good explanation has to say, and one task with its solution.

  card_for       the card: steps, task, solution, answer and the usual mistake. The learner sees the steps, and the
                 judge can hold an explanation against it (judge.py)
  levels_of      at which level learners meet each goal, from school to graduate
  titles_of      a short title for each goal, for the list of lessons
  questions_for  two questions that show if a learner has understood, each with four answers to choose from

A card with a mistake would be worse than none. So Sarvam 105B writes it, and GLM looks for mistakes (facts.py). A question is only good if
the AI that didn't write it chooses the right answer, without knowing which one that is.

All of this is in English, and tongues.py translates it. The memory keeps each part, so the AI never has to do anything twice.
"""

import random

from brain import MODELS, SECOND_OPINION, TEXT, explain, form, many, one_of
from facts import corrected
from sarvam import SarvamError
from understand import id_of
from words import plain, signs

FEWEST_STEPS, MOST_STEPS = 3, 6
QUESTIONS_WE_WRITE = 4  # for each goal
QUESTIONS_WE_NEED = 2   # so many of them get into the course
WRONG_ANSWERS = 3       # that a learner can choose for each question

CARD = """A learner watches one short clip to reach this goal:

<goal>{goal}</goal>

It is one goal of the lesson "{name}" ({subject}), and everything on the card happens there. Write a card that says what a good clip about it explains. We will use it to check clips of
many teachers, so it must fit every good way to explain this goal, and not only one.

- knows: what somebody who starts with this goal knows already, in one sentence.
- steps: the three to six things that every good explanation of this goal has to say or do, in order, one short sentence each.
  The learner reads them. So write what to do or what is true, and not "Explain that", "State that" or "Show how".
  No two may say the same, and no step may already be done by doing another one. Leave out what is only nice to have, such as greetings, history, reasons or a second example.
  If practice requires an external paper or figure, refer to a real example the learner can choose. Do not say an example is provided or attached.
- task: one typical task for this goal that has exactly one right answer. If the goal is to explain something, or to do something with
  the hands, ask a question about it that has a short answer, such as what comes next, what goes where or what went wrong.
- solution: how to solve the task, step by step.
- answer: only the final answer.
- mistake: what learners often get wrong here, in one sentence."""

CARD_FORM = form(knows=TEXT, steps=many(TEXT), task=TEXT, solution=TEXT, answer=TEXT, mistake=TEXT)


def card_for(goal, name, subject, memory, brain, profile=None, skills=()):
    """The card for one goal, or None if the AI couldn't write one without mistakes. We ask for each card only once."""
    about = f"the card for {name} ({subject}): {goal}"
    task = CARD.format(goal=goal, name=name, subject=subject)
    what = f'this card for the goal "{goal}"'
    if profile:
        about += f" [{profile.effective_level}/{profile.style}]"
        task += (f"\nTeach a {profile.effective_level} learner. For this learner, emphasize {profile.style}. "
                 "Include setup only when the learner still needs it.")
    if skills:
        checklist = " | ".join(skills)
        about += f" [skills: {checklist}]"
        task += f"\nThe steps must actually explain each of these required skills in order: {checklist}. Combine related steps where needed."
        what += f" and its required coverage: {checklist}"
    answer = memory.recall(about)
    if answer is None:
        card, model = brain.think(task, CARD_FORM, wrong_card)
        if wrong_card(card):
            raise SarvamError("The AI wrote no card that we could use.")
        answer = {"card": corrected(card, CARD_FORM, what, name, subject, brain, wrong_card)}
        memory.remember(about, answer, model)
    return answer["card"] and {**answer["card"], "goal": goal}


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


# The titles. A goal is a whole sentence, which is too long for a list.

LONGEST_TITLE = 6  # words

TITLE = """These are the small goals of a course about {name} ({subject}), in the order to learn them:

{goals}

Each goal is one lesson. Give each lesson a title for the list of lessons: two to five words that name what the learner does or understands there, such as "Fill the bobbin".

- Use the words that a beginner would use. No number, no full stop, and not the name of the whole course.
- Nobody may mix up two of the titles."""


def titles_of(name, subject, goals, memory, brain):
    """A short title for each goal, as {goal: title}."""
    about = f"titles of {id_of(name, subject)}"
    answer = memory.recall(about)
    if answer is None or not set(goals) <= set(answer["titles"]):
        numbers = _numbers(goals)
        chosen, model = brain.think(TITLE.format(name=name, subject=subject, goals=_numbered(goals)), form(**dict.fromkeys(numbers, TEXT)), wrong_titles)
        if wrong_titles(chosen):
            raise SarvamError("The AI wrote no titles that we could use.")
        answer = {"titles": {goal: chosen[number].strip() for number, goal in zip(numbers, goals)}}
        memory.remember(about, answer, model)
    return {goal: answer["titles"][goal] for goal in goals}


def wrong_titles(titles):
    """What is wrong with the titles, in words for the AI, or None."""
    for number, title in titles.items():
        if not 1 <= len(title.split()) <= LONGEST_TITLE:
            return f"Title {number} has {len(title.split())} words. It must have two to five."
    if len({" ".join(title.split()).casefold() for title in titles.values()}) < len(titles):
        return "Two of the titles are the same."
    return None


# The test questions. The answers of the learners show if a clip teaches (step 5 in DESIGN.md).

QUESTIONS = """After a clip from a lesson, we ask the learner a question. The answer shows if the learner has understood this goal:

<goal>{goal}</goal>

The subject: {subject}
The learner knew before: {knows}
A good explanation says:
{steps}
The usual mistake: {mistake}

Write {count} questions. For each one:

- question: it puts the learner into a situation in which only somebody who has understood the goal knows what is right. What comes next? What
  went wrong here? What comes out? It tests nothing that the learner hasn't learned yet. Everything that the learner needs stands in it,
  but it must not give the answer away, so that nobody gets it right who only reads carefully. It doesn't speak of a clip or a goal.
- solution: how to get to the answer, step by step.
- answer: the right answer, in a few words, or a number or a formula.
- wrong: three other answers. Each is something that learners really believe who haven't understood the goal, and one of them comes from the
  usual mistake. Each is surely wrong, and not only less good. They are as long as the right answer and say as much, so that it doesn't stand out.

The questions are about as hard as this task, but have other numbers or another situation: {task}"""

QUESTIONS_FORM = form(questions=many(form(question=TEXT, solution=TEXT, answer=TEXT, wrong=many(TEXT))))

LETTERS = "ABCDE"
NONE_OF_THEM = "The question says something false, or not exactly one of these answers is right."

CHOOSE = """A learner of {subject} has to answer these questions:

{questions}

Which answers are right? Think about what really happens, and don't believe what a question says before you have checked it. Then give one letter
for each question."""

GIVEN_AWAY = '"yes" only if the question itself already says its answer, so that one could copy it from there. Being easy to guess is no reason'


def questions_for(card, subject, memory, brain):
    """Two questions, or fewer, if the other AI didn't choose the right answers.

    GLM writes four of them, and Sarvam 105B has to answer them, without knowing which answer we think is right. The other way round, more
    than half of the questions had a mistake.
    """
    about = f"test questions for: {card['goal']} {card['task']}"
    answer = memory.recall(about)
    if answer is None:
        def check(answer):
            return wrong_questions(answer["questions"], card["task"])
        written, model = brain.think(QUESTIONS.format(
            **{part: card[part] for part in ("goal", "knows", "mistake", "task")}, steps=_numbered(card["steps"]), subject=subject,
            count=QUESTIONS_WE_WRITE), QUESTIONS_FORM, check, models=SECOND_OPINION)
        if check(written):
            raise SarvamError("The AI wrote no questions that we could use.")
        questions = [_with_choices(one) for one in written["questions"][:QUESTIONS_WE_WRITE]]
        answer = {"questions": _surely_right(questions, subject, brain, [one for one in MODELS if one != model])[:QUESTIONS_WE_NEED]}
        memory.remember(about, answer, model)
    return answer["questions"]


def _with_choices(one):
    """A question as the learner sees it. The right answer stands anywhere among the others, but always at the same place."""
    choices = [one["answer"], *one["wrong"][:WRONG_ANSWERS]]
    random.Random(one["question"]).shuffle(choices)
    return {"question": one["question"], "choices": choices, "right": choices.index(one["answer"]), "solution": one["solution"]}


def _surely_right(questions, subject, brain, models):
    """Those questions for which these models choose the answer that we think is right."""
    numbers = _numbers(questions)
    said, _ = brain.think(CHOOSE.format(subject=subject, questions="\n\n".join(
        f"{number}. {one['question']}\n" + "\n".join(f"  {letter}. {choice}" for letter, choice in zip(LETTERS, [*one["choices"], NONE_OF_THEM]))
        for number, one in zip(numbers, questions))), form(**{number: form(
            right=one_of(*LETTERS), given_away=explain(one_of("yes", "no"), GIVEN_AWAY)) for number in numbers}), models=models)
    return [one for number, one in zip(numbers, questions)
            if said[number]["right"] == LETTERS[one["right"]] and said[number]["given_away"] == "no"]


def wrong_questions(questions, task):
    """What is wrong with the shape of the test questions, in words for the AI, or None."""
    if len(questions) < QUESTIONS_WE_WRITE:  # some AIs like to write one more. We leave it out
        return f"There are {len(questions)} questions. We need {QUESTIONS_WE_WRITE}."
    questions = questions[:QUESTIONS_WE_WRITE]
    if not all(one[part].strip() for one in questions for part in ("question", "solution", "answer")):
        return "One part of a question is empty."
    asked = [(plain(text), signs(text)) for text in (task, *(one["question"] for one in questions))]
    if len(set(asked)) < len(asked):
        return "One of the questions is the same as the task or as another question."
    for one in questions:
        # Every sign counts here: in Python, [2, 3] and [[2, 3]] are two answers
        answers = {" ".join(text.split()).rstrip(".") for text in (one["answer"], *one["wrong"][:WRONG_ANSWERS]) if text.strip()}
        if len(answers) < 1 + WRONG_ANSWERS:
            return f'The question "{one["question"]}" needs {WRONG_ANSWERS} wrong answers, and each has to be different from all the others.'
    return None


def _numbers(lines):
    return [str(number) for number in range(1, len(lines) + 1)]


def _numbered(lines):
    return "\n".join(f"{number}. {line}" for number, line in enumerate(lines, 1))
