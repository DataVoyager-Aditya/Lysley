"""The exam for the judge: may this AI check clips, and may it choose between two good ones?

    python search/exam.py
    python search/exam.py --subject Calculus --language hi

Sarvam 105B writes good clips for the goals of a subject. Our code damages copies of them, so it knows the
right answers. Then it asks each judge, the cheapest first, until one passes for each of the two jobs.
Every judge gets the same questions. judge_for below knows which ones passed.

The memory keeps every answer. So if you stop an exam, run the same command again, and it goes on where it
stopped. If we change a question or the way we ask it, the old answers don't count any more, because they
belong to another question.
"""

import argparse
import hashlib
import json
import math
import random
import sys
from contextlib import closing
from dataclasses import dataclass
from types import SimpleNamespace

import damage
from brain import MODELS, Brain
from cards import card_for
from damage import questions, write_clip
from judge import Decider, Thinker
from memory import Memory, open_memory, short
from prism import Prism
from purse import Purse, limit_from
from sarvam import KEY, Sarvam, SarvamError, SarvamStops
from settings import api_keys, secret
from store import open_library
from understand import goals_of
from words import printable

# The judges, the cheapest first. An AI that writes answers at once, and if that isn't good enough, it thinks first.
PRISM = "Sarvam Prism"
WRITERS = {f"{model}, {'answers at once' if quickly else 'thinks first'}": (model, quickly)
           for model, quickly in ((MODELS[0], True), (MODELS[0], False), (MODELS[1], False))}
JUDGES = (PRISM, *WRITERS)
UNTIL_WE_KNOW = "sarvam-105b, thinks first"  # the judge for everything, as long as there was no exam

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


def checks_well(kind, question, judge):
    """Did the judge do the right thing with this one clip?"""
    lets_through = judge.check(question.other, question.card) == []
    return lets_through == (kind is damage.still_good)


def compares_well(kind, question, judge):
    """Did the judge see which one is the good clip?"""
    result = judge.compare(question.other, question.good, question.card)
    return result == -1 if kind in MUST_LOSE else result != 1


CHECK, COMPARE = "check clips", "choose between two good clips"
JOBS = {CHECK: (CHECKER, checks_well), COMPARE: (COMPARER, compares_well)}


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
            raise NoExam(f'We know no concept of "{subject}" yet. Run course.py with a wish about it first.')
        random.Random(1).shuffle(goals)  # so that the exam isn't only about the first concepts of a subject
        memory.remember(about, goals, "our code")
    clips = []
    for number in range(MOST_CLIPS):
        try:
            card = card_for(*goals[number % len(goals)], memory, brain)
            clip = card and write_clip(card, number, language, memory, brain)
        except SarvamStops:
            raise
        except SarvamError:  # it only failed at this one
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


def passes(job, exam, judge, note):
    """Does this judge pass the exam for this job? It stops at the first kind in which the judge fails."""
    kinds, answers_well = JOBS[job]

    def try_one(kind, question):
        try:
            return answers_well(kind, question, judge)
        except SarvamStops:
            raise
        except SarvamError:  # who can't fill in a form can't be a judge
            return False

    for kind, percent in kinds.items():
        if kind in exam:
            result = mark(exam[kind], percent, lambda question: try_one(kind, question))
            note(f"    {in_words(kind):16} {result.right} of {result.asked} right" + ("" if result.passed else ". Not enough"))
            if not result.passed:
                note(f"      For example: {printable(result.missed[0].what, 200)}")
                return False
    return True


def who_passes(job, exam, memory, brain, prism, note):
    """The name of the first judge that passes for this job, or None. The memory keeps it."""
    winner = None
    for name in JUDGES:
        note(f"  {name}")
        if passes(job, exam, judge_called(name, brain, prism, memory), note):
            winner = name
            break
    memory.remember(f"who may {job}", {"judge": winner}, "our code")
    return winner


def judge_for(job, memory, brain, prism):
    """(the judge for a job, its name): the one that passed the exam, or the most careful one."""
    name = (memory.recall(f"who may {job}") or {}).get("judge") or UNTIL_WE_KNOW
    return judge_called(name, brain, prism), name


def judge_called(name, brain, prism, memory=None):
    """The judge with this name. With a memory, it keeps every answer, so that an exam never asks a question twice."""
    keep = (lambda ask: remembers(memory, name, ask)) if memory else (lambda ask: ask)
    if name == PRISM:
        return Decider(SimpleNamespace(chances=keep(prism.chances), choose=keep(prism.choose)))
    model, quickly = WRITERS[name]
    return Thinker(keep(lambda task, form: brain.think(task, form, quickly=quickly, models=[model])[0]))


def remembers(memory, name, ask):
    """A way to ask a judge that keeps every answer."""
    def asks_once(*question):
        about = f"exam answer of {name}: {hashlib.sha256(json.dumps(question).encode()).hexdigest()[:16]}"
        kept = memory.recall(about)
        if kept is None:
            try:
                kept = {"answer": ask(*question)}
            except SarvamStops:
                raise
            except SarvamError:
                kept = {"answer": None}
            memory.remember(about, kept, name)
        if kept["answer"] is None:
            raise SarvamError("The judge gave no answer that we can use.")
        return kept["answer"]
    return asks_once


def in_words(kind):
    return kind.__name__.replace("_", " ")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    options = argparse.ArgumentParser(description="The exam for the AI that judges clips.")
    options.add_argument("--subject", default="Python programming", help="a subject that the memory knows")
    options.add_argument("--language", default="en", choices=damage.CHATTER)
    chosen = options.parse_args()
    with closing(open_memory()) as db, closing(open_library()) as library:
        memory, purse = Memory(db), Purse(library, limit_from(secret("SARVAM_BUDGET")))
        before, door = purse.spent(), Sarvam(api_keys(KEY), purse)
        brain, prism = Brain(door), Prism(door)
        try:
            exam = make_exam(good_clips(chosen.subject, chosen.language, memory, brain, print), print)
            for job in JOBS:
                print(f"\nWho may {job}?")
                print(f"  -> {who_passes(job, exam, memory, brain, prism, print) or 'Nobody passed.'}")
        except (NoExam, SarvamError) as problem:
            sys.exit(f"\n{printable(str(problem), 500)}")
        except KeyboardInterrupt:  # Ctrl + C
            sys.exit("\nYou stopped it. Run the same command again, and it goes on where it stopped.")
        finally:
            print(f"\nThis cost about {purse.spent() - before:.2f} rupees.")


if __name__ == "__main__":
    main()
