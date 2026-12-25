"""The exam for the judge: may this AI check clips, and may it choose between two good ones?

    python search/exam.py
    python search/exam.py --subject Calculus --language hi

The AI writes good clips for the goals of a subject. Our code damages copies of them, so it knows the
right answers. Then it asks each judge, the cheapest first, until one passes for each of the two jobs.
Every judge gets the same questions.

An exam takes more units than Cloudflare gives us in a day. Run the same command again the next day,
and it goes on where it stopped: the memory keeps every answer. If we change a question or the way we
ask it, the old answers don't count any more, because they belong to another question.
"""

import argparse
import hashlib
import json
import math
import random
import sys
from contextlib import closing
from dataclasses import dataclass

import damage
import judge
from brain import ACCOUNT, MODELS, TOKEN, Brain, BrainError, BrainStops
from cards import card_for
from damage import questions, write_clip
from memory import Memory, open_memory, short
from settings import secret
from understand import LANGUAGES, goals_of
from words import printable

# The judges, the cheapest first: each model answers at once, and if that isn't good enough, it thinks first.
JUDGES = [(model, quickly) for quickly in (True, False) for model in MODELS]

FIRST, MOST = 40, 80         # questions of each kind. Who misses the mark after 40 gets 40 more, and then all 80 count
CLIPS, MOST_CLIPS = 40, 60   # good clips we want, and how many the AI may write for that

# Each kind of damage, and how many of 100 answers have to be right.
CHECKER = {damage.still_good: 75, damage.step_missing: 80, damage.wrong_number: 80, damage.wrong_word: 80}
MUST_LOSE = {damage.step_missing: 80, damage.wrong_number: 80, damage.wrong_word: 80, damage.reason_missing: 80,
             damage.example_missing: 80}
MUST_NOT_WIN = {damage.chatter: 85, damage.praise: 85, damage.said_twice: 85}  # "level" is right as well
COMPARER = {**MUST_LOSE, **MUST_NOT_WIN}
CAN_BE_MISSING = damage.wrong_number  # a clip about biology may have no number that we could change


class NoExam(Exception):
    """We can't make an exam for this subject."""


@dataclass
class Mark:
    right: int
    asked: int
    passed: bool
    missed: list  # the questions it got wrong


def checks_well(kind, question, think):
    """Did the judge do the right thing with this one clip?"""
    lets_through = judge.check(question.other, question.card, think) == []
    return lets_through == (kind is damage.still_good)


def compares_well(kind, question, think):
    """Did the judge see which one is the good clip?"""
    result = judge.compare(question.other, question.good, question.card, think)
    return result == -1 if kind in MUST_LOSE else result != 1


JOBS = {"check clips": (CHECKER, checks_well), "choose between two good clips": (COMPARER, compares_well)}


def mark(asked_about, percent, answers_well):
    """Ask until it is clear if the judge passes. answers_well(question) says if one answer was right."""
    needed_first, needed = math.ceil(FIRST * percent / 100), math.ceil(len(asked_about) * percent / 100)
    right, missed = 0, []
    for asked, question in enumerate(asked_about, 1):
        if answers_well(question):
            right += 1
        else:
            missed.append(question)
        if right >= needed or (asked <= FIRST and right >= needed_first):
            return Mark(right, asked, True, missed)
        if len(missed) > len(asked_about) - needed:
            break
    return Mark(right, asked, False, missed)


def good_clips(subject, language, memory, brain, note):
    """Good clips about all goals that we know in this subject."""
    # Tomorrow we may know more concepts. But an exam that has begun must keep its goals, or it would start from the beginning.
    about = f"goals for the exam in {short(subject)}"
    goals = memory.recall(about)
    if goals is None:
        goals = [(goal, name, its_subject) for name, its_subject in memory.concepts() if short(its_subject) == short(subject)
                 for goal in goals_of(name, its_subject, memory, brain)]
        if not goals:
            raise NoExam(f'We know no concept of "{subject}" yet. Run candidates.py with a wish about it first.')
        random.Random(1).shuffle(goals)  # so that the exam isn't only about the first concepts of a subject
        memory.remember(about, goals, "our code")
    clips = []
    for number in range(MOST_CLIPS):
        try:
            card = card_for(*goals[number % len(goals)], memory, brain)
            clip = card and write_clip(card, number, language, memory, brain)
        except BrainStops:
            raise
        except BrainError:  # it only failed at this one
            continue
        if clip:
            clips.append(clip)
        if len(clips) == CLIPS:
            break
    if len(clips) < FIRST / 2:  # too few for an exam. Next time we may know more goals
        memory.forget(about)
    note(f"The exam has {len(clips)} good clips about {len({clip.card['goal'] for clip in clips})} goals.")
    return clips


def make_exam(clips, note):
    """All questions: {kind: list of Questions}."""
    exam = {kind: questions(kind, clips, MOST) for kind in {**CHECKER, **COMPARER}}
    if len(exam[CAN_BE_MISSING]) < FIRST:
        note("These clips have too few numbers, so nobody is asked about wrong ones.")
        del exam[CAN_BE_MISSING]
    for kind, found in exam.items():
        if len(found) < FIRST:
            raise NoExam(f'We need {FIRST} questions of the kind "{in_words(kind)}", but the clips are only good for {len(found)}.')
    return exam


def passes(job, exam, think, note):
    """Does this judge pass the exam for this job? It stops at the first kind in which the judge fails."""
    kinds, answers_well = JOBS[job]

    def try_one(kind, question):
        try:
            return answers_well(kind, question, think)
        except BrainStops:
            raise
        except BrainError:  # who can't fill in a form can't be a judge
            return False

    for kind, percent in kinds.items():
        if kind in exam:
            result = mark(exam[kind], percent, lambda question: try_one(kind, question))
            note(f"    {in_words(kind):16} {result.right} of {result.asked} right" + ("" if result.passed else ". Not enough"))
            if not result.passed:
                note(f"      For example: {printable(result.missed[0].what, 200)}")
                return False
    return True


def who_passes(job, exam, memory, brain, note):
    """The first judge that passes for this job, or None."""
    for model, quickly in JUDGES:
        note(f"  {called(model, quickly)}")
        if passes(job, exam, remembers(memory, brain, model, quickly), note):
            return model, quickly
    return None


def remembers(memory, brain, model, quickly):
    """A way to ask one judge that keeps every answer, so that no question is asked twice."""
    def think(task, form):
        question = hashlib.sha256(json.dumps([task, form]).encode()).hexdigest()[:16]
        about = f"exam answer of {called(model, quickly)}: {question}"
        answer = memory.recall(about)
        if answer is None:
            try:
                answer = {"form": brain.think(task, form, quickly=quickly, only=model)[0]}
            except BrainStops:
                raise
            except BrainError:
                answer = {"form": None}
            memory.remember(about, answer, model)
        if answer["form"] is None:
            raise BrainError("The judge didn't fill in the form.")
        return answer["form"]
    return think


def in_words(kind):
    return kind.__name__.replace("_", " ")


def called(model, quickly):
    return f"{model.split('/')[-1]}, {'answers at once' if quickly else 'thinks first'}"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    options = argparse.ArgumentParser(description="The exam for the AI that judges clips.")
    options.add_argument("--subject", default="Calculus", help="a subject that the memory knows")
    options.add_argument("--language", default="en", choices=LANGUAGES)
    chosen = options.parse_args()
    ai = Brain(secret(ACCOUNT), secret(TOKEN))
    with closing(open_memory()) as db:
        memory = Memory(db)
        try:
            exam = make_exam(good_clips(chosen.subject, chosen.language, memory, ai, print), print)
            for job in JOBS:
                print(f"\nWho may {job}?")
                winner = who_passes(job, exam, memory, ai, print)
                print(f"  -> {called(*winner)}" if winner else "  -> Nobody passed.")
        except (NoExam, BrainError) as problem:
            sys.exit(f"\n{printable(str(problem), 500)}")
        except KeyboardInterrupt:  # Ctrl + C
            sys.exit("\nYou stopped it. Run the same command again, and it goes on where it stopped.")
        finally:
            if ai.units:
                print(f"\nWe used about {ai.units:,.0f} units.")


if __name__ == "__main__":
    main()
