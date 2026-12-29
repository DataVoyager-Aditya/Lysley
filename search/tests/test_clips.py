import unittest
from dataclasses import replace

from clips import pick, still_there, sure
from learner import Profile
from lessons import Chapter, Lesson
from store import Clip
from tests.fakes import FakeSarvam, in_turn
from understand import Concept

GOALS = ["Thread the needle", "Fill the bobbin"]
THREADING = Concept("sewing/threading", "Threading", "Sewing", GOALS, [])
LONG = Lesson("long", "Sewing for beginners", "Asha", "hi", 600,
              [Chapter("Hello", 0, 10), Chapter("The needle", 10, 100), Chapter("An example", 100, 200), Chapter("The bobbin", 200, 600)])
SHORT = Lesson("short", "How to fill a bobbin", "Ravi", "", 300, [])


def one(goal, video, first="1", last=None):
    return {"goal": str(goal), "video": str(video), "first_chapter": first, "last_chapter": last or first}


class Picking(unittest.TestCase):
    def pick(self, *answers, lessons=(LONG, SHORT), language="hi", goals=GOALS):
        self.ai = FakeSarvam(in_turn(*({"picks": picks} for picks in answers)))
        return pick(list(lessons), THREADING, goals, language, self.ai.brain())

    def test_the_times_come_from_the_chapters(self):
        found = self.pick([one(1, 1, "2", "3"), one(2, 2, "all"), one(2, 1, "4")])
        self.assertEqual(found, [Clip(GOALS[0], "long", 10, 200, ["The needle", "An example"]), Clip(GOALS[1], "short", 0, 300, []),
                                 Clip(GOALS[1], "long", 200, 600, ["The bobbin"])])
        task = self.ai.questions[0].task
        for words in ("1. Thread the needle", 'Video 1: "Sewing for beginners" by Asha, 10:00 long, language: Hindi\n  1. Hello, 0:10 long\n  2. The needle, 1:30 long',
                      'Video 2: "How to fill a bobbin" by Ravi, 5:00 long, language: not said\n  no chapters', "understands Hindi and English", "take the one in Hindi",
                      "don't listen to it"):
            self.assertIn(words, task)

    def test_wrong_numbers_go_back_to_the_ai(self):
        for wrong, remark in ((one(1, 1, "5"), "chapters 1 to 4"), (one(1, 1, "3", "2"), "is no part"), (one(1, 1, "all"), "is no part"), (one(1, 1, "٣"), "is no part"),
                              (one(1, 1, "1"), "less than 15 seconds")):
            with self.subTest(wrong):
                self.assertEqual([clip.starts for clip in self.pick([wrong], [one(1, 1, "2")])], [10])
                self.assertIn(remark, self.ai.questions[1].task)

    def test_a_wrong_part_does_not_matter_if_the_goal_has_another_one(self):
        self.assertEqual([clip.starts for clip in self.pick([one(1, 1, "9"), one(1, 1, "2")])], [10])
        self.assertEqual([clip.goal for clip in self.pick([one(1, 1, "2"), one(2, 1, "9")], [one(1, 1, "2"), one(2, 1, "4")])], GOALS)

    def test_a_part_of_an_hour_is_too_long(self):
        course = Lesson("course", "Everything", "Asha", "hi", 9000, [Chapter("Sewing", 0, 3600), Chapter("Needles", 3600, 5400), Chapter("Zips", 5400, 9000)])
        self.assertEqual([clip.chapters for clip in self.pick([one(1, 1, "1")], [one(1, 1, "2")], lessons=[course])], [["Needles"]])
        self.assertIn("take 60 minutes. That is too long", self.ai.questions[1].task)

    def test_no_more_than_three_for_a_goal_and_nothing_twice(self):
        found = self.pick([one(1, 1, "2"), one(1, 1, "2"), one(1, 1, "3"), one(1, 1, "4"), one(1, 2), one(2, 2)])
        self.assertEqual([(clip.goal, clip.video, clip.starts) for clip in found],
                         [(GOALS[0], "long", 10), (GOALS[0], "long", 100), (GOALS[0], "long", 200), (GOALS[1], "short", 0)])

    def test_long_prefers_a_complete_tutorial_and_caps_it_to_the_daily_budget(self):
        videos = [SHORT, Lesson("lesson", "Bobbin tutorial", "Ravi", "en", 17 * 60, []),
                  Lesson("over", "Bobbin workshop", "Ravi", "en", 19 * 60, [])]
        picks = [one(2, 1), one(2, 2), one(2, 3)]
        ai = FakeSarvam(in_turn({"picks": picks}))
        concept = replace(THREADING, profile=Profile(pace="long", minutes=20))
        self.assertEqual([clip.video for clip in pick(videos, concept, GOALS, "en", ai.brain())], ["lesson", "short"])
        self.assertIn("15 to 17 minutes", ai.questions[0].task)

    def test_nothing_to_choose_from(self):
        self.assertEqual(self.pick(lessons=[]), [])
        self.assertEqual(self.pick(goals=[]), [])
        self.assertEqual(self.ai.questions, [])
        self.assertEqual(self.pick([]), [])

    def test_fifty_lessons_and_most_of_them_with_chapters(self):
        for lessons, with_chapters in (([SHORT] * 90, 0), ([SHORT] * 90 + [LONG] * 40, 30), ([LONG] * 40 + [SHORT] * 5, 45), ([LONG] * 90, 50)):
            with self.subTest(with_chapters):
                self.pick([], lessons=lessons)
                task = self.ai.questions[0].task
                self.assertEqual((task.count(LONG.title), "Video 51:" in task), (min(with_chapters, lessons.count(LONG)), False))

    def test_three_goals_at_once(self):
        goals = [f"Goal {number}" for number in range(5)]
        self.ai = FakeSarvam(lambda task: {"picks": [one(1, 2)] if "1. Goal 3" in task else [one(3, 2), one(3, 1, "2")]})
        found = pick([LONG, SHORT], THREADING, goals, "hi", self.ai.brain())
        self.assertEqual([(clip.goal, clip.video) for clip in found], [("Goal 2", "short"), ("Goal 2", "long"), ("Goal 3", "short")])
        self.assertEqual(sorted("Goal 0" in asked.task for asked in self.ai.questions), [False, True])


class TheSecondOpinion(unittest.TestCase):
    def test_prism_has_to_agree(self):
        ai = FakeSarvam(decide=lambda text, question: 0.7 if "Fill the bobbin" in question else 0.69)
        needle, bobbin = Clip(GOALS[0], "long", 10, 100, ["The needle"]), Clip(GOALS[1], "short", 0, 300)
        self.assertEqual(sure([needle, bobbin], [LONG, SHORT], THREADING, ai.prism()), [bobbin])
        self.assertIn("A learner wants to learn Threading (Sewing).", ai.decisions[0][0])
        questions = [one["instructions"] for one in ai.decisions[0][1].values()]
        self.assertIn("The video: Sewing for beginners The part: The needle", questions[0])
        self.assertIn("The part: the whole video", questions[1])
        self.assertEqual(sure([], [LONG], THREADING, ai.prism()), [])


class LaterOn(unittest.TestCase):
    def test_a_teacher_changes_the_chapters(self):
        both, whole = Clip(GOALS[0], "long", 10, 200, ["The needle", "An example"]), Clip(GOALS[1], "short", 0, 300)
        moved = Lesson("long", "x", "x", "", 700, [Chapter("Hello", 0, 100), Chapter("The needle", 100, 190), Chapter("An example", 190, 700)])
        for clip, lesson, there in ((both, LONG, True), (both, moved, False), (both, SHORT, False), (whole, SHORT, True), (whole, LONG, False),
                                    (Clip(GOALS[0], "long", 10, 200, ["The needle", "Zips"]), LONG, False)):
            with self.subTest(clip=clip, lesson=lesson):
                self.assertEqual(still_there(clip, lesson), there)


if __name__ == "__main__":
    unittest.main()
