"""Our local database: one file, data/library.db.

SQLite is a small database that comes with Python. There is no server and nothing to install; the
whole database is one file. It speaks SQL, the same language as Supabase, so these tables can
move to Supabase once the server exists.

Two kinds of data live here, on two separate shelves:

  BORROWED   saved_answers   What YouTube told us. YouTube lets us keep it for 30 days at most.
             candidates      The queues of videos worth watching. They are built from the answers, so
                             the same limit counts. Building them again takes one command.
             watched         Which videos the AI has watched for a concept, and why it chose them.
             clips           Which minutes teach which goal, and what is said and shown there. We ask
                             YouTube if we may keep that. Until it says yes, it counts as borrowed.
  OURS       quota_log       How much of the daily YouTube allowance we have used.
             watch_log       How many seconds of video Gemini has watched each day.
             turns           When each concept last had its turn, and if anything was missing then.
             watch_turns     The same for watching.

What the AI finds out by itself is ours too. It lives in a file of its own, because we keep that
for good (memory.py).

The rule behind the whole search: a number that ranks videos may only be made from what is OURS.
YouTube's rules forbid making scores out of theirs (Developer Policies, III.E.4.h).
"""

import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

DATABASE = Path(__file__).resolve().parent / "data" / "library.db"

# We may keep YouTube's data for 30 days. A queue can be built from an answer that is already 10 days
# old, and then stays for another 10. Old data is only deleted when the program runs, so that leaves
# more than a week to spare. The same goes for clips: before the AI watches a video, we look up its
# facts, and what YouTube told us about them is never older than 10 days (watch.py).
DAYS_WE_KEEP_BORROWED_DATA = 10

TABLES = """
create table if not exists saved_answers (
  question  text primary key,           -- what we asked YouTube
  answer    text not null,              -- what it said, as JSON
  saved_at  text not null
);

create table if not exists quota_log (
  day       text not null,              -- the date in California
  purse     text not null check (purse in ('search', 'other')),
  what      text not null,              -- which call it was
  spent_at  text not null
);
create index if not exists quota_log_by_day on quota_log (day, purse);

create table if not exists candidates (
  concept   text not null,              -- calculus/chain_rule
  language  text not null,              -- en
  finder    text not null,              -- which finder's queue: trusted, courses or search
  place     integer not null,           -- 1 is the front of that queue
  video_id  text not null,
  found_at  text not null,
  primary key (concept, language, finder, place)
);

create table if not exists watched (
  id        integer primary key,        -- the first one watched has the lowest number
  concept   text not null,              -- calculus/chain_rule
  language  text not null,              -- en
  video_id  text not null,
  channel   text not null,              -- the id of its channel
  finder    text not null,              -- the queue from which the AI took it
  goal      text not null,              -- the goal for which it was chosen. Empty for the first video of each queue
  parts     integer not null,           -- how many parts of it the AI has watched. Long videos have several
  gaps      integer not null,           -- for how many of these Gemini had no answer that we can use
  busy      integer not null,           -- how often nobody answered. The second time, it is the fault of the video
  state     text not null check (state in ('begun', 'done', 'failed')),
  begun_at  text not null,
  unique (concept, language, video_id)
);

create table if not exists clips (
  id        integer primary key,
  concept   text not null,
  language  text not null,
  goal      text not null,
  video_id  text not null,
  starts    integer not null,           -- seconds from the beginning of the video
  ends      integer not null,
  lines     text not null,              -- what is said and shown, line by line, as JSON
  model     text not null,              -- which AI watched it
  state     text not null check (state in ('new', 'good', 'bad')),
  why       text not null,              -- if it is bad: what is wrong with it
  noted_at  text not null
);

create table if not exists watch_log (
  day       text not null,              -- the date in California
  seconds   integer not null,
  spent_at  text not null
);

create table if not exists watch_turns (
  concept   text not null,              -- calculus/chain_rule
  language  text not null,              -- en
  last_turn text not null,              -- when the AI last had enough clips for learners to start, or found no more
  primary key (concept, language)
);

create table if not exists turns (
  concept   text not null,              -- calculus/chain_rule
  language  text not null,              -- en
  last_turn text not null,              -- when we last lined up its videos
  complete  integer not null,           -- 0 if something was cut short, such as the search for teachers
  primary key (concept, language)
);
"""


@dataclass
class Clip:
    """Some minutes of a video that teach one goal."""
    goal: str
    video: str
    starts: int         # seconds from the beginning of the video
    ends: int
    lines: list         # what is said and shown there, as [{"says", "shows"}]
    model: str          # which AI watched it
    id: int = None      # its number in the table
    state: str = "new"  # then "good" or "bad"
    why: str = ""       # if it is bad: what is wrong with it


def utc_now():
    return datetime.now(timezone.utc)


def open_database(path=DATABASE):
    """Open the database, creating it the first time, and clear out old borrowed data."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row             # lets us write row["answer"] instead of row[0]
    db.execute("pragma secure_delete = on")  # deleted data is wiped, not only unlinked
    db.executescript(TABLES)
    forget_old_data(db)
    return db


def forget_old_data(db):
    """Delete everything borrowed that is older than 10 days. Runs each time the database opens."""
    too_old = (utc_now() - timedelta(days=DAYS_WE_KEEP_BORROWED_DATA)).isoformat()
    with db:
        db.execute("delete from saved_answers where saved_at < ?", (too_old,))
        db.execute("delete from candidates where found_at < ?", (too_old,))
        db.execute("delete from watched where begun_at < ?", (too_old,))
        db.execute("delete from clips where noted_at < ?", (too_old,))


def save_queues(db, concept_id, language, queues, clock=utc_now):
    """Replace a concept's queues, given as {finder: [video ids, best place first]}."""
    now = clock().isoformat()
    with db:
        db.execute("delete from candidates where concept = ? and language = ?", (concept_id, language))
        for finder, queue in queues.items():
            for place, video_id in enumerate(queue, start=1):
                db.execute("insert into candidates values (?, ?, ?, ?, ?, ?)",
                           (concept_id, language, finder, place, video_id, now))


def queue_lengths(db, concept_id, language):
    """How long the queues are that we have for a concept, as {finder: number of videos}."""
    rows = db.execute("select finder, count(*) as length from candidates where concept = ? and language = ? group by finder",
                      (concept_id, language))
    return {row["finder"]: row["length"] for row in rows}


def queues(db, concept_id, language):
    """The queues that we have for a concept, as {finder: [video ids, best place first]}."""
    found = {}
    for row in db.execute("select finder, video_id from candidates where concept = ? and language = ? order by place", (concept_id, language)):
        found.setdefault(row["finder"], []).append(row["video_id"])
    return found


def begin_video(db, concept_id, language, video_id, channel, finder, goal):
    """Write down that the AI starts to watch a video, before it does. If the program crashes, the next run goes on with it."""
    with db:
        db.execute("insert into watched (concept, language, video_id, channel, finder, goal, parts, gaps, busy, state, begun_at) "
                   "values (?, ?, ?, ?, ?, ?, 0, 0, 0, 'begun', ?)",
                   (concept_id, language, video_id, channel, finder, goal, utc_now().isoformat()))


def note_part(db, concept_id, language, video_id, parts, clips, gap=False):
    """Save the clips of one more part, together with the number of parts watched. If the program crashes, nothing counts twice."""
    now = utc_now().isoformat()
    with db:
        db.execute("update watched set parts = ?, gaps = gaps + ? where concept = ? and language = ? and video_id = ?",
                   (parts, gap, concept_id, language, video_id))
        db.executemany("insert into clips (concept, language, goal, video_id, starts, ends, lines, model, state, why, noted_at) "
                       "values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       [(concept_id, language, clip.goal, clip.video, clip.starts, clip.ends, json.dumps(clip.lines, ensure_ascii=False),
                         clip.model, clip.state, clip.why, now) for clip in clips])


def note_busy(db, concept_id, language, video_id):
    """Write down that nobody answered when we asked about a video."""
    with db:
        db.execute("update watched set busy = busy + 1 where concept = ? and language = ? and video_id = ?", (concept_id, language, video_id))


def end_video(db, concept_id, language, video_id, state):
    with db:
        db.execute("update watched set state = ? where concept = ? and language = ? and video_id = ?",
                   (state, concept_id, language, video_id))


def watched(db, concept_id, language):
    """The videos that the AI has watched for a concept, the first one in front."""
    return db.execute("select * from watched where concept = ? and language = ? order by id", (concept_id, language)).fetchall()


def clips(db, concept_id, language):
    """All clips that the AI has noted for a concept, in the order in which it found them."""
    return [Clip(row["goal"], row["video_id"], row["starts"], row["ends"], json.loads(row["lines"]), row["model"], row["id"],
                 row["state"], row["why"])
            for row in db.execute("select * from clips where concept = ? and language = ? order by id", (concept_id, language))]


def judge_clip(db, clip):
    """Save what we now know about a clip: its lines, and if it is good or bad."""
    with db:
        db.execute("update clips set lines = ?, state = ?, why = ? where id = ?",
                   (json.dumps(clip.lines, ensure_ascii=False), clip.state, clip.why, clip.id))


def note_turn(db, concept_id, language, complete, when=None):
    """Write down that a concept has its turn, now or at another time."""
    with db:
        db.execute("insert or replace into turns values (?, ?, ?, ?)",
                   (concept_id, language, utc_now().isoformat() if when is None else when, complete))


def last_turn(db, concept_id, language):
    """When a concept last had its turn, and if that run was complete. ("", False) if it never had one."""
    row = db.execute("select last_turn, complete from turns where concept = ? and language = ?", (concept_id, language)).fetchone()
    return (row["last_turn"], bool(row["complete"])) if row else ("", False)


def note_watched(db, concept_id, language, clock=utc_now):
    """Write down that a concept has had its turn at watching."""
    with db:
        db.execute("insert or replace into watch_turns values (?, ?, ?)", (concept_id, language, clock().isoformat()))


def last_watched(db, concept_id, language):
    """When a concept last had its turn at watching. "" if it never had one."""
    row = db.execute("select last_turn from watch_turns where concept = ? and language = ?", (concept_id, language)).fetchone()
    return row["last_turn"] if row else ""


class AlreadyRunning(Exception):
    """The AI is already watching in another window."""


@contextmanager
def only_one_run(folder=DATABASE.parent):
    """Two runs at once would watch the same videos twice, so the second one isn't let in. A crash frees the way again."""
    Path(folder).mkdir(parents=True, exist_ok=True)
    lock = sqlite3.connect(Path(folder) / "watching.lock", timeout=0, isolation_level=None)
    try:
        lock.execute("begin exclusive")  # SQLite lets only one program do this at a time
    except sqlite3.OperationalError:
        lock.close()
        raise AlreadyRunning("The AI is already watching in another window. Wait until it is done, or press Ctrl + C there.") from None
    try:
        yield
    finally:
        lock.close()


class SavedAnswers:
    """Remembers what YouTube told us, so asking the same thing again costs nothing."""

    def __init__(self, db, clock=utc_now):
        self.db = db
        self.clock = clock

    def get(self, question):
        """The saved answer, or None if we have never asked."""
        row = self.db.execute("select answer from saved_answers where question = ?", (question,)).fetchone()
        return json.loads(row["answer"]) if row else None

    def put(self, question, answer):
        self.put_many({question: answer})

    def put_many(self, answers):
        """Save several answers at once, as {question: answer}. Faster than one by one."""
        now = self.clock().isoformat()
        with self.db:
            self.db.executemany("insert or replace into saved_answers values (?, ?, ?)",
                                [(question, json.dumps(answer), now) for question, answer in answers.items()])
