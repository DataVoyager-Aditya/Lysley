"""Step 1 of the search: line up the videos worth watching for whatever somebody wants to learn.

    python search/candidates.py "chain rule"
    python search/candidates.py "chain rule" --language hi

You write what you want to learn, in your own words. The AI works out which concepts that takes,
which words lead to lessons about them, and which teachers people recommend on the web. Then three
finders look on YouTube. We throw out the videos we can't use and save three queues, one per finder.
In step 2 the AI watches the videos in the queues and notes which minutes teach what. DESIGN.md
explains the whole search.
"""

import argparse
import sys
from collections import Counter
from contextlib import closing
from dataclasses import dataclass

import brain
import store
import websearch
import youtube
from filters import why_not
from finders import FINDERS, take_turns
from memory import Memory, open_memory
from opinions import look_for_opinions
from quota import DAILY_ALLOWANCE, Quota, QuotaError
from scout import find_teachers, has_to_look
from settings import secret, why_missing
from understand import LANGUAGES, CantTeach, concepts_in, id_of, study
from words import printable
from youtube import YouTubeError, YouTubeKeyError

MOST_PER_CHANNEL = 2  # at the front of each queue, so that one busy channel can't fill it
HOW_MANY_TO_SHOW = 5  # teachers, and videos per queue
EXAMPLES = 3          # titles per reason why we can't use a video. They show if a word list is wrong


@dataclass
class Result:
    queues: dict       # finder -> video ids, the one to watch first in front
    facts: dict        # video id -> what YouTube told us about it
    left_out: dict     # reason -> the videos we can't use because of it
    complete: bool     # False if a finder had to stop early
    no_searches: bool  # True if it stopped because today's searches are used up

    def videos(self):
        """How many different videos are in the queues."""
        return len({video for queue in self.queues.values() for video in queue})


def build_queues(site, concept, note):
    """Ask every finder, check every video, and make one queue per finder."""
    found, everything, complete, no_searches = {}, [], True, False
    for name, finder in FINDERS.items():
        found[name] = []
        try:
            for line in finder(site, concept, note):
                found[name].append(line)
                everything += line
        except YouTubeKeyError:
            raise
        except (YouTubeError, QuotaError) as problem:
            note(f"The {name} finder stopped early. {problem}")
            complete = False
            no_searches = isinstance(problem, QuotaError)

    facts = site.details(everything)
    reasons = {video: why_not(facts[video], concept) for video in facts}
    left_out = {}
    for video, reason in reasons.items():
        if reason:
            left_out.setdefault(reason, []).append(video)

    queues = {}
    for name, lines in found.items():
        # Throw out first, then take turns: a video we can't use must not cost its line a turn.
        usable = [[video for video in line if reasons[video] is None] for line in lines]
        queues[name] = few_per_channel_first(take_turns(usable), facts)
    return Result(queues, facts, left_out, complete, no_searches)


def few_per_channel_first(videos, facts):
    """Every channel keeps two places in front. Its other videos go to the back, in the same order."""
    front, back, used = [], [], Counter()
    for video in videos:
        channel = facts[video]["channel_id"]
        used[channel] += 1
        (front if used[channel] <= MOST_PER_CHANNEL else back).append(video)
    return front + back


def save(db, concept, result):
    """Save the queues, but never let a run that was cut short replace a longer queue. Says if it saved."""
    if not result.complete:
        for finder, length in store.queue_lengths(db, concept.id, concept.language).items():
            if len(result.queues[finder]) < length:
                return False
    store.save_queues(db, concept.id, concept.language, result.queues)
    return True


def show(concept, result):
    print(f"\n{concept.name} ({concept.subject}, {concept.language})")
    print("\nWHAT A LEARNER CAN DO AT THE END")
    for number, goal in enumerate(concept.goals, start=1):
        print(f"  {number}. {printable(goal, 200)}")

    print(f"\nTEACHERS THAT PEOPLE ON THE WEB RECOMMEND: {len(concept.teachers)}")
    for number, teacher in enumerate(concept.teachers[:HOW_MANY_TO_SHOW], start=1):
        print(f"  {number}. {printable(teacher.name, 80)}. Votes: {teacher.votes}. Other websites: {teacher.others}")
        who, why, page = next((one for one in teacher.reasons if one[1]), teacher.reasons[0])
        print(f"     {who}: {printable(why, 200) or 'gives no reason'}\n     {printable(page, 200)}")
        if teacher.threads:
            print(f"     What people say in discussions: praise {teacher.threads_with('praise')}, "
                  f"warnings {teacher.threads_with('warning')}, neither {teacher.threads_with('neither')}")
            for verdict, page in teacher.threads:
                print(f"     {verdict}: {printable(page, 200)}")

    print(f"\nVIDEOS FOR THE AI TO WATCH: {result.videos()}\n")
    for finder, queue in result.queues.items():
        print(f"{finder.upper()}: {len(queue)} in the queue")
        for place, video in enumerate(queue[:HOW_MANY_TO_SHOW], start=1):
            about = result.facts[video]
            print(f"  {place}. {printable(about['title'], 100)}")
            print(f"     {printable(about['channel'], 100)}, {round(about['seconds'] / 60)} min, "
                  f"https://youtu.be/{video}")
        print()
    print("CAN'T BE USED, with a few examples")
    for reason, videos in sorted(result.left_out.items(), key=lambda one: len(one[1]), reverse=True):
        print(f"  {len(videos):4} because {reason}")
        for video in videos[:EXAMPLES]:
            about = result.facts[video]
            if about:  # YouTube tells us nothing about a video that is gone
                print(f"         {printable(about['title'], 80)} ({printable(about['channel'], 40)})")


def line_up(wish, language, db, memory, ai, web, site, note):
    """Everything for one wish, one concept after the other.

    A whole course takes many days, and queues disappear after ten. So what never had its turn goes first, and then
    what had it longest ago. In the order of the course, we would renew the first concepts for ever and never reach the last.
    """
    concepts = concepts_in(wish, memory, ai)
    alone = len(concepts) == 1
    if not alone:
        note(f"This takes {len(concepts)} concepts: {', '.join(name for name, _ in concepts)}")
    teachers = {}  # subject -> whom people recommend for it
    unfinished = []
    turns = {concept: store.last_turn(db, id_of(*concept), language) for concept in concepts}
    for number, (name, subject) in sorted(enumerate(concepts, start=1), key=lambda one: turns[one[1]][0]):
        when, was_complete = turns[name, subject]
        if not alone:
            if was_complete and store.queue_lengths(db, id_of(name, subject), language):
                continue  # done on an earlier day
            # Whatever goes wrong from here on, the others go first next time. One bad concept must not block a course.
            store.note_turn(db, id_of(name, subject), language, complete=False)
        try:
            concept = study(name, subject, language, memory, ai)
        except brain.BrainError as problem:
            if alone or isinstance(problem, brain.BrainStops):
                raise
            note(f"We skipped {name}. {problem}")
            unfinished.append(f"work out {name}")
            continue
        if subject not in teachers:
            find_teachers(subject, language, memory, ai, web, note)
            look_for_opinions(subject, language, memory, ai, web, note)
            teachers[subject] = memory.teachers(subject, language)
        concept.teachers = teachers[subject]
        note(f"Asking YouTube about {name} ...")
        result = build_queues(site, concept, note)
        if not alone and not result.complete:  # half a queue would look as if this concept were done
            if result.no_searches:  # that isn't its fault, so it keeps its place in the line
                store.note_turn(db, concept.id, language, complete=False, when=when)
            ready = sum(bool(store.queue_lengths(db, id_of(*one), language)) for one in concepts)
            raise YouTubeError(f"{ready} of {len(concepts)} concepts have their videos now. Run the same command again, "
                               "tomorrow if today's searches are used up. It goes on where it stopped.")
        if not result.complete:
            unfinished.append(f"look for more videos about {name}")
        if not result.facts:
            note(f"We found no videos at all about {name}, so nothing was saved.")
            continue
        saved = save(db, concept, result)
        if saved:  # if not, the turn it had before still counts
            store.note_turn(db, concept.id, language, result.complete and not has_to_look(subject, language, memory))
        if alone:
            show(concept, result)
        else:
            note(f"{number} of {len(concepts)}, {name}: {result.videos()} videos for the AI to watch.")
        if not saved:
            note("NOT SAVED. This run was cut short and a queue got shorter, so we keep the queues from last time.")
    unfinished += [f"look for teachers of {subject}" for subject in teachers if has_to_look(subject, language, memory)]
    if unfinished:
        note(f"NOT FINISHED. The AI still has to {', '.join(unfinished)}. If a line above says what stopped it, solve that "
             "first. Then run the same command again.")
    elif not alone:
        note("Every concept has had its turn. To see the goals, teachers and videos of one of them, type only its name, "
             f"such as: {concepts[0][0]}")


def main():
    # Windows terminals can't print every alphabet unless we ask for it.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Line up the videos worth watching for whatever you want to learn.")
    parser.add_argument("wish", nargs="+", help="what you want to learn, in your own words: chain rule")
    parser.add_argument("--language", default="en", choices=LANGUAGES, help="en (the default) or hi")
    args = parser.parse_args()
    if secret(youtube.KEY) is None:
        sys.exit(f"We need a YouTube key first. {why_missing(youtube.KEY)}")

    with closing(store.open_database()) as db, closing(open_memory()) as memory_db:
        quota = Quota(db)
        ai = brain.Brain(secret(brain.ACCOUNT), secret(brain.TOKEN))
        try:
            line_up(" ".join(args.wish), args.language, db, Memory(memory_db), ai,
                    websearch.WebSearch(secret(websearch.KEY)),
                    youtube.YouTube(secret(youtube.KEY), quota, store.SavedAnswers(db)),
                    note=lambda text: print(printable(text, 500), flush=True))
            print("\nTitles, channels and lengths come from YouTube (https://www.youtube.com/t/terms). "
                  "The goals, teachers, queues and reasons are ours, made by an AI.")
        except (CantTeach, brain.BrainError, YouTubeError, QuotaError) as problem:
            sys.exit(printable(str(problem), 500))
        except KeyboardInterrupt:  # Ctrl + C
            sys.exit("You stopped it. Run the same command again, and it goes on where it stopped.")
        finally:
            print(f"\nUsed today from this computer: {quota.used_today('search')} of {DAILY_ALLOWANCE['search']} YouTube "
                  f"searches and {quota.used_today('other')} of {DAILY_ALLOWANCE['other']} other calls. "
                  f"The AI used about {ai.units:.0f} units in this run, and {brain.FREE_UNITS} a day are free.", flush=True)


if __name__ == "__main__":
    main()
