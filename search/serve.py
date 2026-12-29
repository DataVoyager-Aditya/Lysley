"""Shows the app on this computer, and makes the courses that people ask it for.

    python search/serve.py          then open http://localhost:8787

  GET  /                the app, from the folder app
  GET  /landing/        the landing page, from the folder site-draft
  GET  /courses         all courses that are ready, without their lessons
  GET  /courses/<id>    one whole course
  POST /courses/<id>/<lesson>/reading   search for a missing lesson or bridge source
  GET  /maker           what the course maker is doing now
  POST /maker           make a course: {"wish": "for loops in Python", "language": "bn"}

The default server is local. A configured HTTPS deployment accepts course requests from its own app
and tracks each browser's place in a shared queue.
"""

import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import threading
import time
from collections import deque
from datetime import date
from contextlib import closing
from dataclasses import asdict
from functools import partial
from http.cookies import CookieError, SimpleCookie
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from clips import arrange
from brain import Brain
from course import COURSES, course_write, forget_old_courses, write_course
from languages import LANGUAGES
from learner import Profile, placement_questions, study_schedule
from memory import Memory, open_memory
from purse import Purse, limit_from
from prism import Prism
from quota import next_reset
from readings import BRAVE_KEY, ReadingFinder
from research_examples import example_paper, needs_paper
from sarvam import KEY, Sarvam, SarvamError
from settings import api_keys, secret
from store import SavedAnswers, open_library, utc_now

APP = Path(__file__).resolve().parent.parent / "app"
LANDING = APP.with_name("site-draft")
PORT = 8787
LONGEST_WISH = 200  # letters
MAKER_TIMEOUT = 8 * 60  # seconds without progress
HOSTED_WORKERS = 2
WAITING_LIMIT = 12
FINISHED_LIMIT = 64


def shelf(folder=COURSES, today=None):
    """All courses that are ready, the oldest first, with what their cover says."""
    today, courses = today or utc_now().date(), []
    for file in folder.glob("*.json"):
        course = read(file, today)
        if course:
            goals = [goal for part in course["parts"] for goal in part["goals"]]
            courses.append({"id": file.stem, "language": course["language"], "good_until": course["good_until"],
                            "name": course.get("title") or course["parts"][0]["name"],
                            "in_english": course.get("title_in_english") or course["parts"][0].get("in_english", ""),
                            "lessons": len(goals), "with_video": sum(bool(goal["clips"]) for goal in goals)})
    return sorted(courses, key=lambda one: (one["good_until"], one["id"]))


def read(file, today):
    """A course, or None if nobody can read it or YouTube's data in it is too old."""
    try:
        course = json.loads(file.read_text(encoding="utf-8"))
        if date.fromisoformat(course["good_until"]) >= today:
            arrange(course["parts"], course["language"])
            if course.get("daily_minutes"):
                course["study_days"] = study_schedule(course["parts"], course["daily_minutes"])
            return course
    except (OSError, ValueError, KeyError, TypeError):
        return None


class Workshop:
    """Runs a limited number of courses and starts waiting requests in order."""

    def __init__(self, start=subprocess.Popen, clock=time.monotonic, timeout=MAKER_TIMEOUT, workers=1, waiting_limit=0):
        self.start, self.clock, self.lock = start, clock, threading.Lock()
        self.timeout, self.workers, self.waiting_limit = timeout, workers, waiting_limit
        self.running = 0
        self.waiting = deque()
        self.jobs = {}
        self.placement_slots = threading.BoundedSemaphore(2)
        self.reading_slots = threading.BoundedSemaphore(2)

    def make(self, wish, language, profile=None, run=None):
        """Start or queue a course. Return None if all slots are full."""
        # The wish comes last, after "--", so that it can never be read as an option
        command = [sys.executable, "-B", "-X", "utf8", str(Path(__file__).with_name("course.py")), "--language", language,
                   "--profile", json.dumps(asdict(profile or Profile()), ensure_ascii=False), "--", wish]
        with self.lock:
            previous = self.jobs.get(run)
            if previous and previous["state"] in ("queued", "working"):
                return self._status(previous)
            if self.running >= self.workers and len(self.waiting) >= self.waiting_limit:
                return None
            finished = [key for key, job in self.jobs.items() if job["state"] not in ("queued", "working")]
            for key in finished[:-FINISHED_LIMIT]:
                del self.jobs[key]
            job = {"state": "queued", "wish": wish, "language": language, "since": self.clock(), "seconds": 0}
            self.jobs.pop(run, None)
            self.jobs[run] = job
            self.waiting.append((job, command))
            self._start_waiting()
            return self._status(job)

    def _start_waiting(self):
        while self.waiting and self.running < self.workers:
            job, command = self.waiting.popleft()
            job.update(state="working", since=self.clock())
            self.running += 1
            threading.Thread(target=self._run_job, args=(job, command), daemon=True).start()

    def _run_job(self, job, command):
        try:
            self._work(job, command)
        finally:
            with self.lock:
                if job["state"] == "working":
                    job.update(state="failed", problem="The course maker stopped unexpectedly. Try again.")
                self.running -= 1
                self._start_waiting()

    def placement(self, wish, language, profile):
        if not self.placement_slots.acquire(blocking=False):
            return None
        try:
            with closing(open_memory()) as memory, closing(open_library()) as library:
                purse = Purse(library, limit_from(secret("SARVAM_BUDGET")))
                return placement_questions(wish, language, profile, Memory(memory), Brain(Sarvam(api_keys(KEY), purse)))
        finally:
            self.placement_slots.release()

    def add_reading(self, file, number, kind):
        """Fill a missing reading in one saved lesson, without running the course maker."""
        if number < 1:
            return {"problem": "That lesson is unavailable."}, 404
        try:
            course, part, goal, item = reading_target(file, number, kind)
        except (OSError, ValueError, TypeError, KeyError, IndexError):
            return {"problem": "That lesson or bridge is unavailable."}, 404
        if item.get("reading"):
            return {"reading": item["reading"]}, 200
        target = item["title"] if kind == "bridge" else goal["goal"]
        focus = item["check"] if kind == "bridge" else goal["goal"]
        required = item.get("reading_required") or needs_paper(target, focus, *item.get("steps", []))
        if not required and item.get("reading_status") != "unavailable" and (item.get("clip") or item.get("clips")):
            return {"reading": None}, 200
        if not self.reading_slots.acquire(blocking=False):
            return {"problem": "Other reading searches are running. Try again shortly."}, 429

        try:
            language = course["language"]
            subject = part.get("in_english") or " ".join(dict.fromkeys(filter(None, (part.get("name"), part.get("subject")))))
            topic = course.get("title_in_english") or course.get("title") or ""
            reading = example_paper(f"{topic} {subject} {target}", target, focus) if required else None
            if not reading:
                options = {"paper": True} if required else {}
                if topic:
                    options["topic"] = topic
                if kind == "lesson" and item.get("title"):
                    options["label"] = item["title"]
                skills = item.get("skills", []) if kind == "lesson" else [focus, *item.get("steps", [])[:2]]
                with closing(open_library()) as library:
                    sarvam = Sarvam(api_keys(KEY), Purse(library, limit_from(secret("SARVAM_BUDGET"))))
                    finder = ReadingFinder(SavedAnswers(library), secret(BRAVE_KEY), brain=Brain(sarvam))
                    plans = finder.prepare(f"{topic} {subject}", {"0": [target, skills]}, language)
                    if "0" in plans:
                        options["plan"] = plans["0"]
                    reading = finder.find(Prism(sarvam), subject, target, focus, language, skills, **options)
        finally:
            self.reading_slots.release()
        if not reading:
            return {"reading": None}, 200

        with course_write(file.parent):
            try:
                latest, _, current_goal, current = reading_target(file, number, kind)
            except (OSError, ValueError, TypeError, KeyError, IndexError):
                return {"problem": "That lesson or bridge is unavailable."}, 404
            if current_goal["goal"] != goal["goal"]:
                return {"problem": "The lesson changed. Reopen it before retrying."}, 409
            if current.get("reading"):
                return {"reading": current["reading"]}, 200
            if not required and current.get("reading_status") != "unavailable" and (current.get("clip") or current.get("clips")):
                return {"reading": None}, 200
            if kind == "bridge" and (current.get("title"), current.get("check")) != (item.get("title"), item.get("check")):
                return {"problem": "The bridge changed. Reopen the lesson before retrying."}, 409
            current["reading"] = reading
            current.pop("reading_status", None)
            if required:
                current["reading_required"] = True
            write_course(file, latest)
        return {"reading": reading}, 200

    def _work(self, job, command):
        timed_out = threading.Event()
        problem = ""
        returncode = 1
        try:
            with tempfile.TemporaryFile(mode="w+b") as errors, self.start(
                command, stdout=subprocess.PIPE, stderr=errors, encoding="utf-8", errors="replace"
            ) as program:
                def stop():
                    if program.poll() is None:
                        timed_out.set()
                        program.kill()

                def timer():
                    return threading.Timer(self.timeout, stop)

                deadline = timer()
                deadline.start()
                try:
                    for line in program.stdout:
                        deadline.cancel()
                        deadline.join()
                        deadline = timer()
                        deadline.start()
                        with self.lock:
                            job.update(news(line))
                    returncode = program.wait()
                finally:
                    deadline.cancel()
                    deadline.join()
                errors.seek(0)
                error = errors.read(4096).decode("utf-8", errors="replace").strip()
                if not error.startswith("Traceback"):
                    problem = error
        except OSError:
            problem = "The local course maker could not start. Check the server terminal and try again."
        if timed_out.is_set():
            problem = "The course maker stopped making progress. Try the same request again to continue from saved work."
        with self.lock:
            job["seconds"] = round(self.clock() - job["since"])
            if returncode == 0 and job.get("course"):
                job["state"] = "partial" if job.pop("incomplete", False) else "ready"
                if "total_parts" in job:
                    job["completed_parts"] = job["total_parts"]
            elif job.get("course"):
                job["problem"] = problem or "The course maker stopped. You can open the completed parts and retry."
                job["state"] = "partial"
            else:
                job["problem"] = problem or "The course maker stopped unexpectedly. Try again."
                job["state"] = "failed"

    def now(self, run=None):
        with self.lock:
            job = self.jobs.get(run)
            return self._status(job) if job else {"state": "idle"}

    def _status(self, job):
        status = {name: thing for name, thing in job.items() if name != "since"}
        if job["state"] in ("working", "queued"):
            status["seconds"] = round(self.clock() - job["since"])
        if job["state"] == "queued":
            status["position"] = next(number for number, (waiting, _) in enumerate(self.waiting, 1) if waiting is job)
        return status


def reading_target(file, number, kind):
    course = json.loads(file.read_text(encoding="utf-8"))
    if date.fromisoformat(course["good_until"]) < utc_now().date():
        raise ValueError("Expired course")
    lessons = [(part, goal) for part in course["parts"] for goal in part["goals"]]
    part, goal = lessons[number - 1]
    item = goal.get("bridge") if kind == "bridge" else goal
    if not item:
        raise ValueError("Missing lesson or bridge")
    return course, part, goal, item


def save_reading_course(file, course):
    with course_write(file.parent):
        write_course(file, course)


def news(line):
    """What a line of the course maker tells us, for the page that shows how far it is."""
    if found := re.match(r"\s*(\d+) lessons\.$", line):
        return {"lessons": int(found[1])}
    if found := re.match(r"\s*(\d+) videos that we can use, (\d+) seem to teach it\. .* Prism agrees with (\d+)\.", line):
        return {"videos": int(found[1]), "fitting": int(found[2]), "parts": int(found[3])}
    if found := re.match(r"The course is in (.*)$", line.strip()):
        return {"course": Path(found[1]).stem}
    if found := re.fullmatch(r"Course checkpoint: (\S+) (\d+)/(\d+)\s*", line):
        return {"course": found[1], "completed_parts": int(found[2]), "total_parts": int(found[3])}
    if found := re.match(r"The course has (\d+) parts:", line):
        return {"total_parts": int(found[1]), "completed_parts": 0}
    if line.startswith("One search failed."):
        return {"incomplete": True}
    if line.startswith("Video search paused: "):
        return {"incomplete": True, "problem": line.removeprefix("Video search paused: ").strip(), "video_retry_at": next_reset().isoformat()}
    if line.startswith("Video service unavailable: "):
        return {"incomplete": True, "problem": line.removeprefix("Video service unavailable: ").strip()}
    if found := re.fullmatch(r"Course coverage: (\d+)/(\d+)\s*", line):
        return {"lessons_with_video": int(found[1]), "total_lessons": int(found[2])}
    return {}


class Page(SimpleHTTPRequestHandler):
    """Answers the browser."""

    protocol_version = "HTTP/1.1"
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".otf": "font/otf", ".svg": "image/svg+xml",
                      ".json": "application/json"}  # Windows sometimes has other ideas about .js

    def __init__(self, *things, workshop, courses=COURSES, public_origin="", **more):
        self.workshop, self.courses = workshop, courses
        self.public_origin = public_origin
        super().__init__(*things, **more)

    def translate_path(self, path):
        route = path.split("?", 1)[0]
        if route == "/landing" or route.startswith("/landing/"):
            directory, self.directory = self.directory, str(LANDING)
            try:
                file = Path(super().translate_path(path.removeprefix("/landing") or "/")).resolve()
            finally:
                self.directory = directory
            if file.is_relative_to(LANDING):
                parts = file.relative_to(LANDING).parts
                if not parts or parts == ("index.html",) or (
                    parts[0] in {"brand", "evo", "film", "fonts"} and not any(part.startswith(".") for part in parts)
                ):
                    return str(file)
            return str(LANDING / ".unavailable")
        return super().translate_path(path)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/health":
            return self.say({"status": "ok"})
        if not self.allowed():
            return
        if path == "/courses":
            return self.say(shelf(self.courses))
        if path == "/maker":
            run = self.current_run() if self.public_origin else None
            cookie = self.run_cookie() if run == "" else None
            return self.say(self.workshop.now(run), cookie=cookie)
        if found := re.fullmatch(r"/courses/([a-z0-9.-]+)", path):
            course = read(self.courses / f"{found[1]}.json", utc_now().date())
            return self.say(course or {"problem": "There is no such course."}, 200 if course else 404)
        return super().do_GET()

    def do_HEAD(self):
        if self.allowed():
            return super().do_HEAD()

    def do_POST(self):
        # Another website could send a wish to this address too, and we would pay for it. Browsers always say where a wish comes from
        if not self.allowed():
            return
        origin = self.headers.get("Origin", "")
        expected = self.public_origin or f"http://{self.headers.get('Host')}"
        if origin != expected and (origin or self.public_origin):
            self.close_connection = True  # We have not consumed the request body.
            return self.say({"problem": "Open the Lysley app to make this request."}, 403)
        reading = re.fullmatch(r"/courses/([a-z0-9][a-z0-9.-]*)/([1-9]\d{0,4})/reading", self.path)
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if not 0 < length <= 24_000:
                self.close_connection = True
                return self.say({"problem": "Check the request size."}, 400)
            asked = json.loads(self.rfile.read(length))
            if reading:
                kind = asked.get("kind")
                if kind not in ("lesson", "bridge") or self.headers.get("Content-Type") != "application/json":
                    return self.say({"problem": "Choose a lesson or bridge before searching."}, 400)
                file = self.courses / f"{reading[1]}.json"
                try:
                    answer, status = self.workshop.add_reading(file, int(reading[2]), kind)
                    return self.say(answer, status)
                except (SarvamError, OSError):
                    return self.say({"problem": "Reading search is unavailable right now."}, 503)
            wish, language = " ".join(asked["wish"].split()), asked["language"]
        except (ValueError, KeyError, TypeError, AttributeError):
            wish = language = ""
        if (self.path not in ("/maker", "/placement") or self.headers.get("Content-Type") != "application/json"
                or not wish or len(wish) > LONGEST_WISH or not isinstance(language, str) or language not in LANGUAGES):
            return self.say({"problem": "That is no wish that we understand."}, 400)
        try:
            profile = Profile.read(asked.get("profile", {}))
        except ValueError as problem:
            return self.say({"problem": str(problem)}, 400)
        if self.path == "/placement":
            try:
                questions = self.workshop.placement(wish, language, profile)
            except SarvamError as problem:
                return self.say({"problem": str(problem)}, 503)
            if questions is None:
                return self.say({"problem": "Other level checks are running. Try again shortly."}, 429)
            return self.say({"questions": questions})
        if self.public_origin:
            run = self.current_run() or secrets.token_urlsafe(24)
            status = self.workshop.make(wish, language, profile, run=run)
            if status is None:
                return self.say({"problem": "The course queue is full. Try again in a few minutes."}, 429)
            return self.say(status, 202, cookie=self.run_cookie(run))
        status = self.workshop.make(wish, language, profile)
        return self.say(status or self.workshop.now(), 202 if status else 409)

    def run_cookie(self, run=None):
        return f"lysley_run={run or secrets.token_urlsafe(24)}; Path=/maker; Max-Age=86400; Secure; HttpOnly; SameSite=Lax"

    def current_run(self):
        try:
            cookies = SimpleCookie(self.headers.get("Cookie", ""))
        except CookieError:
            return ""
        token = cookies["lysley_run"].value if "lysley_run" in cookies else ""
        return token if re.fullmatch(r"[\w-]{32}", token, re.ASCII) else ""

    def allowed(self):
        host = self.headers.get("Host", "").lower()
        if self.public_origin:
            if host == urlsplit(self.public_origin).netloc.lower():
                return True
        elif host.split(":", 1)[0] in ("localhost", "127.0.0.1"):
            return True
        self.close_connection = True
        self.say({"problem": "This address cannot access Lysley."}, 403)
        return False

    def say(self, thing, status=200, cookie=None):
        body = json.dumps(thing, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if cookie:
            self.send_header("Set-Cookie", cookie)
        if self.close_connection:
            self.send_header("Connection", "close")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def list_directory(self, path):
        self.send_error(404)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")  # so that you see a change at once
        super().end_headers()

    def log_message(self, *things):
        pass


def main():
    domain = os.environ.get("RAILWAY_PUBLIC_DOMAIN")
    origin = os.environ.get("LYSLEY_PUBLIC_ORIGIN") or (f"https://{domain}" if domain else "")
    origin = origin.rstrip("/")
    parsed = urlsplit(origin)
    if origin and (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.path
                   or parsed.query or parsed.fragment):
        raise SystemExit("Hosted Lysley needs an HTTPS public origin.")
    host = "0.0.0.0" if origin else "127.0.0.1"
    port = int(os.environ.get("PORT", PORT))
    if origin:
        forget_old_courses()
    workshop = Workshop(workers=HOSTED_WORKERS, waiting_limit=WAITING_LIMIT) if origin else Workshop()
    server = ThreadingHTTPServer((host, port), partial(Page, workshop=workshop, directory=str(APP),
                                                     public_origin=origin))
    print(f"The app is at {origin or f'http://localhost:{port}'}. Ctrl + C stops it.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
