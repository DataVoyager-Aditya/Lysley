"""Finds video lessons on YouTube, and the chapters in them.

YouTube doesn't let programs listen to its videos. But many teachers write into the description where each topic begins, such as
"2:15 Threading the needle". That is enough to find the best minutes of a long lesson. A short video about one thing is a lesson too,
also without chapters.

  find      searches, and leaves out what we can't use
  choose    Prism says yes or no to each lesson: does it seem to teach what we need?

Nothing here gives a video points, because YouTube's rules forbid scores made from its data. There are only yes and no, and what
stays keeps the order in which YouTube found it.
"""

import re
from dataclasses import dataclass
from itertools import zip_longest

from languages import ALPHABETS, LANGUAGES, languages_named, name_of
from prism import YES
from words import alphabets, plain, printable

FEWEST_CHAPTERS = 3       # fewer times in a description are something else, such as "live at 5:30"
LONGEST_WHOLE = 12 * 60   # seconds. A longer video without chapters is no use, because nobody can tell where in it something is
LESSONS_AT_ONCE = 50      # for Prism, which has to answer within a minute

# These teachers say that their videos may not be part of something people pay for. Lysley is free today, but it isn't meant to stay
# free forever, so we ask them first. NPTEL also has channels with names like "IIT Kanpur July 2018".
ASK_FIRST = ("Khan Academy", "MIT OpenCourseWare", "NPTEL", "July 2018")

STAMP = re.compile(r"(?<![\d:.])(?:(\d{1,2}):)?(\d{1,3}):([0-5]\d)(?![\d:])")  # 2:15, 02:15 or 1:02:15
CLOCK = re.compile(r"^(?:(?!\d:\d\d).)*[^\W\d_].*\d:\d\d\s?[ap]\.?m\b", re.IGNORECASE)  # "Live at 8:00 PM", but not "2:30 AM and FM"
LINK = re.compile(r"https?://\S+|www\.\S+")
NUMBERING = re.compile(r"^(?:(?:chapter|part)\s*)?\d{1,2}\s*[.):]\s+", re.IGNORECASE)
AROUND_A_TIME = re.compile(r"[(\[{<][\s\-–—:|]*\0[\s\-–—:|\0]*[)\]}>]|\0")  # \0 stands where the time was
AROUND = " \t-–—:|·•,~→➡▶►⏩⏱⏰🕒📌✅👉"
ALONE = re.compile(r"^(?:[<>*_=.]+\s+)+|(?:\s+[<>*_=.]+)+$")  # as in "=> Loops", but not in "__init__" or ".NET"
SUBTITLES = re.compile(r"(?:\w+ ?(?:and|&|/) ?)*\w+ (?:subtitles?|subs|captions?)\b|\b(?:subtitles?|subs|captions?) in \w+(?: ?(?:and|&|/) ?\w+)*",
                       re.IGNORECASE)


@dataclass
class Chapter:
    name: str
    starts: int  # seconds from the beginning of the video
    ends: int


@dataclass
class Lesson:
    id: str
    title: str
    channel: str
    spoken: str     # the language, such as hi. Empty if nobody says
    seconds: int
    chapters: list  # empty if the whole video is about one thing


def find(searches, concept, language, youtube):
    """Lessons about a concept for a learner with this language, each one once.

    searches  [(words, length)], see youtube.py
    """
    found = [youtube.search(words, language, length) for words, length in searches]
    # The first one of each search, then the second one of each, and so on
    in_turns = dict.fromkeys(video for some in zip_longest(*found) for video in some if video)
    return usable(list(in_turns), concept, language, youtube)


def usable(videos, concept, language, youtube):
    """Those of these videos that we may show and that this learner understands, as Lessons."""
    facts = youtube.details(videos)
    return [_lesson(video, facts[video], concept, language) for video in videos if why_not(facts[video], concept, language) is None]


def why_not(facts, concept, language):
    """The first reason why we can't use a video, or None if we can. The facts come from youtube.py."""
    if facts is None:
        return "it was deleted or made private"
    if not facts["public"]:
        return "it is not public"
    if not facts["embeddable"]:
        return "its owner doesn't allow embedding"
    if not facts["plays_here"]:
        return "it is blocked in India"
    if facts["live"] or not facts["seconds"]:
        return "it is a live stream"
    if facts["age_restricted"]:
        return "it is for adults only"
    if facts["made_for_kids"]:
        return "it is made for kids"
    spoken = spoken_in(facts, concept)
    if spoken and not spoken & {language, "en"}:
        return "it is in another language"
    channel = plain(facts["channel"]).replace(" ", "")  # Khan Academy also has a channel called "khanacademymedicine"
    if any(plain(name).replace(" ", "") in channel for name in ASK_FIRST):
        return "we have to ask its teacher first"
    profile = getattr(concept, "profile", None)
    longest_whole = profile.span[1] * 60 if profile else LONGEST_WHOLE
    if facts["seconds"] > longest_whole and not chapters_in(facts["description"], facts["seconds"]):
        return "it is long and has no chapters"
    return None


def spoken_in(facts, concept):
    """In which languages a video seems to be, such as {"hi"}. Empty if nobody says.

    If its owner told YouTube another language than English, that is right. But many leave it at English: of 1,036 real videos, 15 with that
    label had "in Hindi" or something like it in their title. So then we look at the title, at the languages it names and at its letters.
    In a course about Hindi, every title has that word or those letters in it, so there they say nothing.
    """
    if facts["language"] not in ("", "en"):
        return {facts["language"]}
    taught = languages_named(f"{concept.name} {concept.subject}")
    named = languages_named(SUBTITLES.sub(" ", facts["title"])) - taught - {"sa"}  # Sanskrit is only in names, as in yoga
    letters = alphabets(facts["title"]) - {ALPHABETS.get(one) for one in taught}
    return named or {code for code, alphabet in ALPHABETS.items() if alphabet in letters} or {one for one in [facts["language"]] if one}


def _lesson(video, facts, concept, language):
    spoken = spoken_in(facts, concept)
    said = next((one for one in (language, "en") if one in spoken), "")
    return Lesson(video, facts["title"], facts["channel"], said, facts["seconds"], chapters_in(facts["description"], facts["seconds"]))


def chapters_in(description, seconds):
    """The chapters that a teacher has written into the description, in order. An empty list if there are none.

    If one of them begins after the end of the video, the teacher has cut the video afterwards. Then the other times are wrong as well.
    """
    runs = [[]]
    for line in description.splitlines():
        stamp = STAMP.search(line)
        if stamp and not CLOCK.search(line):
            hours, minutes, rest = (int(part or 0) for part in stamp.groups())
            at, name = hours * 3600 + minutes * 60 + rest, _name(line)
            if runs[-1] and at < runs[-1][-1][0]:  # the times go back, so here begins another list
                runs.append([])
            if name:
                runs[-1].append((at, name))
    starts = dict(max(runs, key=len))  # if two have the same time, the second one counts
    if len(starts) < FEWEST_CHAPTERS or max(starts) >= seconds:
        return []
    ends = [*list(starts)[1:], seconds]
    return [Chapter(name, at, end) for (at, name), end in zip(starts.items(), ends)]


def _name(line):
    """What a line says about its chapter, without the times and the decoration around it."""
    line = AROUND_A_TIME.sub(" ", STAMP.sub("\0", LINK.sub(" ", line))).strip(AROUND)
    line = ALONE.sub("", NUMBERING.sub("", ALONE.sub("", line)).strip(AROUND))
    for pair in ("()", "[]", "{}"):  # "range(start, end)" keeps its bracket, "Intro)" doesn't
        if line.count(pair[0]) != line.count(pair[1]):
            line = line.strip(pair + AROUND)
    return printable(line.rstrip(AROUND + ".="), 100) if plain(line) else ""


def choose(lessons, concept, goals, language, prism):
    """The lessons that seem to teach at least one of these goals. They stay in the same order, those in the learner's language first."""
    about = (f"A learner wants to learn: {concept.name} ({concept.subject}). The learner understands {languages_of(language)}.\n"
             "These are the goals:\n" + "\n".join(f"- {goal}" for goal in goals))
    yes = []
    for start in range(0, len(lessons), LESSONS_AT_ONCE):
        some = lessons[start:start + LESSONS_AT_ONCE]
        chances = prism.chances(about, {lesson.id: "Does this video teach a central skill of at least one goal, in a language that the learner "
                                        f"understands? We only know what its teacher writes about it. {described(lesson)}" for lesson in some})
        yes += [lesson for lesson in some if chances[lesson.id] >= YES]
    return sorted(yes, key=lambda lesson: lesson.spoken != language)


def described(lesson):
    """One line about a lesson, for Prism."""
    names = "; ".join(chapter.name for chapter in lesson.chapters)
    return printable(f'Title: "{lesson.title}". Language: {language_said(lesson)}. ' + (f"Chapters: {names}" if names else "No chapters."), 1_500)


def language_said(lesson):
    return name_of(lesson.spoken) if lesson.spoken in LANGUAGES else lesson.spoken or "not said"


def languages_of(language):
    return "English" if language == "en" else f"{name_of(language)} and English"
