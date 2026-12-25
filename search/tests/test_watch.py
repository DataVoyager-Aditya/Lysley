import contextlib
import json
import random
import re
import shutil
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from datetime import datetime, timezone
from io import BytesIO, StringIO, TextIOWrapper
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import memory
import store
import watch
import web
from brain import BrainError, BrainStops
from eyes import MODELS, EyesBusy, EyesStop
from quota import QuotaError
from tests.fakes import FakeAI, FakeGemini, FakeYouTube, Scene, gemini_error, video
from understand import Concept, id_of
from watch import Watcher, show, watch_for
from youtube import YouTubeError, YouTubeKeyError

GOALS = ["Powers", "Roots", "Proof"]
CARD = {"knows": "Something.", "steps": ["Begin", "Go on", "End"], "task": "Do it.", "solution": "So.", "answer": "1", "mistake": "Not doing it.",
        "level": "school"}


def concept(goals=GOALS, language="en"):
    return Concept("calculus/chain_rule", "The chain rule", "Calculus", language, list(goals), ["chain rule"], ["probability"], [], [])


def cards(goals=GOALS):
    return {goal: {**CARD, "goal": goal, "words": [[f"{step}{plain_name(goal)}"] for step in ("begin", "middle", "finish")]} for goal in goals}


def plain_name(goal):
    return "".join(c for c in goal.lower() if c.isalnum())


def lines(goal, video, without=()):
    """What a teacher says about a goal. Every video has words of its own, so that no line could be true in another one."""
    chance = random.Random(f"{goal} {video}")
    return [f"{step}{plain_name(goal)} " + " ".join("".join(chance.choices("bcdfgklmnprst", k=6)) for _ in range(6)) + (f" = {chance.randint(1, 9)}" if step == "middle" else "")
            for step in ("begin", "middle", "finish") if step not in without]


def lesson(video, *goals, bad=(), start=0):
    """A video that teaches some goals, two minutes each. For the bad ones it leaves out two steps."""
    return [Scene(start + 130 * place, start + 130 * place + 120, goal, lines(goal, video, ("begin", "finish") if goal in bad else ()))
            for place, goal in enumerate((*goals, *bad))]


def facts(title="The chain rule", channel="UC-1", seconds=900, **more):
    return {"title": title, "channel_id": channel, "channel": f"{channel} channel", "language": "", "seconds": seconds, "live": False, "public": True,
            "embeddable": True, "made_for_kids": False, "age_restricted": False, "plays_here": True, **more}


class Watching(unittest.TestCase):
    def setUp(self):
        self.db = store.open_database(":memory:")
        self.addCleanup(self.db.close)
        self.gemini, self.notes, self.facts = FakeGemini(), [], {}
        allowed = mock.patch("eyes.MAY_WATCH", True)
        allowed.start()
        self.addCleanup(allowed.stop)

    def add(self, video, *goals, bad=(), title="The chain rule", channel=None, seconds=900, **more):
        self.gemini.lessons[video] = lesson(video, *goals, bad=bad)
        self.facts[video] = facts(title, channel or f"UC-{video}", seconds, **more)

    def watcher(self, goals=GOALS, promises=None, no_card=(), **queues):
        ours = {goal: None if goal in no_card else card for goal, card in cards(goals).items()}
        queues = {finder: queues.get(finder, []) for finder in ("trusted", "courses", "search")}
        return Watcher(self.db, concept(goals), ours, promises or {goal: [goal] for goal in goals}, queues, self.facts,
                       self.gemini.eyes(self.db), self.notes.append)

    def videos(self):
        """The videos that were watched, in order, without second looks."""
        return [one.video for one in self.gemini.questions if one.task.startswith("You watch")]

    def states(self):
        return Counter((clip.goal, clip.state) for clip in store.clips(self.db, "calculus/chain_rule", "en"))


class Clips(Watching):
    def test_from_videos_to_good_clips(self):
        for video in "abcd":
            self.add(video, *GOALS)
        watcher = self.watcher(search=list("abcd"))
        watcher.run()
        self.assertEqual(self.videos(), list("abc"))  # then every goal has three
        self.assertEqual(self.states(), {(goal, "good"): 3 for goal in GOALS})
        self.assertEqual(watcher.open_goals(), [])
        self.assertTrue(watcher.can_open())

    def test_a_clip_with_gaps_is_thrown_out_before_it_costs_a_second_look(self):
        self.add("a", "Powers", "Proof", bad=["Roots"])
        self.watcher(search=["a"]).run()
        self.assertEqual(self.states(), {("Powers", "good"): 1, ("Proof", "good"): 1, ("Roots", "bad"): 1})
        bad = next(clip for clip in store.clips(self.db, "calculus/chain_rule", "en") if clip.state == "bad")
        self.assertEqual(bad.why, "Step 1 is missing. Step 3 is missing.")
        self.assertEqual(len(self.gemini.questions), 3)  # one for the video and one for each good clip

    def test_steps_that_were_made_up(self):
        self.add("a", "Roots", bad=["Powers"])
        self.gemini.invents["a", "Powers"] = [line for line in lines("Powers", "elsewhere") if "middle" not in line]
        self.watcher(search=["a"]).run()
        self.assertEqual(self.states(), {("Powers", "bad"): 1, ("Roots", "good"): 1})
        clip = next(clip for clip in store.clips(self.db, "calculus/chain_rule", "en") if clip.goal == "Powers")
        self.assertEqual([line["says"] for line in clip.lines], lines("Powers", "a", ("begin", "finish")))  # what is left is true

    def test_a_clip_that_was_made_up_completely(self):
        self.add("a", "Roots")
        self.gemini.lessons["a"].append(Scene(500, 600, "Powers", []))
        self.gemini.invents["a", "Powers"] = lines("Powers", "elsewhere")
        self.watcher(search=["a"]).run()
        self.assertEqual(self.states(), {("Powers", "bad"): 1, ("Roots", "good"): 1})
        clip = next(clip for clip in store.clips(self.db, "calculus/chain_rule", "en") if clip.goal == "Powers")
        self.assertEqual((clip.why, len(clip.lines)), ("Another model found none of its lines.", 3))

    def test_clips_of_a_video_that_is_gone(self):
        for video in "abcd":
            self.add(video, *GOALS)
        self.watcher(search=list("abcd")).run()
        self.facts["a"]["embeddable"] = False
        watcher = self.watcher(search=list("abcd"))
        self.assertEqual(watcher.good(), {goal: 2 for goal in GOALS})
        watcher.run()
        self.assertEqual((self.videos(), watcher.good()), (list("abcd"), {goal: 3 for goal in GOALS}))

    def test_when_the_next_concept_may_begin(self):
        self.add("a", *GOALS), self.add("b", *GOALS)
        watcher = self.watcher([*GOALS, "Nothing"], no_card=["Nothing"], search=["a", "b"])
        self.assertFalse(watcher.had_its_turn())
        watcher.run(until=Watcher.had_its_turn)
        self.assertFalse(watcher.can_open())  # one goal of four has no card, so learners can never start here
        self.assertEqual(self.videos(), ["a"])  # but that doesn't hold up the next concept

    def test_the_first_clip_waits_until_there_is_another_one(self):
        self.add("a", "Powers")
        self.add("b", "Roots")
        watcher = self.watcher(search=["a", "b"])
        watcher.watch(watcher.next_turn())
        self.assertEqual(self.states(), {("Powers", "new"): 1})
        watcher.run()
        self.assertEqual(self.states(), {("Powers", "good"): 1, ("Roots", "good"): 1})

    def test_nobody_checks_their_own_work(self):
        self.add("a", *GOALS)
        self.watcher(search=["a"]).run()
        self.assertEqual([one.model for one in self.gemini.questions], [MODELS[0]] + [MODELS[1]] * 3)

    def test_a_clip_that_no_model_confirms(self):
        self.add("a", "Powers", "Roots")
        self.gemini.careless = set(MODELS)
        self.watcher(search=["a"]).run()
        self.assertEqual(self.states(), {("Powers", "bad"): 1, ("Roots", "bad"): 1})

    def test_only_goals_that_need_a_clip_are_asked_for(self):
        for video in "abcd":
            self.add(video, "Powers", *(["Roots"] if video == "d" else []))
        self.watcher(no_card=["Proof"], search=list("abcd")).run()
        first, *_, last = [one.task for one in self.gemini.questions if one.task.startswith("You watch")]
        self.assertIn("1. Powers\n2. Roots", first)
        self.assertNotIn("Proof", first)  # it has no card, so nobody could check a clip
        self.assertIn("1. Roots", last)
        self.assertNotIn("Powers", last)


class LongVideos(Watching):
    def setUp(self):
        super().setUp()
        self.facts["long"] = facts(seconds=5400)  # four parts, and each one begins 1260 seconds after the last one
        self.gemini.lessons["long"] = [*lesson("long", "Powers"), *lesson("long2", "Roots", start=2000), *lesson("long3", "Powers", start=4500)]

    def parts(self):
        return [one.start for one in self.gemini.questions if one.task.startswith("You watch")]

    def test_part_by_part_and_one_good_clip_for_each_goal(self):
        watcher = self.watcher(search=["long"])
        watcher.run()
        self.assertEqual(self.parts(), [0, 1260, 2520, 3780])
        self.assertEqual(self.states(), {("Powers", "good"): 1, ("Roots", "good"): 1})  # it doesn't look for powers any more
        self.assertNotIn("Powers", self.gemini.questions[-1].task)

    def test_it_goes_on_with_the_next_part_on_the_next_day(self):
        watcher = self.watcher(search=["long"])
        watcher.gemini.watch_time.note(8 * 3600 - 2 * 1750)
        with self.assertRaises(QuotaError):
            watcher.run()
        self.assertEqual(self.parts(), [0, 1260])
        self.db.execute("delete from watch_log")
        self.add("other", "Proof")
        self.watcher(trusted=["other"], search=["long"]).run()
        self.assertEqual(self.parts()[:4], [0, 1260, 2520, 3780])  # the video from yesterday comes first
        self.assertEqual(self.videos()[4:], ["other"])

    def test_one_part_that_fails(self):
        ask = self.gemini.watch
        def watch(task, scenes, model, video, start, end):
            if start == 1260 and task.startswith("You watch"):
                raise gemini_error(400, "invalid_request")
            return ask(task, scenes, model, video, start, end)
        self.gemini.watch = watch
        self.watcher(search=["long"]).run()
        self.assertEqual(sorted(set(self.parts())), [0, 1260, 2520, 3780])
        self.assertEqual(store.watched(self.db, "calculus/chain_rule", "en")[0]["state"], "done")

    def test_a_part_without_an_answer_says_nothing_about_a_goal(self):
        for number in range(6):
            self.add(f"v{number}", "Powers", seconds=2400)
            self.gemini.refuses[f"v{number}", 1020] = gemini_error(400, "invalid_request")
        watcher = self.watcher(["Powers", "Roots"], search=[f"v{number}" for number in range(6)])
        watcher.run()
        self.assertEqual({row["gaps"] for row in watcher.watched()}, {1})
        self.assertEqual(watcher.misses()["Roots"], 0)  # perhaps they were in these parts

    def test_a_part_that_nobody_answers_about(self):
        self.add("other", "Proof")
        self.gemini.refuses["long", 1260] = gemini_error(503, "unavailable")
        queues = {"trusted": ["long"], "search": ["other"]}
        self.watcher(**queues).run()
        self.assertEqual((sorted(set(self.parts())), self.videos()[-1]), ([0, 1260], "other"))  # it is left for the next run
        self.watcher(**queues).run()
        row = store.watched(self.db, "calculus/chain_rule", "en")[0]
        self.assertEqual([row[name] for name in ("video_id", "parts", "gaps", "state")], ["long", 4, 1, "done"])  # and then left out

    def test_a_video_that_was_deleted_since_yesterday(self):
        watcher = self.watcher(search=["long"])
        watcher.gemini.watch_time.note(8 * 3600 - 2 * 1750)
        with self.assertRaises(QuotaError):
            watcher.run()
        self.db.execute("delete from watch_log")
        self.facts["long"] = None
        self.gemini.questions.clear()
        self.watcher(search=["long"]).run()
        self.assertEqual(self.gemini.questions, [])
        self.assertEqual(store.watched(self.db, "calculus/chain_rule", "en")[0]["state"], "failed")
        self.assertNotIn("new", {state for _, state in self.states()})


class NextVideo(Watching):
    def test_the_first_of_each_queue_comes_first(self):
        for video in "abcxyz":
            self.add(video)
        self.watcher(trusted=["a", "b"], courses=["a", "x"], search=["b", "y", "z"]).run()
        self.assertEqual(self.videos()[:3], ["a", "x", "y"])  # b is by a recommended teacher, so it doesn't use up a turn of the search
        self.assertEqual([(row["finder"], row["goal"]) for row in store.watched(self.db, "calculus/chain_rule", "en")][:4],
                         [("trusted", ""), ("courses", ""), ("search", ""), ("search", "Powers")])

    def next_after(self, watched, goal="Powers", **queues):
        """Which video comes next after these, given as (video, finder)."""
        watcher = self.watcher([goal], **queues)
        for video, finder in watched:
            store.begin_video(self.db, "calculus/chain_rule", "en", video, self.facts[video]["channel_id"], finder, "")
            store.end_video(self.db, "calculus/chain_rule", "en", video, "done")
        return watcher.next_turn()

    def test_a_title_that_promises_the_goal(self):
        self.add("a"), self.add("b"), self.add("c", title="Chain rule: powers of brackets"), self.add("d", title="Chain rule")
        self.assertEqual(self.next_after([("a", "search")], search=["a", "b", "c"], trusted=["d"])[0], "d")  # the front of the other queue
        self.db.execute("delete from watched")
        self.assertEqual(self.next_after([("a", "search")], search=["a", "b", "c"]), ("c", "search", "Powers"))

    def test_half_of_them_come_from_the_search(self):
        for video in "abcdef":
            self.add(video)
        queues = {"trusted": ["a", "b", "c"], "search": ["d", "e", "f"]}
        self.assertEqual(self.next_after([("a", "trusted"), ("d", "search")], **queues)[1], "search")
        self.db.execute("delete from watched")
        self.assertEqual(self.next_after([("a", "trusted"), ("d", "search"), ("e", "search")], **queues)[1], "trusted")

    def test_every_fifth_from_a_channel_we_havent_watched(self):
        for video in "abcde":
            self.add(video, channel="UC-same", title="The chain rule: powers")
        self.add("new", channel="UC-new")
        queue = [*"abcde", "new"]
        self.assertEqual(self.next_after([(video, "search") for video in "abcd"], search=queue)[0], "new")
        self.db.execute("delete from watched")
        self.assertEqual(self.next_after([(video, "search") for video in "abc"], search=queue)[0], "d")

    def test_another_teacher_rather_than_the_same_one_again(self):
        self.add("a", *GOALS, channel="UC-same"), self.add("b", channel="UC-same"), self.add("c")
        watcher = self.watcher(search=["a", "b", "c"])
        watcher.watch(watcher.next_turn())
        self.assertEqual(watcher.next_turn().video, "c")

    def test_what_the_search_finds_of_recommended_teachers(self):
        self.add("a", channel="UC-known"), self.add("b", channel="UC-known"), self.add("c"), self.add("d", title="Chain rule, class 12")
        watcher = self.watcher(trusted=["a"], search=["a", "b", "c", "d"])
        self.assertEqual(watcher.queues, {"trusted": ["a", "b"], "courses": [], "search": ["c"]})

    def test_giving_up_on_a_goal(self):
        for number in range(9):
            self.add(f"v{number}", "Powers")
        watcher = self.watcher(["Powers", "Roots"], search=[f"v{number}" for number in range(9)])
        watcher.run()
        self.assertEqual(watcher.misses()["Roots"], 4)
        self.assertEqual(watcher.good(), {"Powers": 3})
        self.assertLess(len(self.videos()), 9)

    def test_a_goal_whose_clip_is_gone_is_open_again(self):
        for video, *goals in (("a",), ("b",), ("c",), ("d", "Powers"), ("e",), ("f",), ("g",)):
            self.add(video, *goals)
        self.watcher(["Powers"], search=list("abcdefg")).run()
        self.facts["d"]["embeddable"] = False
        watcher = self.watcher(["Powers"], search=list("abcdefg"))
        self.assertEqual((watcher.good()["Powers"], watcher.misses()["Powers"], watcher.open_goals()), (0, 3, ["Powers"]))

    def test_a_good_clip_sets_the_count_back(self):
        for video, *goals in (("a",), ("b",), ("c",), ("d", "Powers", "Roots"), ("e",), ("f",), ("g",), ("h",), ("i",)):
            self.add(video, *goals)
        watcher = self.watcher(["Powers"], search=list("abcdefghi"))
        watcher.run()
        self.assertEqual(self.videos(), list("abcdefgh"))  # b and c had nothing, d had something, and then four in a row had nothing
        clip, = watcher.clips()
        watcher.decide(clip, "It is bad.")
        self.assertEqual(watcher.misses()["Powers"], 7)  # the front of the queue wasn't chosen for a goal, so it doesn't count

    def test_videos_that_may_not_be_watched(self):
        self.add("school", title="Chain rule | Class 12 CBSE"), self.add("other", title="Integration"), self.add("closed", embeddable=False)
        self.add("short", seconds=9), self.add("fine")
        self.facts["gone"] = None
        watcher = self.watcher(search=["school", "other", "closed", "gone", "short", "fine"])
        watcher.run()
        self.assertEqual(self.videos(), ["fine"])
        self.assertEqual(watcher.for_pupils, {"school"})


class WhenGeminiFails(Watching):
    def test_videos_that_it_cannot_open(self):
        for video in "abcdef":
            self.add(video, *GOALS)
        for video in "ac":
            del self.gemini.lessons[video]
        self.watcher(search=list("abcdef")).run()
        states = {row["video_id"]: row["state"] for row in store.watched(self.db, "calculus/chain_rule", "en")}
        self.assertEqual(states, {"a": "failed", "b": "done", "c": "failed", "d": "done", "e": "done"})

    def test_failures_with_good_videos_between_them(self):
        for video in "abcdefg":
            self.add(video, "Powers")
        for video in "ace":
            del self.gemini.lessons[video]
        self.watcher(search=list("abcdefg")).run()
        self.assertEqual(self.states(), {("Powers", "good"): 3})

    def test_a_video_that_nobody_ever_answers_about(self):
        for video in "abc":
            self.add(video, *GOALS)
        for error in (gemini_error(500, "internal"), gemini_error(503, "unavailable"), web.WebError("too slow", 408)):
            with self.subTest(error=str(error)):
                self.db.execute("delete from watched"), self.db.execute("delete from clips"), self.db.execute("delete from watch_log")
                self.gemini.refuses = {"a": error}
                for state in ("begun", "failed", "failed"):  # it gets one more chance in the next run
                    self.watcher(search=list("abc")).run()
                    self.assertEqual([row["state"] for row in store.watched(self.db, "calculus/chain_rule", "en")], [state, "done", "done"])
                self.assertEqual(self.states(), {(goal, "good"): 2 for goal in GOALS})

    def test_gemini_is_down_for_a_while(self):
        for video in "abcde":
            self.add(video, *GOALS)
        self.gemini.refuses = {model: gemini_error(503, "unavailable") for model in MODELS}
        with self.assertRaisesRegex(EyesStop, "3 times in a row"):
            self.watcher(search=list("abcde")).run()
        self.assertEqual([row["state"] for row in store.watched(self.db, "calculus/chain_rule", "en")], ["begun"] * 3)
        self.gemini.refuses = {}
        self.gemini.questions.clear()
        self.watcher(search=list("abcde")).run()
        self.assertEqual(self.videos(), list("abc"))  # no good video is lost
        self.assertEqual(self.states(), {(goal, "good"): 3 for goal in GOALS})

    def test_gemini_is_down_in_two_runs(self):
        for video in "abcde":
            self.add(video, *GOALS)
        self.gemini.refuses = {model: gemini_error(503, "unavailable") for model in MODELS}
        for _ in range(2):
            with self.assertRaisesRegex(EyesStop, "3 times in a row"):
                self.watcher(search=list("abcde")).run()
        self.gemini.refuses = {}
        self.gemini.questions.clear()
        self.watcher(search=list("abcde")).run()
        self.assertEqual(self.videos(), list("abc"))  # nobody has answered about any video, so it wasn't their fault

    def test_nobody_answers_the_second_looks(self):
        for number in range(9):
            self.add(f"v{number}", *GOALS)
        self.gemini.refuses = {model: gemini_error(503, "unavailable") for model in MODELS[1:]}
        queue = [f"v{number}" for number in range(9)]
        with self.assertRaisesRegex(EyesStop, "3 second looks in a row"):
            self.watcher(search=queue).run()
        self.assertEqual(self.videos(), ["v0"])  # more videos would only make more clips that wait
        self.gemini.refuses = {}
        self.watcher(search=queue).run()
        self.assertEqual((self.states(), self.videos()), ({(goal, "good"): 3 for goal in GOALS}, ["v0", "v1", "v2"]))

    def test_unanswered_second_looks_with_good_ones_between_them(self):
        for video in "abcdef":  # each one teaches one goal at another time, so we can choose for which clip nobody answers
            self.add(video, "Powers" if video in "abc" else "Roots")
        watcher = self.watcher(["Powers", "Roots"], search=list("abcdef"))
        def look(eyes, clip, *_):
            if clip.video in "ace":
                raise EyesBusy("busy")
            return clip.lines
        with mock.patch("watch.second_look", look):
            watcher.run()
        self.assertEqual(self.states(), {("Powers", "new"): 2, ("Powers", "good"): 1, ("Roots", "new"): 1, ("Roots", "good"): 2})

    def test_enough_clips_are_waiting_for_tomorrow(self):
        for number in range(9):
            self.add(f"v{number}", *GOALS)
        self.gemini.refuses = {MODELS[1]: gemini_error(429, "quota_exceeded")}  # the big model has few questions a day
        self.gemini.careless = {MODELS[2]}
        watcher = self.watcher(search=[f"v{number}" for number in range(9)])
        watcher.run()
        self.assertEqual((self.states(), len(self.videos())), ({(goal, "new"): 3 for goal in GOALS}, 3))
        self.assertTrue(watcher.had_its_turn())

    def test_a_long_lecture_that_was_deleted_overnight(self):
        self.add("lecture", seconds=18_000), self.add("a", *GOALS)
        store.begin_video(self.db, "calculus/chain_rule", "en", "lecture", "UC-1", "search", "")
        store.note_part(self.db, "calculus/chain_rule", "en", "lecture", 1, [])
        del self.gemini.lessons["lecture"]
        self.watcher(search=["lecture", "a"]).run()  # all its parts count as one failure
        self.assertEqual(self.states(), {(goal, "good"): 1 for goal in GOALS})

    def test_a_second_look_that_nobody_answers(self):
        self.add("a", *GOALS), self.add("b", *GOALS)
        self.gemini.refuses = {("a", 0): gemini_error(503, "unavailable")}  # the first clip begins there
        look, self.gemini.refuses = self.gemini.refuses, {}
        watcher = self.watcher(search=["a", "b"])
        with mock.patch.object(watcher, "check_clips"):
            watcher.watch(watcher.next_turn())
        self.gemini.refuses = look
        watcher.run()
        self.assertEqual(self.states(), {("Powers", "new"): 1, ("Powers", "good"): 1, ("Roots", "good"): 2, ("Proof", "good"): 2})
        self.gemini.refuses = {}
        self.watcher(search=["a", "b"]).run()
        self.assertEqual(self.states(), {(goal, "good"): 2 for goal in GOALS})

    def test_no_question_is_asked_again_and_again(self):
        for number in range(6):
            self.add(f"v{number}", *GOALS)
        self.gemini.refuses = {MODELS[1]: gemini_error(429, "quota_exceeded")}  # the big model has few questions a day
        self.gemini.careless = {MODELS[2]}                                       # and the small one overlooks the planted lines
        self.watcher(search=[f"v{number}" for number in range(6)]).run()
        looks = [(one.video, one.start) for one in self.gemini.questions if one.task.startswith("Somebody watched") and one.model == MODELS[2]]
        self.assertEqual(len(looks), len(set(looks)))

    def test_three_in_a_row_stop_everything(self):
        for video in "abcdef":
            self.add(video)
        self.gemini.lessons.clear()
        with self.assertRaisesRegex(EyesStop, "3 times in a row"):
            self.watcher(search=list("abcdef")).run()
        self.assertEqual(set(self.videos()), set("abc"))
        self.gemini.questions.clear()
        with self.assertRaises(EyesStop):
            self.watcher(search=list("abcdef")).run()
        self.assertEqual(set(self.videos()), set("def"))  # so three bad videos can't block it for ever

    def test_the_second_look_is_left_for_tomorrow(self):
        self.add("a", *GOALS)
        full = gemini_error(429, "quota_exceeded")
        self.gemini.refuses = {MODELS[1]: full, MODELS[2]: full}
        with self.assertRaises(EyesStop):
            self.watcher(search=["a"]).run()
        self.assertEqual(self.states(), {(goal, "new"): 1 for goal in GOALS})
        self.gemini.refuses = {}
        self.watcher(search=["a"]).run()
        self.assertEqual(self.states(), {(goal, "good"): 1 for goal in GOALS})
        self.assertEqual(self.videos(), ["a"])  # the video isn't watched again

    def test_a_second_look_with_a_strange_answer(self):
        self.add("a", *GOALS), self.add("b")
        look = self.gemini.second_look
        self.gemini.second_look = lambda *_: (_ for _ in ()).throw(gemini_error(400, "invalid_request"))
        self.watcher(search=["a", "b"]).run()
        self.assertEqual(self.states(), {(goal, "new"): 1 for goal in GOALS})
        self.assertEqual(sum(one.video == "a" for one in self.gemini.questions), 1 + 3 * 2)  # not again after every video
        self.gemini.second_look = look
        self.watcher(search=["a", "b"]).run()
        self.assertEqual(self.states(), {(goal, "good"): 1 for goal in GOALS})


class WholeConcept(Watching):
    """The made-up world of docs/research/how-many-videos.md, with its middle guesses, but with our real code."""

    OFTEN = (60, 30, 20, 30, 80, 45, 35, 30, 55, 35, 35, 30, 10, 6, 8, 12, 6, 6, 5, 10)

    def test_how_many_videos_it_takes(self):
        opened, finished, from_search, new_channels = [], [], [], []
        for world in range(6):
            self.db.execute("delete from watched"), self.db.execute("delete from clips"), self.db.execute("delete from watch_log")
            self.gemini.lessons.clear(), self.gemini.questions.clear(), self.facts.clear()
            chance, goals = random.Random(world), [f"Goal{number:02}" for number in range(20)]
            queues = {"trusted": [], "courses": [], "search": []}
            for number in range(150):  # by 40 teachers. People recommend ten of them
                teaches = [goal for goal, often in zip(goals, self.OFTEN) if chance.random() < often / 100]
                title, promised = "The chain rule", chance.choice(goals)
                if chance.random() < 0.5:
                    title += f": {promised}"
                    teaches = [goal for goal in teaches if goal != promised] + [promised] * (chance.random() < 0.7)
                bad = [goal for goal in teaches if chance.random() > 0.55]
                self.add(f"v{number}", *[goal for goal in teaches if goal not in bad], bad=bad, title=title, channel=f"UC-{(teacher := chance.randrange(40))}", seconds=3000)
                for finder in queues:
                    if chance.random() < 0.5 and (finder != "trusted" or teacher < 10):
                        queues[finder].append(f"v{number}")
            watcher = self.watcher(goals, **queues)
            with mock.patch("quota.WATCHING_A_DAY", float("inf")):
                watcher.run(until=Watcher.can_open)
                opened.append(len(watcher.watched()))
                watcher.run()
            rows = watcher.watched()
            finished.append(len(rows))
            from_search.append(sum(row["finder"] == "search" for row in rows) / len(rows))
            channels = [row["channel"] for row in rows]
            new_channels.append(sum(channel not in channels[:place] for place, channel in enumerate(channels)) / len(rows))
            for goal in goals:
                self.assertTrue(watcher.good()[goal] == 3 or watcher.misses()[goal] >= 4 or watcher.next_turn() is None, goal)
        middle = lambda numbers: sorted(numbers)[len(numbers) // 2]
        self.assertTrue(8 <= middle(opened) <= 30, opened)
        self.assertTrue(25 <= middle(finished) <= 70, finished)
        self.assertTrue(0.3 <= middle(from_search) <= 0.7, from_search)
        self.assertGreaterEqual(min(new_channels), 0.2, new_channels)


class OneWish(Watching):
    """The order of things: cards, videos, and test questions at the end."""

    def setUp(self):
        super().setUp()
        self.did, self.concepts = [], [("Chain", "Calculus"), ("Product", "Calculus")]
        self.trouble = {}  # what we do -> the error it raises
        self.must_wait = set()
        for name, does in {"concepts_in": lambda *_: self.concepts, "study": self.study, "cards_of": self.cards_of, "title_words": lambda *_: {},
                           "line_up": self.line_up, "questions_for": self.questions_for,
                           "Watcher": mock.Mock(side_effect=self.fake_watcher, can_open="until it can open")}.items():
            patch = mock.patch(f"watch.{name}", does)
            patch.start()
            self.addCleanup(patch.stop)

    def do(self, what):
        self.did.append(what)
        if what in self.trouble:
            raise self.trouble[what]

    def study(self, name, subject, language, memory, ai):
        self.do(f"study {name}")
        return Concept(id_of(name, subject), name, subject, language, ["Goal"], [], [], [], [])

    def cards_of(self, one, *_):
        self.do(f"cards {one.name}")
        return {"Goal": {**CARD, "goal": f"Goal of {one.name}"}, "No card": None}

    def line_up(self, one, *_):
        self.do(f"queues {one.name}")
        return {"search": []}

    def questions_for(self, card, *_):
        self.do(f"questions {card['goal']}")

    def fake_watcher(self, db, one, *_):
        test = self

        class Fake:
            for_pupils, must_wait = {"x"}, self.must_wait

            def can_open(self):
                return False

            def run(self, until=None):
                test.do(f"{'open' if until else 'finish'} {one.name}")
        return Fake()

    def go(self, trouble=None):
        self.trouble, self.did = trouble or {}, []
        site = mock.Mock()
        site.details.return_value = {}
        return watch_for("a wish", "en", self.db, None, None, None, site, self.gemini.eyes(self.db), self.notes.append)

    def test_who_goes_first(self):
        def opened():
            return [step.removeprefix("open ") for step in self.did if step.startswith("open")]
        for name, day in (("chain", 2), ("product", 1)):
            store.note_watched(self.db, f"calculus/{name}", "en", lambda: datetime(2026, 1, day, tzinfo=timezone.utc))
        self.concepts.append(("New", "Calculus"))
        self.go({"open New": EyesStop("nothing left")})
        self.assertEqual(opened(), ["New"])  # it never had its turn
        done = self.go()
        self.assertEqual(opened(), ["New", "Product", "Chain"])  # it still needs it, and then those that had it longest ago
        self.assertEqual([one.name for one, _, _ in done], ["Chain", "Product", "New"])  # we show them in the order of the course
        self.assertTrue(store.last_watched(self.db, "calculus/new", "en"))  # and now it had it

    def test_a_concept_with_waiting_clips_keeps_its_place(self):
        self.must_wait = {1}
        self.go()
        self.assertEqual(store.last_watched(self.db, "calculus/chain", "en"), "")

    def test_nobody_is_asked_in_vain_when_the_units_are_used_up(self):
        asked = []
        def get_cards(name, subject, language, memory, ai, note):
            asked.append(type(ai).__name__)
            ai.think("a task", {})
        ai = mock.Mock(think=mock.Mock(side_effect=BrainStops("no units")))
        with mock.patch("watch.get_cards", get_cards):
            self.assertEqual(watch_for("a wish", "en", self.db, None, ai, None, None, None, self.notes.append), [])
        self.assertEqual((asked, ai.think.call_count), (["Mock", "NobodyThinks"], 1))
        self.assertEqual(self.notes, ["NO MORE THINKING FOR NOW. no units"])

    def test_facts_about_every_video_we_know(self):
        with mock.patch("watch.line_up", lambda *_: {"search": ["a", "b"]}):
            store.begin_video(self.db, "calculus/chain", "en", "seen", "UC-1", "search", "")
            store.note_part(self.db, "calculus/chain", "en", "clip", 1, [store.Clip("Goal", "clip", 0, 60, [], MODELS[0])])
            site = mock.Mock()
            watch_for("a wish", "en", self.db, None, None, None, site, self.gemini.eyes(self.db), self.notes.append)
        self.assertEqual(site.details.call_args_list[0], mock.call(["a", "b", "seen", "clip"]))

    def test_without_title_words(self):
        with mock.patch("watch.title_words", side_effect=BrainError("strange")):
            self.go()
        self.assertEqual(self.did, self.ALL)

    ALL = ["study Chain", "cards Chain", "queues Chain", "open Chain", "study Product", "cards Product", "queues Product", "open Product",
           "finish Chain", "finish Product", "questions Goal of Chain", "questions Goal of Product"]

    def test_every_concept_opens_before_the_first_one_is_finished(self):
        self.assertEqual(len(self.go()), 2)
        self.assertEqual(self.did, self.ALL)

    def test_when_watching_is_switched_off_the_cards_are_still_made(self):
        with mock.patch("eyes.MAY_WATCH", False):
            self.go()
        self.assertEqual(self.did, ["study Chain", "cards Chain", "study Product", "cards Product", "questions Goal of Chain", "questions Goal of Product"])
        self.assertEqual(sum("Watching is switched off" in note for note in self.notes), 1)

    def test_what_stops_what(self):
        def without(*left_out):
            return [step for step in self.ALL if step not in left_out]
        for step, problem, happens in (
                ("open Chain", EyesStop("nothing left"), without("queues Product", "open Product", "finish Chain", "finish Product")),
                ("open Chain", QuotaError("no hours left"), without("queues Product", "open Product", "finish Chain", "finish Product")),
                ("queues Chain", YouTubeKeyError("wrong key"), without("open Chain", "queues Product", "open Product", "finish Chain", "finish Product")),
                ("queues Chain", YouTubeError("hiccup"), without("open Chain", "finish Chain")),
                ("finish Chain", EyesStop("nothing left"), without("finish Product")),
                ("study Chain", BrainError("strange"), without("cards Chain", "queues Chain", "open Chain", "finish Chain", "questions Goal of Chain")),
                ("cards Chain", BrainStops("no units"), without("queues Chain", "open Chain", "finish Chain", "questions Goal of Chain")),
                ("cards Product", BrainStops("no units"), without("queues Product", "open Product", "finish Product", "questions Goal of Product")),
                ("questions Goal of Chain", BrainError("strange"), self.ALL),
                ("questions Goal of Chain", BrainStops("no units"), without("questions Goal of Product"))):
            with self.subTest(step=step, problem=repr(problem)):
                self.db.execute("delete from watch_turns")  # nobody has had a turn yet
                self.go({step: problem})
                self.assertEqual(self.did, happens)


class LiningUp(Watching):
    """Step 1 inside of step 2."""

    def setUp(self):
        super().setUp()
        self.memory_db = memory.open_memory(":memory:")
        self.addCleanup(self.memory_db.close)
        self.found, self.looked_up, self.site = [], set(), mock.Mock(key="key")
        for name, does in {"find_teachers": mock.Mock(), "look_for_opinions": mock.Mock(), "has_to_look": mock.Mock(return_value=False),
                           "build_queues": lambda *_: self.found.pop(0)}.items():
            patch = mock.patch(f"watch.{name}", does)
            setattr(self, name, patch.start())
            self.addCleanup(patch.stop)

    def result(self, complete, *videos):
        for one in videos:
            self.add(one)
        return SimpleNamespace(complete=complete, no_searches=not complete, queues={"trusted": [], "courses": [], "search": list(videos)},
                               facts={one: self.facts[one] for one in videos})

    def line_up(self, one=None):
        return watch.line_up(one or concept(), self.db, memory.Memory(self.memory_db), None, None, self.site, self.notes.append, self.looked_up)["search"]

    def test_a_half_built_queue_is_finished_on_the_next_day(self):
        self.found = [self.result(False, "a"), self.result(True, "a", "b")]
        self.assertEqual([self.line_up(), self.line_up(), self.line_up()], [["a"], ["a", "b"], ["a", "b"]])
        self.assertEqual(self.found, [])

    def test_youtube_gives_us_nothing(self):
        self.found = [self.result(False), self.result(True)]
        with self.assertRaisesRegex(YouTubeError, "no videos this time"):  # so the concept keeps its place in the line
            self.line_up()
        self.assertEqual(self.line_up(), [])  # it isn't a hiccup, there are none

    def test_teachers_are_looked_for_once_in_a_run(self):
        self.has_to_look.return_value = True  # the web says nothing about them, or the AI had to stop
        self.found = [self.result(True, "a") for _ in range(3)]
        self.line_up(), self.line_up()
        self.assertEqual(self.find_teachers.call_count, 1)
        self.looked_up = set()  # the next run
        self.line_up()
        self.assertEqual((self.find_teachers.call_count, self.look_for_opinions.call_count), (2, 2))

    def test_without_a_youtube_key(self):
        self.site.key = None
        with self.assertRaisesRegex(YouTubeKeyError, "We need a YouTube key first"):
            self.line_up()


class Showing(Watching):
    def test_what_the_program_prints(self):
        self.add("a", "Powers", "Roots", title="Chain rule\nin 5 minutes")
        watcher = self.watcher([*GOALS, "Nothing"], no_card=["Nothing"], search=["a"])
        watcher.run()
        with redirect_stdout(StringIO()) as out:
            show(watcher.concept, watcher.cards, watcher)
            show(watcher.concept, watcher.cards, None)
            show(watcher.concept, {"Powers": {**CARD, "level": ""}}, None)
        for part in ("0:00:00 to 0:02:00, https://youtu.be/a?t=0", "Chain rule in 5 minutes (UC-a channel)", "Level: school. 3 steps. No clip yet", "Level: not known yet. 3 steps.",
                     "No card, because", "3 of 4 goals have a card", "2 of them have a clip. Learners have to wait.", "Videos watched: 1."):
            self.assertIn(part, out.getvalue())


class RealCommand(unittest.TestCase):
    """The command itself, from the wish to the clips, with a copy of our real memory. Only the companies are make-believe."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        shutil.copy(memory.MEMORY, self.folder / "memory.db")
        with contextlib.closing(memory.open_memory(self.folder / "memory.db")) as db:
            self.goals = json.loads(db.execute("select answer from thoughts where about = 'goals of calculus/chain_rule'").fetchone()[0])["goals"]
        self.site, self.gemini, self.ai, self.teachers = FakeYouTube(), FakeGemini(), FakeAI(self.answer), []
        for number in range(6):
            name = f"video-{number}"
            self.site.videos[name] = video("The chain rule", f"UC-{number}", "PT25M")
            self.gemini.lessons[name] = [
                Scene(60 * place, 60 * place + 50, goal, [f"word{step} " + " ".join(f"{sound}{number}{place}{step}" for sound in "abcdef") for step in range(1, 7)])
                for place, goal in enumerate(self.goals)]
        for words in self.searches():
            self.site.searches[words] = list(self.site.videos)

    def searches(self):
        with contextlib.closing(memory.open_memory(self.folder / "memory.db")) as db:
            answer, = db.execute("select answer from thoughts where about = 'words for calculus/chain_rule in en'").fetchone()
        return [one["words"] for one in json.loads(answer)["searches"]]

    def answer(self, task):
        steps = re.findall(r"^(\d+)\. ", task.split("steps of a good explanation:\n")[-1].split("\n\n")[0], re.MULTILINE)
        if task.startswith("Somebody wrote to a learning app"):
            return {"concepts": [{"name": "The chain rule", "subject": "Calculus"}], "sorry": ""}
        if task.startswith("These are the small goals"):
            return {str(number): "college" for number in range(1, len(self.goals) + 1)}
        if task.startswith("Three teachers"):
            return {step: [f"word{step} and {who}" for who in ("one", "two", "three")] for step in steps}
        if task.startswith("A program has to find out"):
            return {step: [f"word{step}"] for step in steps}
        if task.startswith("We have many YouTube lessons"):
            return {str(number): [f"goal{number}"] for number in range(1, len(self.goals) + 1)}
        if task.startswith("After a clip from a lesson"):
            return {"questions": [{"question": f"{which}: {task[-300:]}", "solution": "So.", "answer": "1"} for which in ("One", "Two")]}
        if task.startswith("Solve this task"):
            return {"answer": "1"}
        if task.startswith("Three people solved"):
            return {"same": "yes"}
        if task.startswith("A learner watches one short clip"):
            return {part: CARD[part] for part in ("knows", "steps", "task", "solution", "answer", "mistake")}
        raise AssertionError(task[:80])

    def command(self, *words, allowed=True):
        """Run it like in a terminal. Returns what it prints."""
        no_wait = {"wait": lambda seconds: None}
        keys = {name: name for name in ("YOUTUBE_API_KEY", "GEMINI_API_KEY")} | {"CLOUDFLARE_ACCOUNT_ID": FakeAI.ACCOUNT, "CLOUDFLARE_API_TOKEN": FakeAI.TOKEN}
        keys["GEMINI_API_KEY"] = FakeGemini.KEY
        with (mock.patch.object(sys, "argv", ["watch.py", *words]), mock.patch("eyes.MAY_WATCH", allowed),
              mock.patch.object(watch, "secret", keys.get),
              mock.patch.object(watch.brain, "Brain", lambda *parts, real=watch.brain.Brain: real(*parts, self.ai.post_json, **no_wait)),
              mock.patch.object(watch.eyes, "Eyes", lambda *parts, real=watch.eyes.Eyes: real(*parts, self.gemini.post_json, **no_wait)),
              mock.patch.object(watch.youtube, "YouTube", lambda *parts, real=watch.youtube.YouTube: real(*parts, self.site.get_json, **no_wait)),
              mock.patch.object(watch, "find_teachers"), mock.patch.object(watch, "look_for_opinions"),
              mock.patch.object(watch, "build_queues", lambda site, concept, *more, real=watch.build_queues:
                                self.teachers.append(concept.teachers) or real(site, concept, *more)),
              mock.patch.object(store, "only_one_run", lambda real=store.only_one_run: real(self.folder)),
              mock.patch.object(watch, "open_memory", lambda: memory.open_memory(self.folder / "memory.db")),
              mock.patch.object(store, "open_database", lambda open_it=store.open_database: open_it(self.folder / "library.db"))):
            screen = TextIOWrapper(BytesIO(), encoding="utf-8")
            with redirect_stdout(screen):
                try:
                    watch.main()
                except SystemExit as end:
                    print(end.code)
                screen.flush()
                return screen.buffer.getvalue().decode()

    def test_from_the_wish_to_the_clips(self):
        first = self.command("chain rule", allowed=False)
        self.assertIn("Watching is switched off", first)
        self.assertIn(f"{len(self.goals)} of {len(self.goals)} goals have a card.", first)
        self.assertEqual((self.gemini.questions, self.site.calls), ([], []))
        thoughts = len(self.ai.questions)

        second = self.command("chain rule")
        self.assertEqual(len(self.ai.questions), thoughts)  # it remembers the cards and the test questions
        self.assertIn(f"{len(self.goals)} of them have a clip. Learners can start.", second)
        self.assertIn("https://youtu.be/video-0?t=0", second)
        self.assertIn("Videos watched: 3.", second)
        self.assertIn("An AI chose the clips, not YouTube.", second)
        self.assertRegex(second, r"Used today from this computer: \d\.\d of 8 hours")

        self.assertTrue(self.teachers[0])  # the ones that we remember

        watched = len(self.gemini.questions)
        with store.only_one_run(self.folder):
            self.assertIn("in another window", self.command("chain rule"))
        self.command("chain rule")
        self.assertEqual(len(self.gemini.questions), watched)  # every goal is done, so there is nothing left to do

    def test_the_hours_of_a_day_are_used_up(self):
        with mock.patch("quota.WATCHING_A_DAY", 2000):
            self.assertIn("NO MORE WATCHING FOR NOW. Gemini may watch", self.command("chain rule"))
        self.assertIn("Learners can start.", self.command("chain rule"))


if __name__ == "__main__":
    unittest.main()
