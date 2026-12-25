import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

import store
from quota import Quota


def days_ago(days):
    now = store.utc_now()
    return lambda: now - timedelta(days=days)


class BorrowedData(unittest.TestCase):
    def test_borrowed_data_is_deleted_after_10_days_and_ours_stays(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            path = Path(folder) / "new" / "library.db"
            db = store.open_database(path)
            for name, days in (("old", 11), ("new", 9)):
                store.SavedAnswers(db, days_ago(days)).put(name, {"title": f"{name} title"})
                store.save_queues(db, name, "en", {"search": ["video"]}, days_ago(days))
                Quota(db, days_ago(days)).spend("search", name)
            db.close()

            db = store.open_database(path)  # opening the database is what clears old data out
            saved = store.SavedAnswers(db)
            self.assertEqual((saved.get("old"), saved.get("new")), (None, {"title": "new title"}))
            self.assertEqual([row["concept"] for row in db.execute("select concept from candidates")],
                             ["new"])
            self.assertEqual(db.execute("select count(*) from quota_log").fetchone()[0], 2)
            db.close()
            self.assertIn(b"new title", path.read_bytes())
            self.assertNotIn(b"old title", path.read_bytes())  # wiped from the disk as well

    def test_saving_queues_replaces_the_old_ones_for_that_concept_and_language_only(self):
        db = store.open_database(":memory:")
        store.save_queues(db, "chain_rule", "en", {"trusted": ["a", "b"], "search": ["c"]})
        store.save_queues(db, "chain_rule", "hi", {"trusted": ["d"]})
        store.save_queues(db, "chain_rule", "en", {"trusted": ["b"], "search": []})
        rows = db.execute("select language, finder, place, video_id from candidates order by 1, 2, 3")
        self.assertEqual([tuple(row) for row in rows],
                         [("en", "trusted", 1, "b"), ("hi", "trusted", 1, "d")])
        self.assertEqual(store.queue_lengths(db, "chain_rule", "en"), {"trusted": 1})
        db.close()

    def test_when_a_concept_last_had_its_turn(self):
        db = store.open_database(":memory:")
        self.assertEqual(store.last_turn(db, "chain_rule", "en"), ("", False))
        for complete in (True, False):
            store.note_turn(db, "chain_rule", "en", complete, days_ago(40)().isoformat())
            self.assertEqual(store.last_turn(db, "chain_rule", "en")[1], complete)
        store.forget_old_data(db)  # this is ours, so it stays
        self.assertLess("2026", store.last_turn(db, "chain_rule", "en")[0])
        self.assertEqual(store.last_turn(db, "chain_rule", "hi"), ("", False))
        db.close()

    def test_what_the_ai_watched(self):
        db = store.open_database(":memory:")
        self.addCleanup(db.close)
        place = (db, "chain_rule", "en")
        for video, days in (("old", 11), ("new", 9)):
            with mock.patch("store.utc_now", days_ago(days)):
                store.begin_video(*place, video, "UC-1", "search", "Do it")
                store.note_part(*place, video, 2, [store.Clip("Do it", video, 10, 70, [{"says": "गुणा", "shows": "x²"}], "gemini")])
        with self.assertRaises(store.sqlite3.IntegrityError):
            store.begin_video(*place, "new", "UC-1", "search", "")  # nobody watches a video twice for one concept
        for other in (("limits", "en"), ("chain_rule", "hi")):  # the same video for something else
            store.begin_video(db, *other, "new", "UC-1", "search", "")
        store.note_part(*place, "new", 3, [], gap=True)
        store.note_busy(*place, "new")
        store.end_video(*place, "new", "done")
        old, new = store.clips(*place)
        new.state, new.lines = "good", new.lines + [{"says": "और", "shows": ""}]
        store.judge_clip(db, new)
        self.assertEqual(store.clips(*place), [old, new])
        def rows(*of):
            return [(row["video_id"], row["parts"], row["gaps"], row["busy"], row["state"]) for row in store.watched(db, *of)]
        self.assertEqual(rows("chain_rule", "en"), [("old", 2, 0, 0, "begun"), ("new", 3, 1, 1, "done")])
        for other in (("limits", "en"), ("chain_rule", "hi")):
            self.assertEqual((rows(*other), store.clips(db, *other)), ([("new", 0, 0, 0, "begun")], []))
        store.forget_old_data(db)  # it is borrowed until YouTube says that we may keep it
        self.assertEqual(store.clips(*place), [new])
        self.assertEqual([row["video_id"] for row in store.watched(*place)], ["new"])

    def test_when_a_concept_was_last_watched_for(self):
        db = store.open_database(":memory:")
        self.addCleanup(db.close)
        self.assertEqual(store.last_watched(db, "chain_rule", "en"), "")
        store.note_watched(db, "chain_rule", "en", days_ago(40))
        store.forget_old_data(db)  # this is ours, so it stays
        self.assertLess("2026", store.last_watched(db, "chain_rule", "en"))
        self.assertEqual(store.last_watched(db, "chain_rule", "hi"), "")

    def test_only_one_run_at_a_time(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            folder = Path(folder) / "new"
            for _ in range(2):  # the way is free again afterwards
                with store.only_one_run(folder):
                    with self.assertRaisesRegex(store.AlreadyRunning, "in another window"), store.only_one_run(folder):
                        self.fail("two runs at once")

    def test_getting_the_queues_back(self):
        db = store.open_database(":memory:")
        self.addCleanup(db.close)
        store.save_queues(db, "chain_rule", "en", {"trusted": ["b", "a"], "search": ["c"], "courses": []})
        self.assertEqual(store.queues(db, "chain_rule", "en"), {"trusted": ["b", "a"], "search": ["c"]})

    def test_we_delete_before_youtubes_limit_of_30_days(self):
        # First as a saved answer, then as part of a queue, and then a week until someone runs it again.
        self.assertLess(2 * store.DAYS_WE_KEEP_BORROWED_DATA + 7, 30)
