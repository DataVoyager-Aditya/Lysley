"""Our library, one file: data/library.db.

  BORROWED  saved_answers  what YouTube told us
            clips          which parts of its videos we chose for which goal
            searched       for which concepts we have looked already
  OURS      quota_log      how much of YouTube's daily allowance we have used
            spending       what we have paid at Sarvam

YouTube lends us its data for 30 days at most. We delete it after seven, together with what we made from it, each time the library
opens. A finished course lasts 14 days more (course.py). So nothing gets older than 28 days, if somebody runs the program at least
once a week. Asking again always brings back only videos that still exist. We never keep a video, its sound or its subtitles: YouTube's own player shows them.
"""

import json
import sqlite3
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from settings import DATA_DIR

LIBRARY = DATA_DIR / "library.db"
DAYS_WE_KEEP_BORROWED_DATA = 7

TABLES = """
create table if not exists saved_answers (
  question  text primary key,           -- what we asked YouTube
  answer    text not null,              -- what it said, as JSON
  saved_at  text not null
);

create table if not exists clips (
  concept   text not null,              -- sewing/threading
  language  text not null,              -- the learner's, such as hi
  goal      text not null,
  place     integer not null,           -- 1 is the first one that the learner sees
  video     text not null,              -- YouTube's id for it
  starts    integer not null,           -- seconds from the beginning of the video
  ends      integer not null,
  chapters  text not null,              -- the names of its chapters, as JSON. Empty if it is a whole video without chapters
  chosen_at text not null,
  primary key (concept, language, goal, place)
);

create table if not exists searched (
  concept     text not null,
  language    text not null,
  searched_at text not null,
  primary key (concept, language)
);

create table if not exists quota_log (
  day       text not null,              -- the date in California
  purse     text not null check (purse in ('search', 'other')),
  what      text not null,              -- which call it was
  spent_at  text not null
);

create table if not exists spending (
  product   text not null,
  rupees    real not null,
  spent_at  text not null
);
"""


@dataclass
class Clip:
    """A part of a video that teaches one goal."""
    goal: str
    video: str
    starts: int  # seconds from the beginning of the video
    ends: int
    chapters: list = field(default_factory=list)


def utc_now():
    return datetime.now(timezone.utc)


class Shared(sqlite3.Connection):
    """A database that several threads use at once. After "with db:", only one of them can write, and the others wait for it."""

    def __init__(self, path):
        super().__init__(path, check_same_thread=False)
        self.turn = threading.RLock()

    def __enter__(self):
        self.turn.acquire()
        return super().__enter__()

    def __exit__(self, *problem):
        try:
            return super().__exit__(*problem)
        finally:
            self.turn.release()


def open_library(path=LIBRARY):
    """Open the library, creating it the first time, and clear out old borrowed data."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = Shared(path)
    db.row_factory = sqlite3.Row
    db.execute("pragma secure_delete = on")  # deleted data is wiped, not only unlinked
    db.executescript(TABLES)
    forget_old_data(db)
    return db


def forget_old_data(db, clock=utc_now):
    too_old = (clock() - timedelta(days=DAYS_WE_KEEP_BORROWED_DATA)).isoformat()
    with db:
        for table, when in (("saved_answers", "saved_at"), ("clips", "chosen_at"), ("searched", "searched_at")):
            db.execute(f"delete from {table} where {when} < ?", (too_old,))


class Library:
    def __init__(self, db, clock=utc_now):
        self.db = db
        self.clock = clock

    def searched(self, concept, language):
        """True if we have finished looking for videos about this concept, even if there were none."""
        return self.db.execute("select 1 from searched where concept = ? and language = ?", (concept, language)).fetchone() is not None

    def note_clips(self, concept, language, clips, finished=True):
        """Write down the parts that we chose for a concept, for each goal the best one first.

        All at once, so a run that is cut short never leaves half of them.

        finished  False if we still have to look for some goals
        """
        now, places = self.clock().isoformat(), {}
        with self.db:
            self.db.execute("delete from clips where concept = ? and language = ?", (concept, language))
            for clip in clips:
                places[clip.goal] = places.get(clip.goal, 0) + 1
                self.db.execute("insert into clips values (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                    concept, language, clip.goal, places[clip.goal], clip.video, clip.starts, clip.ends,
                    json.dumps(clip.chapters, ensure_ascii=False), now))
            self.db.execute("delete from searched where concept = ? and language = ?", (concept, language))
            if finished:
                self.db.execute("insert into searched values (?, ?, ?)", (concept, language, now))

    def clips(self, concept, language):
        """All parts for a concept. For each goal, the best one comes first."""
        return [Clip(row["goal"], row["video"], row["starts"], row["ends"], json.loads(row["chapters"])) for row in self.db.execute(
            "select * from clips where concept = ? and language = ? order by place", (concept, language))]


class SavedAnswers:
    """Remembers what YouTube told us, so asking the same thing again costs nothing."""

    def __init__(self, db, clock=utc_now):
        self.db = db
        self.clock = clock

    def get(self, question):
        """The saved answer, or None if we have never asked."""
        row = self.db.execute("select answer from saved_answers where question = ?", (question,)).fetchone()
        return json.loads(row["answer"]) if row else None

    def put(self, answers):
        """Save answers, as {question: answer}."""
        now = self.clock().isoformat()
        with self.db:
            self.db.executemany("insert or replace into saved_answers values (?, ?, ?)", [
                (question, json.dumps(answer, ensure_ascii=False), now) for question, answer in answers.items()])
