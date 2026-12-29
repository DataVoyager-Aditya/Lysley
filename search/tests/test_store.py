import tempfile
import unittest
from contextlib import closing
from datetime import timedelta
from pathlib import Path

from store import Clip, Library, SavedAnswers, forget_old_data, open_library, utc_now


class TheLibrary(unittest.TestCase):
    def setUp(self):
        self.db = open_library(":memory:")
        self.addCleanup(self.db.close)
        self.library = Library(self.db)

    def test_clips(self):
        first, second, third = Clip("Thread it", "a", 90, 240, ["सुई"]), Clip("Thread it", "b", 0, 300), Clip("Oil it", "a", 0, 90, ["Oil"])
        self.library.note_clips("sewing/threading", "hi", [first, third, second])
        self.library.note_clips("sewing/cutting", "hi", [])
        found = self.library.clips("sewing/threading", "hi")
        self.assertEqual([clip for clip in found if clip.goal == "Thread it"], [first, second])
        self.assertEqual((len(found), self.library.clips("sewing/threading", "ta"), self.library.clips("sewing/cutting", "hi")), (3, [], []))
        self.assertEqual([self.library.searched(*one) for one in (("sewing/threading", "hi"), ("sewing/cutting", "hi"), ("sewing/threading", "ta"))],
                         [True, True, False])
        self.library.note_clips("sewing/threading", "hi", [second], finished=False)  # a new search replaces the old one
        self.assertFalse(self.library.searched("sewing/threading", "hi"))
        self.assertEqual(self.library.clips("sewing/threading", "hi"), [second])

    def test_half_of_a_search_is_never_noted(self):
        with self.assertRaises(Exception):
            self.library.note_clips("sewing/threading", "hi", [Clip("Thread it", "a", 0, 9), Clip("Thread it", None, 0, 9)])
        self.assertEqual((self.library.searched("sewing/threading", "hi"), self.library.clips("sewing/threading", "hi")), (False, []))

    def test_youtubes_data_is_deleted_after_a_week(self):
        saved = SavedAnswers(self.db)
        saved.put({"video a": {"title": "सुई"}})
        self.library.note_clips("sewing/threading", "hi", [Clip("Thread it", "a", 0, 9)])
        self.db.execute("insert into spending values ('Mayura', 1, 'long ago')")
        for days, still_there in ((6, True), (8, False)):
            forget_old_data(self.db, lambda: utc_now() + timedelta(days=days))
            self.assertEqual((saved.get("video a") == {"title": "सुई"}, self.library.searched("sewing/threading", "hi"),
                              bool(self.library.clips("sewing/threading", "hi"))), (still_there,) * 3)
        self.assertEqual(self.db.execute("select count(*) from spending").fetchone()[0], 1)  # this is ours

    def test_it_is_still_there_the_next_time(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            for _ in range(2):
                with closing(open_library(Path(folder) / "data" / "library.db")) as db:
                    found = SavedAnswers(db).get("a question")
                    SavedAnswers(db).put({"a question": {"items": []}})
            self.assertEqual(found, {"items": []})


if __name__ == "__main__":
    unittest.main()
