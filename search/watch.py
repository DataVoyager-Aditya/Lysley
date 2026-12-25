"""Step 2 of the search: the AI watches the videos in the queues and notes which minutes teach what.

    python search/watch.py "chain rule"
    python search/watch.py "chain rule" --language hi

First it writes a card for each goal: what a good explanation has to say. Then it watches one video after
the other, always for the goal that has the fewest good clips. Another model takes a second look at every
clip. A goal is done when it has three good clips, or when four videos in a row had nothing good for it.

Everything is saved after each part of a video. When the free hours of a day are used up, run the same
command again the next day, and it goes on where it stopped.
"""

import argparse
import sys
from collections import Counter, namedtuple
from contextlib import closing

import brain
import eyes
import store
import websearch
import youtube
from candidates import build_queues, save
from cards import cards_of, questions_for
from eyes import EyesBusy, EyesError, EyesStop
from filters import for_school, why_not
from finders import FINDERS
from judge import check_words
from memory import Memory, open_memory
from notes import SHORTEST_CLIP, NotYet, clock, parts_of, second_look, watch_part
from opinions import look_for_opinions
from quota import WATCHING_A_DAY, Quota, QuotaError, WatchTime
from scout import find_teachers, has_to_look
from settings import secret, why_missing
from understand import LANGUAGES, CantTeach, concepts_in, id_of, study, title_words
from words import mentions_any, printable
from youtube import YouTubeError, YouTubeKeyError

ENOUGH = 3              # good clips for a goal
GIVE_UP = 4             # videos in a row that were chosen for a goal and had nothing good for it
OPENS_WITH = 0.9        # of the goals must have a clip, so that learners can start
NEW_CHANNEL_EVERY = 5   # videos. Otherwise a good teacher nobody knows would never get a chance
FAILURES_IN_A_ROW = 3   # then something is wrong with Gemini or with us, and not with the videos

Turn = namedtuple("Turn", "video finder goal")  # goal is "" for the first video of each queue


def find_the_words(clip, card):
    """What is wrong with a clip, as far as our own code can tell. The judge takes over when it has passed its exam."""
    return check_words([f"{line['says']} {line['shows']}" for line in clip.lines], card)


class Watcher:
    """Watches videos for one concept in one language."""

    def __init__(self, db, concept, cards, promises, queues, facts, gemini, note, check=find_the_words):
        self.db = db
        self.concept = concept
        self.cards = cards        # goal -> its card, or None if we couldn't get one
        self.promises = promises  # goal -> words in a title that promise it
        self.facts = facts        # video -> what YouTube told us about it
        self.gemini = gemini
        self.note = note
        self.check = check
        usable = {video for video, about in facts.items() if why_not(about, concept) is None and about["seconds"] >= SHORTEST_CLIP}
        self.for_pupils = {video for video in usable if for_school(facts[video]["title"])}
        self.usable = usable - self.for_pupils
        self.queues = {finder: [video for video in queue if self.may_watch(video)] for finder, queue in queues.items()}
        # The ordinary search finds many recommended teachers again. Their videos move over to the other ones like them, so that
        # the turns of the search go to teachers nobody has told us about.
        known = {self.channel(video) for video in self.queues["trusted"]}
        theirs = [video for video in self.queues["search"] if self.channel(video) in known]
        self.queues["trusted"] += [video for video in theirs if video not in self.queues["trusted"]]
        self.queues["search"] = [video for video in self.queues["search"] if video not in theirs]
        self.failures = 0         # videos in a row that didn't work
        self.no_second_look = 0   # clips in a row for which nobody answered
        self.unanswered = []      # videos in a row for which nobody answered
        self.must_wait = set()    # videos and clips that we don't ask about again in this run

    def may_watch(self, video):
        return video in self.usable

    def channel(self, video):
        return self.facts[video]["channel_id"]

    # What we have so far. We always count again from what is saved, so a crash can't make us count wrong.

    def watched(self):
        return store.watched(self.db, self.concept.id, self.concept.language)

    def clips(self, state=None):
        """The clips whose videos can still be shown. If one is gone, its goal is open again."""
        return [clip for clip in store.clips(self.db, self.concept.id, self.concept.language)
                if state in (None, clip.state) and self.may_watch(clip.video)]

    def good(self):
        """How many good clips each goal has."""
        return Counter(clip.goal for clip in self.clips("good"))

    def misses(self):
        """For each goal: how many videos in a row were chosen for it and had nothing good."""
        # A clip that waits for its second look may be good. If it turns out to be bad, we count again without it. A good clip
        # whose video is gone still counts here, because it shows that there are good ones for this goal.
        clips = store.clips(self.db, self.concept.id, self.concept.language)
        hopeful = {(clip.goal, clip.video) for clip in clips if clip.state != "bad"}
        misses = Counter()
        for row in self.watched():
            for goal in self.cards:
                if (goal, row["video_id"]) in hopeful:
                    misses[goal] = 0
                elif row["goal"] == goal and row["state"] == "done" and not row["gaps"]:  # if there is a gap, we can't know
                    misses[goal] += 1
        return misses

    def open_goals(self):
        """The goals that still need clips, the one that needs them most in front."""
        good, misses = self.good(), self.misses()
        # Some clips have to wait for their second look until tomorrow. If there are enough of them, more videos would be a waste.
        waiting = Counter(clip.goal for clip in self.clips("new") if clip.id in self.must_wait)
        needed = [goal for goal, card in self.cards.items() if card and good[goal] + waiting[goal] < ENOUGH and misses[goal] < GIVE_UP]
        return sorted(needed, key=lambda goal: (good[goal], misses[goal]))

    def can_open(self):
        """True if learners can start with this concept."""
        return len(self.good()) >= OPENS_WITH * len(self.cards)

    def had_its_turn(self):
        """True if the next concept may begin: learners can start here, or we can't find a first clip for any other goal today."""
        good = self.good()
        return self.can_open() or all(good[goal] for goal in self.open_goals())

    # Which video comes next

    def next_turn(self):
        """The next video, or None if no video or no goal is left."""
        rows = self.watched()
        for row in rows:
            if row["state"] == "begun" and row["video_id"] not in self.must_wait:  # the last run stopped in the middle of it
                if self.may_watch(row["video_id"]):
                    return Turn(row["video_id"], row["finder"], row["goal"])
                self.end(row["video_id"], "failed")  # it was deleted since then
        goals, seen = self.open_goals(), {row["video_id"] for row in rows}
        left = {finder: [video for video in queue if video not in seen] for finder, queue in self.queues.items()}
        if not goals:
            return None
        for finder, videos in left.items():
            if videos and not any(row["finder"] == finder and row["goal"] == "" for row in rows):
                return Turn(videos[0], finder, "")
        choices = [(place, video, finder) for finder, videos in left.items() for place, video in enumerate(videos)]
        return self.choose(goals[0], choices, rows) if choices else None

    def choose(self, goal, choices, rows):
        """The best video for one goal. These are all yes/no questions, the most important one first. No video gets points."""
        known = {row["channel"] for row in rows}
        has_this_goal = {self.channel(clip.video) for clip in self.clips("good") if clip.goal == goal}
        wants_new = (len(rows) + 1) % NEW_CHANNEL_EVERY == 0
        wants_search = 2 * sum(row["finder"] == "search" for row in rows) <= len(rows)

        def comes_first(choice):
            place, video, finder = choice
            return (wants_new and self.channel(video) in known,
                    not mentions_any(self.facts[video]["title"], self.promises.get(goal, [])),
                    self.channel(video) in has_this_goal,  # another teacher is worth more than a second clip of the same one
                    (finder == "search") != wants_search,
                    place)

        _, video, finder = min(choices, key=comes_first)
        return Turn(video, finder, goal)

    # Watching

    def run(self, until=lambda watcher: False):
        """Watch until every goal is done, no video is left, or "until" says that it is enough."""
        self.check_clips()  # some may be left from yesterday
        while not until(self):
            turn = self.next_turn()
            if turn is None:
                break
            self.watch(turn)

    def watch(self, turn):
        facts = self.facts[turn.video]
        rows = {row["video_id"]: row for row in self.watched()}
        if turn.video not in rows:
            store.begin_video(self.db, self.concept.id, self.concept.language, turn.video, facts["channel_id"], turn.finder, turn.goal)
        watched, busy = (rows[turn.video]["parts"], rows[turn.video]["busy"]) if turn.video in rows else (0, 0)
        parts = parts_of(facts["seconds"])
        self.note(f"Watching {facts['title']} ({facts['channel']}, {round(facts['seconds'] / 60)} min) ...")
        failed = False
        for number in range(watched, len(parts)):
            goals = self.goals_for(turn.video)
            if not goals:
                break
            clips, gap = [], False
            try:
                clips = watch_part(self.gemini, turn.video, *parts[number], goals)
                self.it_answers()
            except EyesStop:
                raise
            except EyesError as problem:
                self.note(f"  That didn't work. {problem}")
                nobody = isinstance(problem, EyesBusy)
                gap = True
                if nobody and not busy:  # perhaps it isn't the fault of the video. It gets one more chance in the next run
                    self.unanswered.append(turn.video)
                    self.must_wait.add(turn.video)
                elif number == 0:
                    self.end(turn.video, "failed")
                self.failures += nobody or not failed  # the parts of a video that was deleted count only once
                failed = True
                if self.failures == FAILURES_IN_A_ROW:
                    raise EyesStop(f"Gemini failed {FAILURES_IN_A_ROW} times in a row, so we stopped. The last time: {problem}") from None
                if nobody and not busy or number == 0:
                    return
            store.note_part(self.db, self.concept.id, self.concept.language, turn.video, number + 1, clips, gap)
            self.check_clips()
        self.end(turn.video, "done")
        self.note(f"  {len(self.good())} of {len(self.cards)} goals have a clip now.")

    def it_answers(self):
        """Gemini has watched something, so it isn't down. If it didn't answer before, that was the fault of those videos."""
        self.failures = 0
        while self.unanswered:
            store.note_busy(self.db, self.concept.id, self.concept.language, self.unanswered.pop())

    def end(self, video, state):
        store.end_video(self.db, self.concept.id, self.concept.language, video, state)

    def goals_for(self, video):
        """What we look for in a video: every goal that needs a clip and has none from this video yet."""
        good = self.good()
        have = {clip.goal for clip in self.clips("good") if clip.video == video}
        return [goal for goal, card in self.cards.items() if card and good[goal] < ENOUGH and goal not in have]

    def check_clips(self):
        """Find out if the new clips are good."""
        for clip in self.clips("new"):
            if clip.id in self.must_wait or clip.goal not in self.goals_for(clip.video):
                continue  # clips that we don't need stay as they are
            card = self.cards[clip.goal]
            wrong = self.check(clip, card)  # this comes first, because it costs no hours
            if not wrong:
                others = [one for one in self.clips() if one.id != clip.id]
                try:
                    lines = second_look(self.gemini, clip, self.facts[clip.video]["seconds"], others)
                    self.no_second_look = 0
                except NotYet:
                    continue  # we try again after the next video
                except EyesStop:
                    raise
                except EyesError as problem:
                    self.note(f"  A clip has to wait for its second look. {problem}")
                    self.must_wait.add(clip.id)
                    self.no_second_look += isinstance(problem, EyesBusy)
                    if self.no_second_look == FAILURES_IN_A_ROW:
                        raise EyesStop(f"Nobody answered about {FAILURES_IN_A_ROW} second looks in a row, so we stopped. {problem}") from None
                    continue
                if lines is None:
                    wrong = ["No other model could confirm what is in it."]
                elif not lines:
                    wrong = ["Another model found none of its lines."]
                elif lines != clip.lines:
                    clip.lines = lines
                    wrong = self.check(clip, card)
            self.decide(clip, " ".join(wrong))

    def decide(self, clip, why):
        clip.state, clip.why = "bad" if why else "good", why
        store.judge_clip(self.db, clip)


def line_up(concept, db, memory, ai, web, site, note, looked_up):
    """The queues of a concept. Step 1 makes them if there are none, if they were deleted after ten days, or if it had to stop early.

    looked_up  the subjects whose teachers we have already looked for in this run. If the web says nothing about them, we would
               ask it again for every concept.
    """
    if not site.key:
        raise YouTubeKeyError(f"We need a YouTube key first. {why_missing(youtube.KEY)}")
    _, complete = store.last_turn(db, concept.id, concept.language)
    if not complete or not store.queues(db, concept.id, concept.language):
        note(f"Looking for videos about {concept.name} ...")
        if concept.subject not in looked_up:
            find_teachers(concept.subject, concept.language, memory, ai, web, note)
            look_for_opinions(concept.subject, concept.language, memory, ai, web, note)
            looked_up.add(concept.subject)
        concept.teachers = memory.teachers(concept.subject, concept.language)
        result = build_queues(site, concept, note)
        if save(db, concept, result):
            store.note_turn(db, concept.id, concept.language, result.complete and not has_to_look(concept.subject, concept.language, memory))
        if not result.complete and not store.queues(db, concept.id, concept.language):
            raise YouTubeError("YouTube gave us no videos this time.")  # so it keeps its place in the line
    queues = store.queues(db, concept.id, concept.language)
    return {finder: queues.get(finder, []) for finder in FINDERS}


def get_cards(name, subject, language, memory, ai, note):
    """A concept with its cards and the words that promise its goals."""
    concept = study(name, subject, language, memory, ai)
    note(f"Getting the cards for {name} ready ...")
    cards = cards_of(concept, memory, ai, note)
    try:
        promises = title_words(concept, memory, ai)
    except brain.BrainStops:
        raise
    except brain.BrainError as problem:  # they only help to choose, so we can do without
        note(f"We don't know which titles promise which goal of {name}. {problem}")
        promises = {}
    return concept, cards, promises


class NobodyThinks:
    """Stands in for the AI when its units are used up. So we don't ask in vain for every concept that is left."""

    units = 0

    def __init__(self, problem):
        self.problem = problem

    def think(self, *task, **more):
        raise self.problem


def watch_for(wish, language, db, memory, ai, web, site, gemini, note):
    """Everything for one wish: first the cards, then the videos. Returns [(concept, cards, watcher or None)].

    Thinking and watching have separate free plans. So if one of them is used up, we go on with the other.
    """
    concepts = concepts_in(wish, memory, ai)
    turns = {concept: store.last_watched(db, id_of(*concept), language) for concept in concepts}
    done, looked_up, no_thinking, no_watching = {}, set(), False, False

    def stop_watching(problem):
        nonlocal no_watching
        no_watching = True
        note(f"NO MORE WATCHING FOR NOW. {problem}")

    # What never had its turn goes first, and then what had it longest ago. Clips are deleted after ten days. In the order of the
    # course, we would renew the first concepts for ever and never reach the last ones.
    for name, subject in sorted(concepts, key=turns.get):
        try:
            concept, cards, promises = get_cards(name, subject, language, memory, ai, note)
        except brain.BrainStops as problem:  # what is in the memory needs no thinking, so we go on with the other concepts
            if not no_thinking:
                note(f"NO MORE THINKING FOR NOW. {problem}")
                no_thinking, ai = True, NobodyThinks(problem)
            continue
        except brain.BrainError as problem:
            note(f"We skipped {name}. {problem}")
            continue
        done[name, subject] = (concept, cards, None)
        if no_watching:
            continue
        try:
            gemini.check()  # before we spend searches at YouTube
            queues = line_up(concept, db, memory, ai, web, site, note, looked_up)
            videos = [video for queue in queues.values() for video in queue]
            videos += [row["video_id"] for row in store.watched(db, concept.id, language)]
            videos += [clip.video for clip in store.clips(db, concept.id, language)]
            facts = site.details(list(dict.fromkeys(videos)))
            watcher = Watcher(db, concept, cards, promises, queues, facts, gemini, note)
            done[name, subject] = (concept, cards, watcher)
            if watcher.for_pupils:
                note(f"{len(watcher.for_pupils)} videos have a school class or a school exam in the title. They wait for the app for pupils.")
            watcher.run(until=Watcher.had_its_turn)
            if watcher.can_open() or not watcher.must_wait:  # what still waits goes first again in the next run
                store.note_watched(db, concept.id, language)
        except (EyesError, YouTubeKeyError, QuotaError) as problem:
            stop_watching(problem)
        except YouTubeError as problem:
            note(f"We couldn't get the videos of {name}. {problem}")

    for _, _, watcher in done.values():  # every concept can open before the first one gets its last clips
        if watcher and not no_watching:
            try:
                watcher.run()
            except (EyesError, QuotaError) as problem:
                stop_watching(problem)

    done = [done[concept] for concept in concepts if concept in done]
    try:  # the test questions come last, because nobody needs them to watch
        for concept, cards, _ in done:
            for card in filter(None, cards.values()):
                try:
                    questions_for(card, concept.subject, language, memory, ai)
                except brain.BrainStops:
                    raise
                except brain.BrainError as problem:
                    note(f"One goal has no test questions yet. {problem}")
    except brain.BrainStops as problem:
        note(f"The rest of the test questions has to wait. {problem}")
    return done


def show(concept, cards, watcher):
    print(f"\n{concept.name} ({concept.subject}, {concept.language})\n")
    clips, misses = (watcher.clips("good"), watcher.misses()) if watcher else ([], Counter())
    for number, (goal, card) in enumerate(cards.items(), start=1):
        print(f"  {number}. {printable(goal, 200)}")
        if card is None:
            print("     No card, because our models didn't agree on the right answer. So we look for no clips.")
            continue
        ours = [clip for clip in clips if clip.goal == goal]
        for clip in ours:
            about = watcher.facts[clip.video]
            print(f"     {clock(clip.starts)} to {clock(clip.ends)}, https://youtu.be/{clip.video}?t={clip.starts}\n"
                  f"       {printable(about['title'], 100)} ({printable(about['channel'], 60)})")
        if not ours:
            tried = f". {misses[goal]} videos in a row had nothing good" if misses[goal] else ""
            print(f"     Level: {card['level'] or 'not known yet'}. {len(card['steps'])} steps. No clip yet{tried}.")
    ready = sum(card is not None for card in cards.values())
    print(f"\n  {ready} of {len(cards)} goals have a card.")
    if watcher:
        states = Counter(row["state"] for row in watcher.watched())
        print(f"  {len(watcher.good())} of them have a clip. Learners {'can start' if watcher.can_open() else 'have to wait'}.\n"
              f"  Videos watched: {states['done'] + states['begun']}. Videos that didn't work: {states['failed']}. "
              f"Clips thrown out: {len(watcher.clips('bad'))}.")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows terminals can't print every alphabet otherwise
    parser = argparse.ArgumentParser(description="Let the AI watch the videos about whatever you want to learn.")
    parser.add_argument("wish", nargs="+", help="what you want to learn, in your own words: chain rule")
    parser.add_argument("--language", default="en", choices=LANGUAGES, help="en (the default) or hi")
    args = parser.parse_args()

    try:
        with store.only_one_run():
            watch_now(" ".join(args.wish), args.language)
    except store.AlreadyRunning as problem:
        sys.exit(str(problem))


def watch_now(wish, language):
    with closing(store.open_database()) as db, closing(open_memory()) as memory_db:
        ai = brain.Brain(secret(brain.ACCOUNT), secret(brain.TOKEN))
        watch_time = WatchTime(db)
        gemini = eyes.Eyes(secret(eyes.KEY), watch_time)
        try:
            done = watch_for(wish, language, db, Memory(memory_db), ai,
                             websearch.WebSearch(secret(websearch.KEY)),
                             youtube.YouTube(secret(youtube.KEY), Quota(db), store.SavedAnswers(db)), gemini,
                             note=lambda text: print(printable(text, 500), flush=True))
            for one in done:
                show(*one)
            if any(watcher for _, _, watcher in done):
                print("\nTitles, channels and lengths come from YouTube (https://www.youtube.com/t/terms). An AI chose the clips, not YouTube.")
        except (CantTeach, brain.BrainError) as problem:
            sys.exit(printable(str(problem), 500))
        except KeyboardInterrupt:  # Ctrl + C
            sys.exit("You stopped it. Run the same command again, and it goes on where it stopped.")
        finally:
            print(f"\nUsed today from this computer: {watch_time.used_today() / 3600:.1f} of {WATCHING_A_DAY // 3600} hours of video. "
                  f"In this run, Gemini used {gemini.tokens} tokens, and the thinking about {ai.units:.0f} units. "
                  f"{brain.FREE_UNITS} units a day are free.", flush=True)


if __name__ == "__main__":
    main()
