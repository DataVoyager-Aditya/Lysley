"""The AI works out what somebody wants to learn, and how to find lessons about it.

  concepts_in   which concepts a wish is about, in the order to learn them
  study         one concept: what a learner can do afterwards, and which words lead us to its lessons
  title_words   for each of its goals: which words in a title promise that a lesson teaches it

The AI thinks about each of these once. The answer goes into the memory and is there for everybody after that.
"""

from dataclasses import dataclass, field

from brain import TEXT, BrainError, explain, form, many, one_of
from memory import fingerprint
from words import mentions_any, plain, signs

LANGUAGES = {"en": "English", "hi": "Hindi, or Hindi mixed with English"}
LENGTHS = ("any", "short", "medium", "long")  # YouTube's groups: under 4 minutes, 4 to 20, over 20
MOST_SEARCHES = 5         # for one concept. The AI sometimes writes more than we asked for, and YouTube gives us 100 a day
MOST_COURSE_SEARCHES = 4  # for one subject


class CantTeach(Exception):
    """Nobody can make a course out of this wish. The message is for the person who wrote it."""


@dataclass
class Search:
    words: str             # what we type into YouTube
    angle: str             # the kind of explanation we hope to find
    length: str = "any"


@dataclass
class Concept:
    """One thing to learn, and how to find lessons about it in one language."""
    id: str                # calculus/chain_rule
    name: str              # The chain rule
    subject: str           # Calculus
    language: str          # en
    goals: list            # the small things a learner can do afterwards
    names: list            # what titles call it. We type the first one into the channels of good teachers
    not_about: list        # look-alikes. A title that says one of these is about something else
    searches: list         # what to type into YouTube to find lessons about it
    course_searches: list  # what to type into YouTube to find whole courses about its subject
    teachers: list = field(default_factory=list)  # whom people recommend for the subject. scout.py finds them


WISH = """Somebody wrote to a learning app what they want to learn:

<wish>{wish}</wish>

The app teaches with clips from YouTube lessons. Which concepts is this wish about? List them in the order to learn them.

- A concept is what a good teacher explains in one lesson, such as "The chain rule", "Osmosis" or "For loops". If something
  takes several lessons, list each of them: "The light-dependent reactions" and "The Calvin cycle", not "Photosynthesis". No
  two may teach the same thing, the way "Functions" and "Function arguments" do.
- If the wish is about one concept, list only that one. If it asks how two things differ, comparing them is a concept too,
  such as "Photosynthesis vs cellular respiration".
- If it is about a whole subject, list every concept a good course about it has, however many that are. No course is too long.
  But if it names a class or an exam, list only what its syllabus asks for.
- Leave out what somebody with this wish surely knows already.
- Write the usual English name of every concept, in whatever language the wish is. The next step sees only this name and the
  subject, so they must say what to teach. "Integrals of special forms" doesn't.
- The subject is the name of the course that a school or university would teach it in, such as "Calculus", "Organic
  chemistry" or "Python programming".
- We know the concepts below already. If you mean one of them, write its name and subject in exactly the same way.
- If nobody could make a course out of the wish, because it makes no sense or because it would teach how to hurt people,
  list nothing, and say so under "sorry" in one friendly sentence to the person who wrote it.
- If it fits two subjects equally well, such as thermodynamics for class 11 (physics or chemistry), list nothing either. Ask
  the person under "sorry" to write the whole wish again, with the subject.
- Otherwise leave "sorry" empty.

Concepts we know already: {known}"""

WISH_FORM = form(concepts=many(form(name=TEXT, subject=TEXT)), sorry=TEXT)

GOALS = """A learner wants to understand {name} ({subject}). Which small things should they be able to do at the end?

- Each one is something that one short explanation can teach and one question can test. Start it with a verb, and give an
  example. Good: "Differentiate a power of a whole expression, such as (3x + 1)^5." Too big: "Use the chain rule."
- If there is a reason why something works, understanding it is a goal too, such as "Explain why the two rates of change are
  multiplied, for example with two gears."
- Put them in the order to learn them, from the first idea to the hardest things that exams ask about it, at school and in the
  first years of university. List as many as this concept needs: an easy one may need two, a hard one thirty.
- Leave out what belongs to another concept, even if it is taught in the same chapter.
- Under "mistakes", list the wrong ideas that learners often have about exactly this concept, as they would say them."""

GOALS_FORM = form(goals=many(TEXT), mistakes=many(TEXT))

TITLES = """We look on YouTube for lessons about {name} ({subject}) in this language: {language}. Our program chooses them by their
titles. To test it, write down titles that real lessons could have.

- good: 15 titles of lessons that teach this concept. Every title must name it in some way. Make them as different as they
  are on YouTube: its other names, long and short, one topic or several, with numbers, exams, classes or a teacher's name.
- bad: 15 titles that share words with it, but teach something else: another topic of the same chapter that sounds like it,
  a much more advanced version, the same words in another subject, or the opposite, such as "without ..." or "(no ...)"."""

TITLES_FORM = form(good=many(TEXT), bad=many(TEXT))

WORDS = """We look on YouTube for lessons about {name} ({subject}) in this language: {language}. Our program needs three lists.

1. names: what titles call this concept. A title must have one of them in it. Start with the most common one: we also type
   it into the search of a teacher's channel, so it must be short and without dots. Then add every other name that teachers use{scripts}.
2. not_about: words that give away that a title is about something else, although one of the names is in it: the same
   words in other subjects, much more advanced versions, and so on. A title with one of these is thrown out, so add nothing
   that a good lesson could have in its title.
3. searches: five things to type into YouTube, each from another angle: a first explanation, why it works, worked examples,
   common mistakes, a full lecture. Name the subject if the words could mean something else. Choose a length for each: short
   (under 4 minutes), medium (4 to 20), long (over 20) or any.

This is how the program looks for the words of the first two lists in a title:

- Capital letters and punctuation don't count.
- The words must stand next to each other, in the same order.
- Every word may go on: "chain rule" is also found in "Chain Rules". So cut a word short to find all its forms: "differentiat"
  finds "differentiate" and "differentiation". Only words of one or two letters must be the same to the end.
- Three dots allow other words in between: "derivative ... composit" is found in "Derivatives of a Composite Function".

Our code tries your lists on some titles. If it finds mistakes, it tells you, and you correct the lists."""

WORDS_FORM = form(names=many(TEXT), not_about=many(TEXT),
                  searches=many(form(words=TEXT, angle=TEXT, length=one_of(*LENGTHS))))

COURSES = """We look on YouTube for whole recorded courses about {subject} in this language: {language}. What should we type to find
playlists with all the lessons of a course? Give four searches that find different courses: for school and for university, and
with the names that students use. Together they must cover the whole subject, such as Calculus 1, 2 and 3."""

COURSES_FORM = form(searches=many(explain(TEXT, "a few words, as people type them")))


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
    return list(dict.fromkeys(concepts))  # each one once


def study(name, subject, language, memory, brain):
    """Everything the finders need to know about one concept, in one language."""
    concept_id = id_of(name, subject)
    about = {"name": name, "subject": subject, "language": LANGUAGES[language]}

    goals = goals_of(name, subject, memory, brain)
    # The titles come first and in a question of their own. Otherwise the AI would write titles that fit its lists.
    titles = work_out(f"test titles for {concept_id} in {language}", memory, brain, TITLES.format(**about), TITLES_FORM,
                      never_empty=["good", "bad"])
    words = work_out(f"words for {concept_id} in {language}", memory, brain,
                      WORDS.format(**about, scripts=SCRIPTS.get(language, "")), WORDS_FORM,
                      check=lambda answer: wrong_words(answer, titles), never_empty=["names", "searches"])
    courses = work_out(f"courses for {_slug(subject)} in {language}", memory, brain,
                        COURSES.format(**about), COURSES_FORM, never_empty=["searches"])
    return Concept(
        id=concept_id, name=name, subject=subject, language=language, goals=goals,
        names=_with_words(words["names"]), not_about=_with_words(words["not_about"]),
        searches=[Search(**one) for one in words["searches"] if plain(one["words"])][:MOST_SEARCHES],
        course_searches=_with_words(courses["searches"])[:MOST_COURSE_SEARCHES],
    )


def goals_of(name, subject, memory, brain):
    """The small things that a learner can do after learning a concept."""
    answer = work_out(f"goals of {id_of(name, subject)}", memory, brain, GOALS.format(name=name, subject=subject), GOALS_FORM,
                      never_empty=["goals"])
    return _with_words(answer["goals"])


SCRIPTS = {"hi": ", in Hindi letters and in English letters, with the different spellings"}


def wrong_words(words, titles):
    """What the word lists get wrong, in words for the AI, or None. We try them on the titles it wrote before."""
    names, not_about = _with_words(words["names"]), _with_words(words["not_about"])
    wrong = []
    for title in titles["good"]:
        if not mentions_any(title, names):
            wrong.append(f'A good title that has none of the names: "{title}"')
        elif mentions_any(title, not_about):
            wrong.append(f'A good title that not_about throws out: "{title}"')
    for title in titles["bad"]:
        if mentions_any(title, names) and not mentions_any(title, not_about):
            wrong.append(f'A title about something else that gets through: "{title}"')
    if not wrong:
        return None
    return ("Please correct the lists and hand them in again, all three. If one of our titles is wrong itself, leave it "
            "as it is.\n" + "\n".join(wrong))


PROMISES = """We have many YouTube lessons about {name} ({subject}) in this language: {language}. Before our program watches one, it only
knows the title. These are the goals that we need lessons for:

{goals}

For each goal, list the words that are in the title of a lesson if it teaches exactly this goal.

- Think of real titles, such as "Integration by parts with ln x" or "Newton's second law on an inclined plane". Which part of them
  promises this one goal? List the different ways to say it{scripts}.
- Leave out what a title about any of the other goals could have as well, and above all the names of the concept itself: {names}.
- Few titles name a goal such as "Explain why ...". Then list what comes closest, such as "why", "proof" or "intuition". If there
  is nothing, leave the list empty.

This is how the program looks for the words in a title:

- Capital letters and punctuation don't count.
- The words must stand next to each other, in the same order.
- Every word may go on: "logarithm" is also found in "Logarithmic". So cut words short. Only words of one or two letters must be the
  same to the end.
- Three dots allow other words in between."""


def title_words(concept, memory, brain):
    """Which words in a title promise a goal, as {goal: words}. Our own code compares them, so no title goes to the AI."""
    about = f"title words for {concept.id} in {concept.language}"

    def promises_something(word):
        return plain(word) and not any(mentions_any(name, [word]) for name in concept.names)

    def check(chosen):
        empty = [number for number, words in chosen.items() if not _with_words(words)]
        if len(empty) > len(chosen) / 2:
            return f"Most goals have no words. Please try these again: {', '.join(empty)}."
        wrong = [f'"{word}" (goal {number})' for number, words in chosen.items() for word in _with_words(words) if not promises_something(word)]
        return f"Nearly every title has these words, so they promise nothing. Please take them out: {', '.join(wrong)}." if wrong else None

    answer = memory.recall(about)
    if answer is None or not set(concept.goals) <= set(answer["words"]):
        numbers = [str(number) for number in range(1, len(concept.goals) + 1)]
        chosen, model = brain.think(PROMISES.format(
            name=concept.name, subject=concept.subject, language=LANGUAGES[concept.language], names=", ".join(concept.names),
            goals="\n".join(f"{number}. {goal}" for number, goal in zip(numbers, concept.goals)), scripts=SCRIPTS.get(concept.language, "")),
            form(**{number: many(TEXT) for number in numbers}), check)
        answer = {"words": {goal: [word for word in chosen[number] if promises_something(word)] for number, goal in zip(numbers, concept.goals)}}
        if not any(answer["words"].values()):
            raise BrainError("The AI handed in no words that we can use.")
        memory.remember(about, answer, model)
    return {goal: answer["words"][goal] for goal in concept.goals}


def work_out(about, memory, brain, task, answer_form, check=lambda answer: None, never_empty=()):
    """What the AI thinks about something: from the memory, or if it never thought about it, now.

    never_empty  the lists that must have something in them. We remember an answer for good, so a list that the AI
                 left empty once would stay empty in every later run.
    """
    def empty(answer):
        for name in never_empty:
            if not any(plain(one["words"] if isinstance(one, dict) else one) for one in answer[name]):
                return f'The list "{name}" is empty. Please fill it in.'
        return None

    answer = memory.recall(about)
    if answer is None:
        answer, model = brain.think(task, answer_form, lambda answer: empty(answer) or check(answer))
        if empty(answer):
            raise BrainError("The AI handed in an empty list. Run the same command again.")
        memory.remember(about, answer, model)
    return answer


def _with_words(lines):
    """Only the lines that have words in them. A name without any would be found in every title there is."""
    return [line for line in lines if plain(line)]


def id_of(name, subject):
    """A short name for our lists: "The chain rule" in "Calculus" becomes calculus/chain_rule.

    A formula also keeps its signs: they are all that tells "Integrals of 1/(x^2 + a^2)" from "Integrals of 1/(x^2 - a^2)".
    """
    return f"{_slug(subject)}/{_slug(name)}{signs(name)}"


def _slug(name):
    return "_".join(plain(name).removeprefix("the ").split())
