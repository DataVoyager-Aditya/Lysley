"""The AI's memory: what it has found out so far. It is kept in memory.db, next to this file.

  concepts    everything that somebody wanted to learn so far
  thoughts    what the AI worked out by itself, such as the goals of a concept and their cards

So the AI does nothing twice. That saves time and credits, and a run that was cut short goes on where it stopped.
"""

import hashlib
import json
import os
import sqlite3
from pathlib import Path

from settings import DATA_DIR
from store import Shared, utc_now
from words import plain

MEMORY = (DATA_DIR if os.environ.get("LYSLEY_DATA_DIR") else Path(__file__).resolve().parent) / "memory.db"

TABLES = """
create table if not exists concepts (
  id        text primary key,           -- python_programming/for_loops
  name      text not null,              -- For loops
  subject   text not null               -- Python programming
);

create table if not exists thoughts (
  about     text primary key,           -- such as: goals of python_programming/for_loops
  answer    text not null,              -- what the AI handed in, as JSON
  model     text not null,              -- which AI it was
  made_at   text not null
);
"""


def open_memory(path=MEMORY):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = Shared(path)
    db.row_factory = sqlite3.Row
    db.executescript(TABLES)
    return db


class Memory:
    def __init__(self, db, clock=utc_now):
        self.db = db
        self.clock = clock

    def recall(self, about):
        """What the AI worked out about something, or None if it never has."""
        row = self.db.execute("select answer from thoughts where about = ?", (about,)).fetchone()
        return json.loads(row["answer"]) if row else None

    def remember(self, about, answer, model):
        with self.db:
            self.db.execute("insert or replace into thoughts values (?, ?, ?, ?)",
                            (about, json.dumps(answer, ensure_ascii=False), model, self._now()))

    def forget(self, about):
        with self.db:
            self.db.execute("delete from thoughts where about = ?", (about,))

    def concept(self, concept_id, name, subject):
        """The name and subject of a concept, as we wrote them the first time."""
        known = self.db.execute("select distinct subject from concepts").fetchall()
        # "Machine Learning" is the "Machine learning" that we know already
        subject = next((one["subject"] for one in known if short(one["subject"]) == short(subject)), subject)
        with self.db:
            self.db.execute("insert or ignore into concepts values (?, ?, ?)", (concept_id, name, subject))
        return tuple(self.db.execute("select name, subject from concepts where id = ?", (concept_id,)).fetchone())

    def concepts(self):
        return [tuple(row) for row in self.db.execute("select name, subject from concepts order by id")]

    def _now(self):
        return self.clock().isoformat()


def short(name):
    """To compare names: "Machine Learning" and "machine-learning" are the same subject."""
    return plain(name).replace(" ", "")


def fingerprint(text):
    """A short code made from a text. The same text gives the same code, but nobody can turn the code back into the text.

    So we notice when we meet a text again, without keeping what other people wrote.
    """
    return hashlib.sha256(plain(text).encode()).hexdigest()[:16]
