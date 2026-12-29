"""Local course maker status and saved lesson source lookup."""

import json
import sys
import tempfile
import threading
import time
import unittest
from contextlib import closing
from datetime import timedelta
from functools import partial
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from serve import Page, Workshop
from store import open_library, utc_now


class MakerStatus(unittest.TestCase):
    def test_hosted_runs_are_visible_only_to_the_requesting_browser(self):
        workshop = Workshop()
        workshop.jobs["new"] = {"state": "ready", "since": 0, "seconds": 2, "wish": "Loops"}
        workshop.jobs["old"] = {"state": "ready", "since": 0, "seconds": 3, "wish": "Sewing"}
        self.assertEqual(workshop.now(""), {"state": "idle"})
        self.assertEqual(workshop.now("unknown"), {"state": "idle"})
        self.assertEqual(workshop.now("old"), {"state": "ready", "seconds": 3, "wish": "Sewing"})
        self.assertEqual(workshop.now("new"), {"state": "ready", "seconds": 2, "wish": "Loops"})

    def run_job(self, script, timeout=5):
        workshop = Workshop(timeout=timeout)
        job = {"state": "working", "since": workshop.clock()}
        workshop.jobs[None] = job
        workshop._work(job, [sys.executable, "-B", "-c", script])
        return workshop.now()

    def test_failure_shows_the_error_instead_of_the_concept_name(self):
        result = self.run_job(
            "import sys\nprint('Biological neurons (Neural Networks)')\n"
            "sys.exit('The daily YouTube quota is used up.')"
        )
        self.assertEqual((result["state"], result["problem"]), ("failed", "The daily YouTube quota is used up."))

    def test_partial_course_can_still_be_opened(self):
        result = self.run_job("print('The course is in sewing.hi.json')\nprint('One search failed. Run the same command again.')")
        self.assertEqual((result["state"], result["course"]), ("partial", "sewing.hi"))

    def test_timeout_stops_the_job(self):
        result = self.run_job("import time\ntime.sleep(20)", timeout=0.1)
        self.assertEqual(result["state"], "failed")
        self.assertIn("stopped making progress", result["problem"])

    def test_failed_run_keeps_its_checkpoint(self):
        result = self.run_job("import sys\nprint('Course checkpoint: sewing.hi 1/3')\nsys.exit('Sarvam stopped.')")
        self.assertEqual((result["state"], result["course"], result["completed_parts"]), ("partial", "sewing.hi", 1))
        self.assertEqual(result["problem"], "Sarvam stopped.")

    def test_two_browsers_make_courses_and_more_browsers_can_queue(self):
        origin = "https://lysley.example"
        workshop = Workshop(workers=2, waiting_limit=2)
        releases = {wish: threading.Event() for wish in ("First", "Second", "Third", "Fourth")}
        started = {wish: threading.Event() for wish in releases}

        def work(job, command):
            wish = command[-1]
            started[wish].set()
            releases[wish].wait(5)
            with workshop.lock:
                job.update(state="ready", course=wish.lower())

        workshop._work = work
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Page, workshop=workshop, public_origin=origin))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.addCleanup(lambda: [event.set() for event in releases.values()])

        def request(wish=None, cookie=""):
            headers = {"Host": "lysley.example", "Origin": origin, "Cookie": cookie, "Content-Type": "application/json"}
            body = json.dumps({"wish": wish, "language": "en"}) if wish else None
            with closing(HTTPConnection("127.0.0.1", server.server_port, timeout=3)) as client:
                client.request("POST" if wish else "GET", "/maker", body, headers)
                response = client.getresponse()
                return response.status, json.loads(response.read()), response.getheader("Set-Cookie", "").split(";")[0]

        cookies = {}
        for wish, state in (("First", "working"), ("Second", "working"), ("Third", "queued"), ("Fourth", "queued")):
            status, result, cookie = request(wish, request()[2])
            self.assertEqual((status, result["state"], result["wish"]), (202, state, wish))
            cookies[wish] = cookie
        self.assertEqual(len(set(cookies.values())), 4)
        self.assertTrue(started["First"].wait(2))
        self.assertTrue(started["Second"].wait(2))
        self.assertFalse(started["Third"].is_set())
        self.assertEqual(request(cookie=cookies["Third"])[1]["position"], 1)
        self.assertEqual(request(cookie=cookies["Fourth"])[1]["position"], 2)
        self.assertEqual(request("Another topic", cookies["Third"])[1]["wish"], "Third")
        self.assertEqual(request("Fifth")[0], 429)
        self.assertEqual(request()[1], {"state": "idle"})

        releases["First"].set()
        self.assertTrue(started["Third"].wait(2))
        self.assertEqual(request(cookie=cookies["First"])[1]["course"], "first")
        self.assertEqual(request(cookie=cookies["Second"])[1]["state"], "working")
        self.assertEqual(request(cookie=cookies["Third"])[1]["state"], "working")
        self.assertEqual(request(cookie=cookies["Fourth"])[1]["position"], 1)
        releases["Second"].set()
        self.assertTrue(started["Fourth"].wait(2))
        releases["Third"].set()
        releases["Fourth"].set()
        deadline = time.monotonic() + 2
        while workshop.running and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertEqual(workshop.running, 0)


class SavedReading(unittest.TestCase):
    def test_fills_only_the_requested_bridge_and_keeps_existing_video_and_quiz(self):
        goal = {"goal": "Read sample measurements", "clips": [{"title": "Example"}], "questions": ["Check the result"],
                "bridge": {"title": "Comparing controls", "check": "Which sample is the control?"}}
        course = {"language": "en", "good_until": (utc_now().date() + timedelta(days=1)).isoformat(),
                  "parts": [{"subject": "Experimental design", "goals": [goal]}]}
        reading = {"title": "Controls", "section": "Control groups", "url": "https://example.org/controls"}
        with tempfile.TemporaryDirectory() as folder, patch("serve.ReadingFinder") as finder, \
                patch("serve.open_library", side_effect=lambda: open_library(":memory:")), patch("serve.secret", return_value=None):
            file = Path(folder) / "experiment.en.json"
            file.write_text(json.dumps(course), encoding="utf-8")
            finder.return_value.find.return_value = reading
            finder.return_value.prepare.return_value = {}
            workshop = Workshop()
            workshop.jobs[None] = {"state": "working"}
            self.assertEqual(workshop.add_reading(file, 1, "lesson"), ({"reading": None}, 200))
            self.assertEqual(workshop.add_reading(file, 1, "bridge"), ({"reading": reading}, 200))
            self.assertEqual(workshop.add_reading(file, 1, "bridge"), ({"reading": reading}, 200))
            self.assertEqual(workshop.add_reading(file, 2, "bridge")[1], 404)
            finder.return_value.find.assert_called_once()
            goal["bridge"]["reading"] = reading
            self.assertEqual(json.loads(file.read_text(encoding="utf-8")), course)

    def test_preserves_bridge_reading_saved_while_lesson_lookup_is_running(self):
        goal = {"goal": "Read measurements", "clips": [], "bridge": {"title": "Controls", "check": "Which group is the control?"}}
        course = {"language": "en", "good_until": (utc_now().date() + timedelta(days=1)).isoformat(),
                  "parts": [{"subject": "Experimental design", "goals": [goal]}]}
        with tempfile.TemporaryDirectory() as folder, patch("serve.ReadingFinder") as finder, \
                patch("serve.open_library", side_effect=lambda: open_library(":memory:")), patch("serve.secret", return_value=None):
            file = Path(folder) / "experiment.en.json"
            file.write_text(json.dumps(course), encoding="utf-8")

            def lookup(*args):
                goal["bridge"]["reading"] = {"title": "Bridge source"}
                file.write_text(json.dumps(course), encoding="utf-8")
                return {"title": "Lesson source"}

            finder.return_value.find.side_effect = lookup
            finder.return_value.prepare.return_value = {}
            self.assertEqual(Workshop().add_reading(file, 1, "lesson"), ({"reading": {"title": "Lesson source"}}, 200))
            goal["reading"] = {"title": "Lesson source"}
            self.assertEqual(json.loads(file.read_text(encoding="utf-8")), course)
