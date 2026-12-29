import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from memory import Memory, fingerprint, open_memory
from together import all_at_once


class Remembering(unittest.TestCase):
    def setUp(self):
        self.db = open_memory(":memory:")
        self.addCleanup(self.db.close)
        self.memory = Memory(self.db)

    def test_thoughts_and_concepts(self):
        self.assertIsNone(self.memory.recall("words for x"))
        for answer in ({"names": ["श्रृंखला नियम"]}, {"names": ["chain rule"]}):
            self.memory.remember("words for x", answer, "a model")
            self.assertEqual(self.memory.recall("words for x"), answer)
        self.memory.forget("words for x")
        self.assertIsNone(self.memory.recall("words for x"))
        self.assertEqual(self.memory.concept("calculus/chain_rule", "The chain rule", "Calculus"), ("The chain rule", "Calculus"))
        self.assertEqual(self.memory.concept("calculus/chain_rule", "Chain Rule", "calculus"), ("The chain rule", "Calculus"))
        self.assertEqual(self.memory.concepts(), [("The chain rule", "Calculus")])

    def test_a_subject_is_always_written_the_same_way(self):
        self.memory.concept("machine_learning/trees", "Trees", "Machine learning")
        self.memory.concept("organic_chemistry/alkenes", "Alkenes", "Organic Chemistry")
        for wrote, subject in (("Machine Learning", "Machine learning"), ("machine-learning", "Machine learning"),
                               ("organic chemistry", "Organic Chemistry"), ("Machine", "Machine")):
            with self.subTest(wrote):
                self.assertEqual(self.memory.concept(f"x/{wrote}", "Something", wrote), ("Something", subject))

    def test_several_threads_remember_at_the_same_time(self):
        def work(number):
            self.memory.remember(f"goals of {number}", {"goals": [str(number)]}, "a model")
            return self.memory.recall(f"goals of {number}")["goals"]
        self.assertEqual(all_at_once(work, range(300)), [[str(number)] for number in range(300)])
        self.assertEqual(self.db.execute("select count(*) from thoughts").fetchone()[0], 300)

    def test_a_fingerprint(self):
        self.assertEqual(fingerprint("I want to SEW!"), fingerprint("i want to sew"))
        self.assertNotEqual(fingerprint("I want to sew"), fingerprint("I want to cook"))
        self.assertRegex(fingerprint("I want to sew"), "^[0-9a-f]{16}$")

    def test_it_is_still_there_the_next_time(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            path = Path(folder) / "new" / "memory.db"
            for _ in range(2):
                with closing(open_memory(path)) as db:
                    found = Memory(db).recall("x")
                    Memory(db).remember("x", {"a": 1}, "a model")
            self.assertEqual(found, {"a": 1})


if __name__ == "__main__":
    unittest.main()
