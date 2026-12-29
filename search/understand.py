"""The AI works out what somebody wants to learn, and what to look for.

  concepts_in   which concepts a wish is about, in the order to learn them
  study         one concept: what a learner can do afterwards, and what to type into YouTube's search
  searches_for  what to type for the goals that we found no lesson for

The AI thinks about each of these once. The answer goes into the memory and is there for everybody after that.
"""

import hashlib
import json
from dataclasses import dataclass, field

from brain import TEXT, explain, form, many
from facts import corrected
from languages import name_of
from lessons import languages_of
from memory import fingerprint
from sarvam import SarvamError
from together import all_at_once
from words import plain, signs

MOST_SEARCHES = 3  # for one concept. YouTube only allows 100 a day


class CantTeach(Exception):
    """Nobody can make a course out of this wish. The message is for the person who wrote it."""


@dataclass
class Concept:
    """One thing to learn."""
    id: str         # python_programming/for_loops
    name: str       # For loops
    subject: str    # Python programming
    goals: list     # the things a learner can do afterwards
    searches: list  # what to type into YouTube's search, the best one first
    profile: object = None
    planned_id: str = ""
    coverage: dict = field(default_factory=dict)


WISH = """Somebody wrote to a learning app what they want to learn:

<wish>{wish}</wish>

The app teaches with parts of video lessons. Which concepts is this wish about? List them in the order to learn them.

- A concept is what a good teacher explains in one lesson, such as "For loops", "Threading a sewing machine" or "The chain
  rule". If something takes several lessons, list each of them: "The light-dependent reactions" and "The Calvin cycle", not "Photosynthesis". No
  two may teach the same thing, the way "Functions" and "Function arguments" do.
- If the wish is about one concept, list only that one. If it asks how two things differ, comparing them is a concept too,
  such as "Photosynthesis vs cellular respiration".
- For a broad subject, group its essential skills into coherent modules. If it names a class or an exam, stay within that syllabus.
- Leave out what somebody with this wish surely knows already.
- Write the usual English name of every concept, in whatever language the wish is. The next step sees only this name and the
  subject, so they must say what to teach. "Integrals of special forms" doesn't.
- The subject is the name of the course that a school or university would teach it in, such as "Calculus", "Sewing" or
  "Python programming".
- We know the concepts below already. If you mean one of them, write its name and subject in exactly the same way.
- If nobody could make a course out of the wish, because it makes no sense or because it would teach how to hurt people,
  list nothing, and say so under "sorry" in one friendly sentence to the person who wrote it.
- If it fits two subjects equally well, such as thermodynamics for class 11 (physics or chemistry), list nothing either. Ask
  the person under "sorry" to write the whole wish again, with the subject.
- Otherwise leave "sorry" empty.

Concepts we know already: {known}"""

WISH_FORM = form(concepts=many(form(name=TEXT, subject=TEXT)), sorry=TEXT)

GOALS = """A learner wants to understand {name} ({subject}). Which things should they be able to do at the end?

- Each goal is one coherent video lesson, and one question can test it. Start it
  with a verb, and give an example. Good: "Differentiate a power of a whole expression, such as (3x + 1)^5." Too big: "Use the chain rule."
- What takes only a few seconds, such as lifting a lever, is no goal. It belongs into the goal that it is needed for. So "Lead the upper thread from the
  spool to the needle" is one goal, and not one for each hook on the way.
- If a learner has to understand why something works, that is a goal of its own, such as "Explain why the two rates of change are
  multiplied, for example with two gears." No other goal gives a reason. It only says what to do, in one short sentence with its example.
- If it is a skill of the hands, the goals are what the hands can do, such as "Fill the bobbin and put it into its case." List them in the order in
  which the hands do them: first what makes it safe and what has to be ready, then every movement, and at the end how to see that it is right.
- Every word must be true for every learner. Where tools or machines differ, don't write what is only true for one kind.
- If it is no skill of the hands, put them in the order to learn them, from the first idea to the hardest things that a good course asks about it.
- Combine small steps that belong in the same explanation. No goal says again what another one says.
- Leave out what belongs to another concept, even if it is taught in the same chapter.
- Look at your list again at the end. Somebody who has reached every goal must be able to do the whole thing alone, from beginning to end. If a part
  is missing, combine it with a related goal within the lesson limit. Aim for goals a teacher can explain in one to five minutes."""

GOALS_FORM = form(goals=many(TEXT))

SEARCHES = """We look for lessons about {name} ({subject}) on YouTube, for somebody who understands {languages}. What should we type into
its search?

- Give three searches, the best one first. Each is what a learner would type who wants exactly this concept explained.
- {which}
- Each has three to seven words. Name the subject as well if the concept alone could mean something else, such as "loops" or "keys".
- The three find different videos: they use another name for the concept, or name the most important thing in it."""

IN_ENGLISH = "All three are for lessons in English."
IN_BOTH = """The first two are for lessons in {name}. Write them the way people in India type them, for example in English letters with the language
  at the end, such as "python for loop in {small}". The third one is for lessons in English."""

SEARCHES_FORM = form(searches=many(explain(TEXT, "a few words, as people type them")))

MORE_SEARCHES = """We look for lessons about {name} ({subject}) on YouTube, for somebody who understands {languages}. We found nothing yet that
teaches these goals:

{goals}

Give one to three searches that together find lessons about as many of these goals as possible, the most useful one first. Use three to eight words, the way
learners type them. {which}"""


def concepts_in(wish, memory, brain):
    """The concepts a wish is about, as [(name, subject)], in the order to learn them.

    What somebody wrote is nobody else's business. So we only keep a fingerprint of it, and never a "sorry", which
    often repeats the wish. The signs are kept as well: they are all that tells x^2 = 4 from x^2 > 4.
    """
    about = f"the wish {fingerprint(wish)}{signs(wish)}"
    answer = memory.recall(about)
    if answer is None:
        known = "; ".join(f"{name} ({subject})" for name, subject in memory.concepts())
        answer, model = brain.think(WISH.format(wish=wish, known=known or "none"), WISH_FORM)
        concepts = [one for one in answer["concepts"] if plain(one["name"]) and plain(one["subject"])]
        if not concepts:
            raise CantTeach(answer["sorry"] or "We don't know how to teach this.")
        answer = {"concepts": concepts, "sorry": ""}
        memory.remember(about, answer, model)
    concepts = [memory.concept(id_of(one["name"], one["subject"]), one["name"], one["subject"]) for one in answer["concepts"]]
    return list(dict.fromkeys(concepts))


def prerequisite_order(modules):
    """Stable topological order of the modules, or None for an invalid graph."""
    pending = {}
    positions = {str(i) for i in range(1, len(modules) + 1)}
    for number, module in enumerate(modules, 1):
        dependencies = set(module["requires"])
        if not dependencies <= positions:
            return None
        pending[str(number)] = dependencies
    ordered = []
    while pending:
        ready = next((number for number, dependencies in pending.items() if not dependencies), None)
        if ready is None:
            return None
        ordered.append(modules[int(ready) - 1])
        del pending[ready]
        for dependencies in pending.values():
            dependencies.discard(ready)
    return ordered


def study(name, subject, language, memory, brain, profile=None, coverage=None):
    """Everything we need to know about one concept to look for its lessons, for a learner with this language."""
    concept_id = id_of(name, subject)
    which = IN_ENGLISH if language == "en" else IN_BOTH.format(name=name_of(language), small=name_of(language).lower())
    coverage = coverage or {}
    key = concept_id
    if profile:
        digest = hashlib.sha256(json.dumps(coverage, ensure_ascii=False).encode()).hexdigest()[:16]
        key = f"{concept_id} coverage {profile.key()} {digest}"
        which += (f" Find coherent tutorials for a {profile.effective_level} learner who prefers {profile.style}. "
                  f"Cover these lesson goals: {json.dumps(list(coverage), ensure_ascii=False)}.")
    searches, goals = all_at_once(lambda job: job(), [
        lambda: [] if profile and profile.sources == "written" else work_out(f"searches for {key} in {language}", memory, brain, SEARCHES.format(
            name=name, subject=subject, languages=languages_of(language), which=which), SEARCHES_FORM, "searches")["searches"],
        lambda: list(coverage) if coverage else goals_of(name, subject, memory, brain)])
    return Concept(concept_id, name, subject, goals, _lines(searches)[:MOST_SEARCHES], profile, key if profile else "", coverage)


def searches_for(goals, concept, language, memory, brain, after=""):
    """A few searches for all these goals together, for which the first searches found nothing. YouTube only allows 100 a day."""
    about = f"searches for {concept.id} in {language} for: {' | '.join(goals)}"
    which = "They are for lessons in English." if language == "en" else (
        f'If there are surely lessons about it in {name_of(language)}, look for one of those, such as with "in {name_of(language).lower()}" at the '
        "end. Otherwise look for one in English.")
    if after:
        about += f" after: {after}"
        which += f" The learner just completed this goal: {after}. Look for a clip that teaches the next goal and shows the setup needed to make that transition."
    skills = list(dict.fromkeys(skill for goal in goals for skill in concept.coverage.get(goal, [])))
    if skills:
        checklist = " | ".join(skills)
        about += f" covering: {checklist}"
        which += f" Search for these concrete required skills, not just the module title: {checklist}."
    if concept.profile and concept.profile.minimum_clip_seconds and not after:
        about += f" long tutorials: {concept.profile.span[0]} minutes"
        which += " Look for complete tutorials with a worked example or practice that covers the same skill in depth."
    return _lines(work_out(about, memory, brain, MORE_SEARCHES.format(
        name=concept.name, subject=concept.subject, languages=languages_of(language), which=which,
        goals="\n".join(f"- {goal}" for goal in goals)), SEARCHES_FORM, "searches")["searches"])[:MOST_SEARCHES]


def goals_of(name, subject, memory, brain):
    """The things that a learner can do after learning a concept, each as big as a chapter of a lesson."""
    def correct(answer):
        return corrected(answer, GOALS_FORM, "this list of goals", name, subject, brain)
    task = GOALS.format(name=name, subject=subject)
    return _lines(work_out(f"goals of {id_of(name, subject)}", memory, brain, task, GOALS_FORM, "goals", correct)["goals"])


def work_out(about, memory, brain, task, answer_form, never_empty, finish=lambda answer: answer):
    """What the AI thinks about something: from the memory, or if it never thought about it, now.

    never_empty  the list that must have something in it. We remember an answer for good, so a list that the AI
                 left empty once would stay empty in every later run.
    finish       what our code still does with the answer
    """
    def empty(answer):
        return None if _lines(answer[never_empty]) else f'The list "{never_empty}" is empty. Please fill it in.'

    answer = memory.recall(about)
    if answer is None:
        answer, model = brain.think(task, answer_form, empty)
        answer = finish(answer)
        if empty(answer):
            raise SarvamError("The AI handed in an empty list. Run the same command again.")
        memory.remember(about, answer, model)
    return answer


def _lines(lines):
    """The lines that have words in them, each one once."""
    return list(dict.fromkeys(line for line in lines if plain(line)))


def id_of(name, subject):
    """A short name for our lists: "The chain rule" in "Calculus" becomes calculus/chain_rule.

    A formula also keeps its signs: they are all that tells "Integrals of 1/(x^2 + a^2)" from "Integrals of 1/(x^2 - a^2)".
    """
    return f"{_slug(subject)}/{_slug(name)}{signs(name)}"


def _slug(name):
    return "_".join(plain(name).removeprefix("the ").split())
