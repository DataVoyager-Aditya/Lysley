"""The whole way from a wish to a course, with stand-ins for Sarvam and YouTube."""

import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

import clips
import course
from course import Maker
from learner import Profile, study_schedule
from memory import Memory, open_memory
from purse import Purse
from quota import Quota, QuotaError
from roadmap import outline_problem, plan
from sarvam import Sarvam, SarvamStops
from store import Clip, Library, SavedAnswers, open_library
from understand import Concept
from tests.fakes import FakeSarvam, FakeYouTube, nothing_wrong, sarvam_error, translated, video, youtube_error
from youtube import YouTube, YouTubeError

GOALS = ["Thread the needle", "Fill the bobbin", "Sew a zip"]
CARD = {"knows": "Nothing.", "steps": ["Take it", "Turn it", "Check it"], "task": "What comes first?", "solution": "Take it.", "answer": "Taking",
        "mistake": "Hurrying."}
ONE = "sewing/threading"


class World:
    """Some videos, and an AI that can tell what they teach by the words in them."""

    def __init__(self):
        self.youtube = FakeYouTube()
        self.youtube.videos = {
            "machine": video("Sewing machine for beginners", length="PT30M", language="hi", description="0:00 Hello\n2:00 needle\n9:00 bobbin"),
            "needle": video("The needle", length="PT5M"), "poem": video("A poem", length="PT5M"), "zip": video("How to sew a zip", length="PT8M")}
        self.youtube.searches = {"sewing in hindi": ["needle", "poem", "machine"], "sewing": ["poem", "needle"], "zip": ["zip"]}
        self.sarvam = FakeSarvam(self.answer, self.decide)
        self.concepts = [{"name": "Threading", "subject": "Sewing"}]
        self.troubles = {}  # how a task begins -> the error that comes back

    def answer(self, task):
        for beginning, trouble in self.troubles.items():
            if task.startswith(beginning):
                return trouble
        if task.startswith("Somebody wrote"):
            return {"concepts": self.concepts, "sorry": "" if self.concepts else "Sorry, not that."}
        if task.startswith(("Define the minimum viable curriculum", "Build a compact course")):
            modules, skills = self.outline(task)
            if task.startswith("Define"):
                return {"title": "Sewing essentials", "outcome": "Learn sewing", "skills": skills, "sorry": "" if skills else "Sorry, not that."}
            return {"modules": modules}
        if task.startswith("Audit and return the complete roadmap"):
            return json.loads(task.split("\nDraft:\n", 1)[1])
        if "We found nothing yet" in task:
            return {"searches": ["zip"]}
        if task.startswith("We look for lessons"):
            return {"searches": ["sewing in hindi", "sewing"]}
        if "Which things" in task:
            return {"goals": GOALS}
        if task.startswith("These are the small goals of a course"):
            return {number: goal.split()[-1] for number, goal in re.findall(r"^(\d+)\. (.*)$", task, re.MULTILINE)}
        if task.startswith("These are the small goals"):
            return {number: "college" if number == "3" else "school" for number in re.findall(r"^(\d+)\. ", task, re.MULTILINE)}
        if task.startswith("A learner watches one short clip"):
            return CARD
        if task.startswith("Is there a mistake"):
            return nothing_wrong(task)
        if task.startswith("After a clip"):
            return {"questions": [{"question": f"Question {number}?", "solution": "So.", "answer": "Yes", "wrong": ["No", "Never", "Maybe"]} for number in range(4)]}
        if task.startswith("A learner of Sewing has to answer"):
            return {str(number): {"right": letter, "given_away": "no"} for number, letter in enumerate(re.findall(r"^  (\w)\. Yes$", task, re.MULTILINE), 1)}
        if task.startswith("Put these lines"):
            return translated(task)
        if task.startswith("Prepare short bridge lessons"):
            pairs = json.loads(task.split("\n", 1)[1])
            return {number: {"need": "teach", "title": "Prepare the thread",
                             "explanation": f'Start with the result of {pair["previous_goal"]}.',
                             "steps": ["Guide the thread to the spool."], "check": "Where should the thread be?",
                             "answer": "At the spool, ready to be wound."} for number, pair in pairs.items()}
        if task.startswith("Review the proposed bridges"):
            return json.loads(task.split("\nProposed bridges:\n", 1)[1])
        assert task.startswith("A learner wants to learn"), task[:60]
        goals = re.findall(r"^(\d+)\. (.*)", task.split("THE VIDEOS")[0], re.MULTILINE)
        picks = []
        for number, text in re.findall(r"^Video (\d+): (.*(?:\n  .*)*)", task, re.MULTILINE):
            for goal, words in goals:
                chapter = re.search(rf"(\d+)\. {words.split()[-1]}, ", text, re.MULTILINE)
                if chapter or words.split()[-1] in text.split("\n")[0]:
                    chapter = chapter[1] if chapter else "all"
                    picks.append({"goal": goal, "video": number, "first_chapter": chapter, "last_chapter": chapter})
        return {"picks": picks}

    def outline(self, task):
        module_limit, lesson_limit = map(int, re.search(r"at most (\d+) modules and (\d+) lessons", task).groups())
        modules = [item | {"requires": item.get("requires", [])} for item in self.concepts[:module_limit]]
        skills = []
        for module in sorted(modules, key=lambda item: bool(item["requires"])):
            goals = GOALS[:min(4, lesson_limit // len(modules))]
            module["lessons"] = []
            for goal in goals:
                if len(modules) > 1:
                    goal = f"{goal} for {module['name']}"
                skills.append(goal)
                module["lessons"].append({"goal": goal, "covers": [str(len(skills))]})
        return modules, skills

    @staticmethod
    def decide(text, question):
        return 0.1 if "poem" in question else 0.9


class CourseTest(unittest.TestCase):
    def setUp(self):
        self.world, self.said = World(), []
        thoughts, library = open_memory(":memory:"), open_library(":memory:")
        self.addCleanup(thoughts.close)
        self.addCleanup(library.close)
        self.memory, self.library, self.purse, self.quota = Memory(thoughts), Library(library), Purse(library, 99_999), Quota(library)

    def make(self, language="hi"):
        self.said.clear()
        youtube = YouTube(self.world.youtube.KEY, self.quota, SavedAnswers(self.library.db), self.world.youtube, lambda seconds: None)
        self.maker = Maker(self.world.sarvam.door(self.purse), youtube, self.memory, self.library, self.said.append)
        return self.maker.course("I want to sew", language)


class MakingACourse(CourseTest):
    def test_video_gaps_get_separate_queries(self):
        self.make("en")
        concept = Concept(ONE, "Threading", "Sewing", GOALS[:2], ["sewing"], Profile(), ONE)
        needle, bobbin = Clip(GOALS[0], "needle", 0, 240), Clip(GOALS[1], "bobbin", 0, 240)
        with mock.patch.object(course, "searches_for", side_effect=[["needle"], ["bobbin"]]), \
                mock.patch.object(self.maker, "look", side_effect=[[], [needle], [bobbin]]) as look:
            self.maker.look_for(concept, "en", [])
        self.assertEqual(look.call_args_list[-1].args[2], GOALS[1:2])
        self.assertCountEqual(self.library.clips(course._clip_key(concept), "en"), [needle, bobbin])

    def test_reading_wins_only_when_clearly_better_and_video_stays_available(self):
        self.make("en")
        clip = {"title": "Setting up the machine"}
        item = {"clips": [clip], "reading": {"section": "Needle setup"}}
        jobs = [(item, "Thread the needle", "", [], False)]
        with mock.patch.object(self.maker.prism, "chances", side_effect=[{"0": .5}, {"0": .94}]):
            self.maker.choose_primary(jobs, "en")
            self.assertNotIn("primary_source", item)
            self.maker.choose_primary(jobs, "en")
        self.assertEqual(item["primary_source"], "reading")
        self.assertEqual(item["clips"], [clip])

    def test_retries_when_a_long_preference_has_only_short_matches(self):
        self.make("en")
        concept = Concept(ONE, "Threading", "Sewing", GOALS[:2], ["sewing"], Profile(pace="long", minutes=30), ONE)
        short = Clip(GOALS[0], "short", 0, 180)
        other = Clip(GOALS[1], "complete", 60, 1140)
        longer = Clip(GOALS[0], "long", 0, 1200)
        with mock.patch.object(self.maker, "look", side_effect=[[short, other], [longer]]) as look:
            self.maker.look_for(concept, "en", [])
        self.assertEqual(look.call_args_list[0].args[0], [("sewing", "long"), ("sewing", "any")])
        self.assertEqual(look.call_args_list[1].args[2], [GOALS[0]])
        self.assertCountEqual(self.library.clips(course._clip_key(concept), "en"), [short, other, longer])

    def test_cohesion_search_uses_a_better_clip_and_writes_a_fallback_when_needed(self):
        self.make("en")
        self.world.youtube.videos["bridge"] = video("Thread the needle after setup", length="PT5M", language="en")
        self.world.sarvam.decide = lambda text, question: 0.95 if "Thread the needle after setup" in question else 0.1
        concept = Concept(ONE, "Threading", "Sewing", [GOALS[0], GOALS[1]], [])
        previous = {"goal": "Set up the machine", "clips": [{"video": "setup", "starts": 0, "ends": 60, "title": "Setup", "chapters": []}]}
        goals = [{"goal": target, "steps": ["Take it"], "clips": [
            {"video": str(i), "starts": 0, "ends": 60, "title": "Advanced tricks", "chapters": []}
        ]} for i, target in enumerate(concept.goals)]
        with mock.patch.object(self.maker, "look", return_value=[Clip(GOALS[0], "bridge", 0, 300)]) as look:
            self.maker.connect(concept, previous, goals, "en")
        look.assert_called_once()
        self.assertEqual((goals[0]["connection"], goals[0]["clips"][0]["video"]), ("video", "bridge"))
        self.assertEqual(goals[1]["connection"], "written")
        self.assertIn(GOALS[0], goals[1]["bridge"]["explanation"])
        self.assertTrue(goals[1]["bridge"]["check"])

    def test_roadmap_audit_restores_a_missing_prerequisite(self):
        skills = {"1": "Identify the thread path", "2": "Lift the presser foot", "3": "Guide the upper thread"}
        draft = {"modules": [{"name": "Threading", "subject": "Sewing", "requires": [],
                              "lessons": [{"goal": "Guide the upper thread", "covers": ["1", "3"]}]}]}
        revised = {"modules": [draft["modules"][0] | {"lessons": [
            {"goal": "Prepare the path with the presser foot lifted", "covers": ["1", "2"]},
            {"goal": "Guide the upper thread", "covers": ["3"]}]}]}
        self.assertIn("exactly once", outline_problem(draft, skills, (3, 9)))
        brain = mock.Mock()
        brain.think.side_effect = [
            ({"title": "Sewing essentials", "outcome": "Thread the sewing machine", "skills": list(skills.values()), "sorry": ""}, "check"),
            (draft, "plan"), (revised, "check"),
        ]
        roadmap = plan("Thread a sewing machine", Profile(), self.memory, brain)
        self.assertEqual(roadmap["modules"][0]["lessons"][0]["skills"], [skills["1"], skills["2"]])
        self.assertEqual(brain.think.call_count, 3)

    def test_missing_video_does_not_require_a_bridge(self):
        self.make("en")
        concept = Concept(ONE, "Threading", "Sewing", [GOALS[0]], [])
        previous = {"goal": "Set up the machine", "steps": ["Lift the presser foot."], "clips": []}
        current = {"goal": GOALS[0], "steps": ["Guide the thread through the needle."], "clips": []}
        no_bridge = {"1": {"need": "none", "title": "", "explanation": "", "steps": [], "check": "", "answer": ""}}
        with mock.patch.object(self.maker.brain, "think", return_value=(no_bridge, "check")):
            self.maker.connect(concept, previous, [current], "en")
        self.assertEqual(current["connection"], "written")
        self.assertNotIn("bridge", current)

    def test_readings_are_prepared_with_videos_and_bridges_before_saving(self):
        self.make("en")
        concept = Concept(ONE, "Threading", "Sewing", GOALS, [])
        citation = {"title": "Threading instructions", "section": "Presser foot position"}
        bridge = {"title": "Prepare the thread", "check": "What comes first?", "explanation": "Raise the presser foot."}
        fake = self.maker.readings = mock.Mock()
        fake.prepare.return_value = {}
        fake.find.side_effect = lambda prism, subject, target, *args, **kwargs: citation if target != GOALS[2] else None
        self.world.sarvam.decide = lambda text, question: .1
        goals = [{"goal": goal, "clips": []} for goal in GOALS]
        goals[0]["clips"] = [{"title": "Threading a needle"}]
        goals[1]["bridge"] = dict(bridge)
        goals[2]["bridge"] = bridge | {"title": GOALS[2]}

        def supply_video(concept, goals, bridges, language):
            bridges[0]["clip"] = {"video": "bridge"}

        with mock.patch.object(self.maker, "add_bridge_videos", side_effect=supply_video) as videos:
            self.maker.fill_resources(concept, goals, "en")
        videos.assert_called_once()
        self.assertEqual(goals[0]["reading"], citation)
        self.assertIn("clip", goals[1]["bridge"])
        self.assertEqual(goals[1]["bridge"]["reading"], citation)
        self.assertNotIn("primary_source", goals[0])
        self.assertEqual(goals[2]["reading_status"], "unmatched")
        self.assertEqual(goals[2]["bridge"]["explanation"], bridge["explanation"])
        self.assertNotIn("reading", goals[2]["bridge"])

    def test_paper_exercise_gets_a_real_source_even_when_it_has_video(self):
        self.make("en")
        target = "Read the abstract of a real semiconductor paper and identify the study question."
        concept = Concept("semiconductors", "Semiconductor Research", "Physics", [target], [])
        goal = {"goal": target, "clips": [{"video": "example"}]}
        self.maker.readings = mock.Mock()
        self.maker.readings.prepare.return_value = {}
        self.maker.fill_resources(concept, [goal], "en")
        self.assertTrue(goal["reading_required"])
        self.assertEqual(goal["reading"]["section"], "Abstract")
        self.assertTrue(goal["reading"]["url"].endswith("#page=1"))
        self.maker.readings.find.assert_not_called()

    def test_duplicate_clip_removed_at_save_gets_a_reading(self):
        self.make("en")
        clip = {"video": "same", "starts": 0, "ends": 60, "spoken": "en"}
        parts = [{"subject": "Sewing", "goals": [{"goal": "First goal", "clips": [clip]}, {"goal": "Second goal", "clips": [clip]}]}]
        self.maker.readings = mock.Mock()
        self.maker.readings.find.return_value = {"title": "Reader"}
        saved = self.maker.snapshot(parts, "en", {})["parts"][0]["goals"]
        self.assertEqual(saved[0]["clips"], [clip])
        self.assertEqual(saved[1]["clips"], [])
        self.assertEqual(saved[1]["reading"], {"title": "Reader"})
        self.maker.snapshot(parts, "en", {})
        self.maker.readings.find.assert_called_once()

    def test_from_a_wish_to_a_course(self):
        made = self.make()
        part, = made["parts"]
        self.assertEqual((made["language"], part["id"], part["name"], part["subject"]), ("hi", ONE, "hi: Threading", "hi: Sewing"))
        self.assertEqual(date.fromisoformat(made["good_until"]) - date.today() >= timedelta(days=13), True)
        needle, bobbin, zip_ = part["goals"]
        self.assertEqual((needle["title"], needle["goal"], needle["level"], needle["steps"][0], len(needle["questions"])),
                         ("hi: needle", "hi: Thread the needle", "school", "hi: Take it", 2))
        self.assertEqual(needle["clips"], [
            {"video": "machine", "starts": 120, "ends": 540, "chapters": ["needle"], "title": "Sewing machine for beginners", "channel": "A Teacher", "spoken": "hi",
             "page": "https://www.youtube.com/watch?v=machine&t=120s"},
            {"video": "needle", "starts": 0, "ends": 300, "chapters": [], "title": "The needle", "channel": "A Teacher", "spoken": "",
             "page": "https://www.youtube.com/watch?v=needle&t=0s"}])
        self.assertEqual([(clip["video"], clip["starts"], clip["ends"]) for clip in bobbin["clips"]], [("machine", 540, 1800)])
        self.assertEqual([clip["video"] for clip in zip_["clips"]], ["zip"])  # only the second look found it
        self.assertIn("  A second look, for 1 goals without a clip.", self.said)
        self.assertEqual(self.quota.used_today("search"), 4)
        for one in needle["questions"]:
            self.assertEqual((sorted(one["choices"]), one["choices"][one["right"]]), (["hi: Maybe", "hi: Never", "hi: No", "hi: Yes"], "hi: Yes"))
        self.assertEqual((needle["questions"][0]["question"], needle["questions"][0]["solution"]), ("hi: Question 0?", "hi: So."))
        json.dumps(made)

    def test_the_second_time_costs_nothing(self):
        made, spent, calls = self.make(), self.purse.spent(), len(self.world.youtube.calls)
        self.assertEqual({product for product, _ in self.purse.by_product()}, {"sarvam-105b", "glm5.3-flash", "Sarvam Prism"})
        self.assertEqual((self.make(), self.purse.spent(), len(self.world.youtube.calls)), (made, spent, calls))

    def test_what_we_write_never_comes_from_youtube(self):
        """YouTube forbids making new data out of its own. So the goals, steps and questions must not know anything about its videos."""
        self.make()
        for question in self.world.sarvam.questions:
            if not question.task.startswith("A learner wants to learn"):
                for words in ("A Teacher", "Sewing machine for beginners", "A poem"):
                    self.assertNotIn(words, question.task)
        self.assertNotIn("Sewing machine for beginners", "\n".join(self.memory.db.iterdump()))  # the memory stays for good

    def test_a_run_that_was_cut_short_goes_on(self):
        self.world.troubles["A learner wants to learn"] = sarvam_error(402)
        with self.assertRaises(SarvamStops):
            self.make()
        self.assertFalse(self.library.searched(ONE, "hi"))
        self.world.troubles.clear()
        self.assertTrue(all(goal["clips"] for goal in self.make()["parts"][0]["goals"]))
        self.assertEqual(self.quota.used_today("search"), 4)  # the first three were saved

    def test_a_goal_without_a_clip_stays_empty(self):
        self.world.youtube.searches["zip"] = []
        self.assertEqual([len(goal["clips"]) for goal in self.make()["parts"][0]["goals"]], [2, 1, 0])
        self.assertIn("  Of 3 goals, 3 have a card, 3 have questions, and 2 have a clip.", self.said)
        self.assertEqual(len(self.make()["parts"][0]["goals"][2]["steps"]), 3)

    def test_prism_can_say_no(self):
        self.world.sarvam.decide = lambda text, question: 0.1 if "The goal: Thread the needle" in question or "poem" in question else 0.9
        self.world.youtube.searches["zip"] = ["zip", "needle"]  # the second look also finds nothing better for the needle
        self.assertEqual([len(goal["clips"]) for goal in self.make()["parts"][0]["goals"]], [0, 1, 1])
        self.assertTrue(any("picked 3 parts, and Prism agrees with 1" in line for line in self.said), self.said)

    def test_two_concepts_with_the_same_goal(self):
        """Each one gets a search of its own."""
        self.world.youtube.searches["zip"] = []
        self.world.concepts = [{"name": "Threading", "subject": "Sewing"}, {"name": "Tents", "subject": "Camping"}]
        self.make()
        self.assertEqual(sum("We found nothing yet" in question.task for question in self.world.sarvam.questions), 2)

    def test_a_new_memory_with_other_goals(self):
        self.make()
        self.memory.forget(f"goals of {ONE}")
        with mock.patch.object(sys.modules[__name__], "GOALS", ["Thread a needle", "Fill a bobbin", "Fill a bobbin"]):
            goals = self.make()["parts"][0]["goals"]
        self.assertEqual([(goal["goal"], len(goal["clips"])) for goal in goals], [("hi: Thread a needle", 2), ("hi: Fill a bobbin", 1)])

    def test_a_teacher_changes_the_chapters(self):
        self.make()
        self.world.youtube.videos["machine"]["snippet"]["description"] = "0:00 Hello\n2:00 advert\n12:00 needle\n20:00 bobbin"
        self.library.db.execute("delete from saved_answers")
        self.assertEqual([[clip["video"] for clip in goal["clips"]] for goal in self.make()["parts"][0]["goals"]], [["needle"], [], ["zip"]])

    def test_a_video_that_disappears(self):
        self.make()
        del self.world.youtube.videos["machine"]
        self.library.db.execute("delete from saved_answers")  # as after a week
        self.assertEqual([[clip["video"] for clip in goal["clips"]] for goal in self.make()["parts"][0]["goals"]], [["needle"], [], ["zip"]])

    def test_small_problems_do_not_stop_a_course(self):
        broken = sarvam_error(400, "invalid_request_error", "No.")
        for beginning, words, clips, noted in (("After a clip", "no questions yet", [2, 1, 1], True), ("A learner wants to learn", "couldn't choose clips", [0, 0, 0], False),
                                               ("A learner watches", "has no card yet", [2, 1, 1], True),
                                               ("Is there a mistake in this card", "0 have a card", [2, 1, 1], True)):
            with self.subTest(words):
                self.setUp()
                self.world.troubles[beginning] = broken
                self.assertEqual([len(goal["clips"]) for goal in self.make()["parts"][0]["goals"]], clips)
                self.assertTrue(any(words in line for line in self.said), self.said)
                self.assertEqual(self.library.searched(ONE, "hi"), noted)  # if not, the next run tries again
        self.setUp()
        self.world.troubles["Put these lines"] = broken
        part, = self.make()["parts"]
        self.assertEqual((part["name"], part["goals"][0]["goal"], part["goals"][0]["steps"][0]), ("Threading", GOALS[0], "Take it"))

    def test_the_second_look_fails(self):
        answer = self.world.answer
        self.world.sarvam.answer = lambda task: sarvam_error(400, "", "No.") if "We found nothing yet" in task else answer(task)
        self.assertEqual([len(goal["clips"]) for goal in self.make()["parts"][0]["goals"]], [2, 1, 0])
        self.assertTrue(any("second look didn't work" in line for line in self.said))
        self.assertFalse(self.maker.complete)
        self.world.sarvam.answer, before = answer, self.picks()
        self.assertEqual([len(goal["clips"]) for goal in self.make()["parts"][0]["goals"]], [2, 1, 1])  # the next run tries again
        self.assertEqual((self.picks() - before, self.maker.complete), (1, True))  # and only the second look

    def picks(self):
        return sum(question.task.startswith("A learner wants to learn") for question in self.world.sarvam.questions)

    def test_the_day_is_used_up_before_the_second_look(self):
        ask = self.world.youtube._search
        self.world.youtube._search = lambda asked: self.fail("too late") if asked["q"] == "zip" else ask(asked)
        for _ in range(97):
            self.quota.spend("search", "search")
        made = self.make()
        self.assertFalse(self.maker.complete)
        self.assertTrue(all(goal["steps"] for goal in made["parts"][0]["goals"]))
        self.assertEqual((len(self.library.clips(ONE, "hi")), self.library.searched(ONE, "hi")), (3, False))  # the first look isn't lost

    def test_youtube_stops(self):
        for problem, kind in ((youtube_error(403, "quotaExceeded"), QuotaError), (youtube_error(400, "API_KEY_INVALID"), YouTubeError)):
            with self.subTest(kind):
                self.setUp()
                self.world.youtube.problems = [problem]
                if kind is QuotaError:
                    self.assertTrue(all(goal["steps"] for goal in self.make()["parts"][0]["goals"]))
                else:
                    with self.assertRaises(kind):
                        self.make()
                self.assertEqual(len(self.make()["parts"][0]["goals"][0]["clips"]), 2)


class OldCourses(unittest.TestCase):
    def test_they_are_deleted_when_youtubes_data_gets_too_old(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for name, text in (("old", '{"good_until": "2026-12-25"}'), ("new", '{"good_until": "2026-12-26"}'), ("half", '{"good_un'), ("empty", ""), ("list", "[]")):
                (folder / f"{name}.json").write_text(text, encoding="utf-8")
            (folder / "draft").write_text("half of a course", encoding="utf-8")
            self.assertEqual(sorted(course.forget_old_courses(folder, date(2026, 12, 26))), ["empty.json", "half.json", "list.json", "old.json"])
            self.assertEqual([file.name for file in folder.glob("*.json")], ["new.json"])
            self.assertFalse((folder / "draft").exists())
            self.assertEqual(course.forget_old_courses(folder / "not there"), [])


class ClipOrder(unittest.TestCase):
    def test_a_shared_clip_can_be_reallocated_to_avoid_an_empty_lesson(self):
        a, b, c = ({"video": name, "starts": 0, "ends": 90} for name in "abc")
        goals = [{"clips": [a, b]}, {"clips": [c, a]}, {"clips": [a, c]}]
        clips.arrange([{"goals": goals}], "en")
        self.assertEqual({goal["clips"][0]["video"] for goal in goals}, set("abc"))

    def test_longer_matching_clip_is_primary_and_study_days_use_watching_time(self):
        short = {"video": "short", "starts": 0, "ends": 180, "spoken": "en"}
        long = short | {"video": "long", "starts": 60, "ends": 1140}
        extra = short | {"video": "extra", "ends": 240}
        bridge = short | {"video": "bridge", "ends": 120}
        parts = [{"goals": [{"clips": [short, long], "bridge": {"clip": bridge}}, {"clips": [extra]}, {"clips": []}]}]
        clips.arrange(parts, "en", Profile(pace="long", minutes=29))
        self.assertEqual(parts[0]["goals"][0]["clips"], [long, short])
        self.assertEqual(study_schedule(parts, 30), [1, 1, 2])
        self.assertEqual(study_schedule(parts, 29), [1, 2, 2])

    def test_primary_coverage_takes_priority_over_alternatives(self):
        one = {"video": "a", "starts": 0, "ends": 300, "spoken": "en"}
        two = one | {"video": "b"}
        goals = [{"clips": [one, two]}, {"clips": [one, two]}]
        clips.arrange([{"goals": goals}], "en")
        self.assertEqual([goal["clips"] for goal in goals], [[one], [two]])

    def test_prefers_course_language_and_keeps_distinct_ranges_of_one_video(self):
        english = {"video": "machine", "starts": 15, "ends": 45, "spoken": "en"}
        whole = {"video": "teacher", "starts": 0, "ends": 300, "spoken": "hi"}
        chapter = whole | {"starts": 60, "ends": 90}
        goals = [{"clips": [english, whole]}, {"clips": [whole]}, {"clips": [english, chapter]}]
        clips.arrange([{"goals": goals}], "hi")
        self.assertEqual([goal["clips"] for goal in goals], [[english], [whole], [chapter]])


class Saving(unittest.TestCase):
    def test_which_file_stays(self):
        def made(*names, clips=1):
            return {"language": "hi", "parts": [{"id": name, "goals": [{"goal": f"Step {number}", "clips": [1] * (number < clips)} for number in range(3)]} for name in names]}

        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder) / "courses"
            one = course.save(made(ONE), folder)
            self.assertEqual(one, course.save(made(ONE), folder))
            # Another course that begins with the same concept, and names that only differ in a sign
            files = {one, course.save(made(ONE, "sewing/zips"), folder), course.save(made("x/1x+"), folder), course.save(made("x/1x-"), folder)}
            self.assertEqual((len(files), set(folder.glob("*.json"))), (4, files))
            for clips, complete, stays in ((2, False, 2), (1, False, 2), (2, False, 2), (0, True, 0), (1, False, 1)):
                course.save(made(ONE, clips=clips), folder, complete)
                self.assertEqual(course._goals_with_clips(json.loads(one.read_text(encoding="utf-8"))), stays)


    def test_atomic_replacement_retries_a_file_temporarily_open_on_windows(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            new = {"language": "hi", "good_until": "2026-12-26", "parts": [{"id": ONE, "goals": []}]}
            file = course.save(new | {"good_until": "2026-12-01"}, folder)
            real_replace = Path.replace
            attempts = []

            def windows_replace(draft, destination):
                attempts.append(destination)
                if len(attempts) == 1:
                    raise PermissionError("The old file is open")
                return real_replace(draft, destination)

            with mock.patch.object(Path, "replace", windows_replace):
                course.save(new, folder)
            self.assertEqual(attempts, [file, file])
            self.assertEqual(json.loads(file.read_text(encoding="utf-8")), new)
            self.assertFalse(list(folder.glob(".course-*")))

    def test_regenerating_keeps_a_saved_reading(self):
        reading = {"title": "Threading Manual", "section": "Bobbin"}
        goal = {"goal": "Insert the bobbin", "clips": []}
        new = {"language": "hi", "parts": [{"id": ONE, "goals": [goal.copy()]}]}
        old = {"language": "hi", "parts": [{"id": ONE, "goals": [goal | {"reading": reading}]}]}
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            file = course.save(old, folder)
            self.assertEqual(course.save(new, folder), file)
            self.assertEqual(json.loads(file.read_text(encoding="utf-8"))["parts"][0]["goals"][0]["reading"], reading)


class TheCommand(unittest.TestCase):
    def run_it(self, *words, concepts=None, keys=None):
        world = World()
        world.concepts = world.concepts if concepts is None else concepts
        keys = {course.KEY: world.sarvam.KEY, course.YOUTUBE_KEY: world.youtube.KEY, "SARVAM_BUDGET": "99999"} if keys is None else keys
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            folder, screen = Path(folder), io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
            stopped = None
            with (mock.patch.object(sys, "argv", ["course.py", *words]), mock.patch.object(sys, "stdout", screen),
                  mock.patch.object(course, "secret", keys.get),
                  mock.patch.object(course, "api_keys", lambda name: tuple(key for key in (keys.get(name), keys.get(name + "_BACKUP")) if key)),
                  mock.patch.object(course, "ReadingFinder", return_value=mock.Mock(
                      prepare=mock.Mock(return_value={}), find=mock.Mock(return_value=None))),
                  mock.patch.object(course, "open_memory", lambda: open_memory(folder / "memory.db")),
                  mock.patch.object(course, "open_library", lambda: open_library(folder / "library.db")),
                  mock.patch.object(course, "Sarvam", lambda key, purse: world.sarvam.door(purse) if key else Sarvam(key, purse)),
                  mock.patch.object(course, "YouTube", lambda key, quota, saved: YouTube(key, quota, saved, world.youtube)),
                  mock.patch.object(course, "COURSES", folder / "courses")):
                try:
                    course.main()
                except SystemExit as stop:
                    stopped = str(stop)
                screen.flush()
            with closing(open_memory(folder / "memory.db")) as db:
                self.assertNotIn("I failed", "\n".join(db.iterdump()))
            files = {file.name: file.read_text(encoding="utf-8") for file in (folder / "courses").glob("*.json")}
        return screen.buffer.getvalue().decode("utf-8"), files, stopped

    def test_a_course(self):
        said, files, stopped = self.run_it("I failed at sewing", "--language", "hi")
        (name, text), = files.items()
        self.assertRegex(name, r"^sewing-threading\.[0-9a-f]{6}\.hi\.json$")
        self.assertIsNone(stopped)
        self.assertIn("hi: Threading", text)
        self.assertNotIn("I failed", text)  # a wish is nobody else's business
        for words in ("and 2 have a clip", name, "This run cost about", "Sarvam Prism", "YouTube searches today: 3 of 100."):
            self.assertIn(words, said)

    def test_broad_course_saves_each_part_under_the_final_course_id(self):
        concepts = [{"name": "Threading", "subject": "Sewing"}, {"name": "Hems", "subject": "Sewing"}]
        said, files, stopped = self.run_it("sewing", concepts=concepts)
        self.assertIsNone(stopped)
        (name, text), = files.items()
        self.assertIn(f"Course checkpoint: {Path(name).stem} 1/2", said)
        self.assertEqual([part["id"] for part in json.loads(text)["parts"]], [ONE, "sewing/hems"])

    def test_personalized_plan_orders_prerequisites_and_caps_large_outputs(self):
        concepts = [
            {"name": "Hems", "subject": "Sewing", "requires": ["2"]},
            {"name": "Threading", "subject": "Sewing"},
            *({"name": f"Extra {i}", "subject": "Sewing"} for i in range(8)),
        ]
        with mock.patch.object(sys.modules[__name__], "GOALS", [f"Complete task {i}" for i in range(16)]):
            said, files, stopped = self.run_it("--profile", '{"scope":"essentials","sources":"written"}', "sewing", concepts=concepts)
        self.assertIsNone(stopped)
        result = json.loads(next(iter(files.values())))
        self.assertEqual([part["id"] for part in result["parts"]], [ONE, "sewing/hems"])
        self.assertEqual([len(part["goals"]) for part in result["parts"]], [3, 3])
        self.assertIn("YouTube searches today: 0 of 100", said)

    def test_longer_video_preference_can_keep_a_longer_chapter(self):
        _, files, stopped = self.run_it("--profile", '{"pace":"long","minutes":45}', "--language", "hi", "sewing")
        self.assertIsNone(stopped)
        bobbin = json.loads(next(iter(files.values())))["parts"][0]["goals"][1]
        self.assertEqual([(clip["starts"], clip["ends"]) for clip in bobbin["clips"]], [(540, 1800)])

    def test_a_search_that_failed(self):
        with mock.patch.object(World, "decide", staticmethod(lambda text, question: "broken")):
            said, files, stopped = self.run_it("I failed at sewing")
        self.assertEqual((len(files), stopped), (1, None))
        self.assertIn("One search failed. Run the same command again", said)

    def test_without_a_wish_it_cleans_up(self):
        said, files, stopped = self.run_it()
        self.assertEqual((files, stopped), ({}, None))
        self.assertIn("Everything old is deleted", said)

    def test_a_wish_that_nobody_can_teach(self):
        said, files, stopped = self.run_it("I failed at asdf", concepts=[])
        self.assertEqual((files, stopped), ({}, "\nSorry, not that."))

    def test_without_a_key_for_sarvam(self):
        said, files, stopped = self.run_it("sewing", keys={"SARVAM_BUDGET": "99999"})
        self.assertEqual(files, {})
        self.assertIn("need Sarvam", stopped)

    def test_no_youtube_key_leaves_a_written_course(self):
        said, files, stopped = self.run_it("sewing", keys={course.KEY: FakeSarvam.KEY, "SARVAM_BUDGET": "99999"})
        self.assertIsNone(stopped)
        self.assertEqual(len(files), 1)
        self.assertIn("Video service unavailable:", said)


if __name__ == "__main__":
    unittest.main()
