"""The AI's memory: what it has found out so far. It is kept for good in memory.db, next to this file.

  concepts          everything that somebody wanted to learn so far
  thoughts          what the AI worked out by itself, such as the words people use for a concept
  teachers          every teacher that somebody on the web recommends
  recommendations   who recommends them, on which page, and why
  scouted           for which subjects the AI has looked on the web, and when
  pages_read        which pages it has read, so that a search that was cut short goes on where it stopped
  threads           what people say about a teacher on Reddit, Hacker News and Stack Exchange: the link and the AI's
                    verdict, never what people wrote (opinions.py)
  threads_looked    for which teachers we have looked for threads, and when
  threads_removed   threads that must never come back, and places that are switched off, such as "reddit"

To see which teachers it knows, and why:

    python search/memory.py

Everything in here comes from the AI and from web pages, never from YouTube's API. What YouTube
tells us has to be deleted after 30 days, so it lives in another file, in the folder data (store.py).

Only people who used the lessons have a vote: learners who learned with them, and teachers who teach
with them. Every website has one vote, however often it recommends somebody. So a teacher comes out on
top when many people who have nothing to do with each other say that the lessons helped. Reviews and
lists have no vote, because most of them only pass on names that are famous already. They decide when
votes are equal. If those are equal too, the threads decide: those with praise minus those with a warning.
"""

import hashlib
import json
import sqlite3
import sys
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from store import utc_now
from words import plain, printable

MEMORY = Path(__file__).resolve().parent / "memory.db"

# Who can recommend a teacher. "self" is the teacher's own page. We write that down, but it never counts.
VOTERS = ("learner", "teacher")
KINDS = (*VOTERS, "reviewer", "list", "self")

# On these sites everybody has pages of their own, so the name after the "/" says whose page it is.
SHARED_SITES = ("github.com", "gist.github.com", "sites.google.com/view", "sites.google.com/site")

TABLES = """
create table if not exists concepts (
  id        text primary key,           -- calculus/chain_rule
  name      text not null,              -- The chain rule
  subject   text not null               -- Calculus
);

create table if not exists thoughts (
  about     text primary key,           -- such as: words for calculus/chain_rule in en
  answer    text not null,              -- what the AI handed in, as JSON
  model     text not null,              -- which AI it was
  made_at   text not null
);

create table if not exists teachers (
  id        integer primary key,
  name      text not null,              -- the name of the YouTube channel
  short     text not null unique,       -- the same in small letters, without spaces, to compare names
  link      text not null               -- the address of the channel, or empty if no page gave it
);

create table if not exists recommendations (
  teacher   integer not null references teachers (id),
  subject   text not null,              -- Calculus
  language  text not null,              -- en
  who       text not null,              -- learner, teacher, reviewer, list or self
  why       text not null,              -- the reason, in the AI's own words
  page      text not null,              -- where our own code found the recommendation
  site      text not null,              -- whose page it is. Each one has one vote at most
  words     text not null,              -- a fingerprint of the words on the page
  found_at  text not null,
  unique (teacher, subject, language, page),
  unique (teacher, subject, language, words)   -- the same text on two sites counts once
);

create table if not exists scouted (
  subject   text not null,
  language  text not null,
  looked_at text not null,
  primary key (subject, language)
);

create table if not exists pages_read (
  subject   text not null,
  language  text not null,
  page      text not null,
  read_at   text not null,
  primary key (subject, language, page)
);

create table if not exists threads (
  teacher   integer not null references teachers (id),
  subject   text not null,
  language  text not null,
  position  integer not null,           -- 0 is the best one
  site      text not null,              -- reddit, hackernews or stackexchange
  page      text not null,              -- the address of the thread. We keep nothing that people wrote there
  verdict   text not null,              -- praise, warning or neither, as the AI sees it
  sure      integer not null,           -- 1 if the AI was sure. Otherwise the verdict doesn't count
  layer     text not null,              -- how we found it, so that we can throw out one way at a time
  primary key (teacher, subject, language, page)
);

create table if not exists threads_looked (
  teacher   integer not null references teachers (id),
  subject   text not null,
  language  text not null,
  looked_at text not null,
  primary key (teacher, subject, language)
);

create table if not exists threads_removed (
  page      text primary key
);
"""

THREADS_WE_SHOW = 3  # for each teacher
VERDICTS = ("praise", "warning", "neither")


@dataclass
class Teacher:
    name: str
    link: str
    votes: int       # websites of people who learned or teach with the lessons
    others: int      # other websites that recommend them, such as reviews and lists
    reasons: list    # (who, why, page) for each recommendation
    threads: list = field(default_factory=list)  # (verdict, page) for each thread. Unsure verdicts are "neither"

    def threads_with(self, verdict):
        return sum(one == verdict for one, _ in self.threads)

    def nudge(self):
        """What the threads add, if two teachers are level in everything else."""
        return self.threads_with("praise") - self.threads_with("warning")


def open_memory(path=MEMORY):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("pragma foreign_keys = on")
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
        known = self.db.execute("select subject from recommendations union select subject from concepts").fetchall()
        # "Machine Learning" is the "Machine learning" that we have teachers for
        subject = next((one["subject"] for one in known if short(one["subject"]) == short(subject)), subject)
        with self.db:
            self.db.execute("insert or ignore into concepts values (?, ?, ?)", (concept_id, name, subject))
        return tuple(self.db.execute("select name, subject from concepts where id = ?", (concept_id,)).fetchone())

    def concepts(self):
        return [tuple(row) for row in self.db.execute("select name, subject from concepts order by id")]

    def recommend(self, subject, language, name, link, who, why, words, page):
        """Write down one recommendation. Says if it was new."""
        site = whose(page)
        if short(name) in short(site):  # voraclasses.com only has nice words about Vora Classes, whoever wrote them
            who = "self"
        with self.db:
            self.db.execute("insert or ignore into teachers (name, short, link) values (?, ?, '')", (name, short(name)))
            teacher = self.db.execute("select id, link from teachers where short = ?", (short(name),)).fetchone()
            if link and not teacher["link"]:
                self.db.execute("update teachers set link = ? where id = ?", (link, teacher["id"]))
            return self.db.execute(
                "insert or ignore into recommendations values (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (teacher["id"], subject, language, who, why, page, site, fingerprint(words), self._now()),
            ).rowcount == 1

    def teachers(self, subject, language):
        """The teachers people recommend for a subject, the one with the most votes first."""
        rows = {}
        for row in self.db.execute(
                "select name, link, who, why, page, site from recommendations join teachers on teachers.id = teacher "
                "where subject = ? and language = ? and who != 'self' order by found_at, page",
                (subject, language)):
            rows.setdefault(row["name"], []).append(row)
        found = []
        for name, said in rows.items():
            votes = {row["site"] for row in said if row["who"] in VOTERS}
            others = {row["site"] for row in said} - votes
            said.sort(key=lambda row: KINDS.index(row["who"]))  # the most important reasons first
            found.append(Teacher(name, said[0]["link"], len(votes), len(others),
                                 [(row["who"], row["why"], row["page"]) for row in said],
                                 self._threads(name, subject, language)))
        return sorted(found, key=lambda teacher: (-teacher.votes, -teacher.others, -teacher.nudge(), teacher.name))

    def _threads(self, name, subject, language):
        return [(row["verdict"] if row["sure"] else "neither", row["page"]) for row in self.db.execute(
            "select page, verdict, sure from threads join teachers on teachers.id = teacher "
            "where short = ? and subject = ? and language = ? order by position limit ?",
            (short(name), subject, language, THREADS_WE_SHOW))]

    def note_threads(self, name, subject, language, verdicts, layer="search result"):
        """Write down the threads about a teacher, instead of the old ones: {page: (site, verdict, sure)}."""
        teacher = self.db.execute("select id from teachers where short = ?", (short(name),)).fetchone()["id"]
        with self.db:
            self.db.execute("delete from threads where teacher = ? and subject = ? and language = ?",
                            (teacher, subject, language))
            removed = self.removed_threads()  # only now. From the "delete" on, no other command can change it any more
            self.db.executemany("insert into threads values (?, ?, ?, ?, ?, ?, ?, ?, ?)", [
                (teacher, subject, language, position, site, page, verdict, sure, layer)
                for position, (page, (site, verdict, sure)) in enumerate(verdicts.items())
                if page not in removed and site not in removed])  # somebody may have taken it out while the AI was reading
            self.db.execute("insert or replace into threads_looked values (?, ?, ?, ?)",
                            (teacher, subject, language, self._now()))

    def removed_threads(self):
        """Threads that must not come back, and the names of the places that are switched off."""
        return {row["page"] for row in self.db.execute("select page from threads_removed")}

    def looked_for_threads(self, name, subject, language):
        """When we last looked for threads about a teacher, or None."""
        row = self.db.execute("select looked_at from threads_looked join teachers on teachers.id = teacher "
                              "where short = ? and subject = ? and language = ?", (short(name), subject, language)).fetchone()
        return row["looked_at"] if row else None

    def remove_thread(self, page):
        """Take out one thread for good. Says for how many teachers we had it."""
        with self.db:
            self.db.execute("insert or ignore into threads_removed values (?)", (page,))
            return self.db.execute("delete from threads where page = ?", (page,)).rowcount

    def switch_off(self, site):
        """Take out all threads of a site and look for no new ones. Says how many there were."""
        with self.db:
            self.db.execute("insert or ignore into threads_removed values (?)", (site,))
            return self.db.execute("delete from threads where site = ?", (site,)).rowcount

    def switch_on(self, site):
        with self.db:
            self.db.execute("delete from threads_removed where page = ?", (site,))
            self.db.execute("delete from threads_looked")  # so that the next run looks at once, and not in 30 days

    def known_teachers(self, subject):
        """Everybody we have heard of for a subject, so that the AI writes their names the same way."""
        return [row["name"] for row in self.db.execute(
            "select distinct name from recommendations join teachers on teachers.id = teacher "
            "where subject = ? order by name", (subject,))]

    def scouted(self, subject, language):
        """When we last looked on the web for teachers of a subject, or None."""
        row = self.db.execute("select looked_at from scouted where subject = ? and language = ?",
                              (subject, language)).fetchone()
        return row["looked_at"] if row else None

    def pages_read(self, subject, language, since):
        """The pages we have read for a subject since then. None means: ever."""
        return [row["page"] for row in self.db.execute(
            "select page from pages_read where subject = ? and language = ? and read_at > ?",
            (subject, language, since or ""))]

    def note_read(self, subject, language, pages):
        with self.db:
            self.db.executemany("insert or replace into pages_read values (?, ?, ?, ?)",
                                [(subject, language, page, self._now()) for page in pages])

    def note_scouted(self, subject, language):
        with self.db:
            self.db.execute("insert or replace into scouted values (?, ?, ?)", (subject, language, self._now()))

    def _now(self):
        return self.clock().isoformat()


def short(name):
    """To compare names: "Black Pen Red Pen" and "blackpenredpen" are the same teacher."""
    return plain(name).replace(" ", "")


def fingerprint(text):
    """A short code made from a text. The same text gives the same code, but nobody can turn the code back into the text.

    So we notice when we meet a text again, without keeping what other people wrote.
    """
    return hashlib.sha256(plain(text).encode()).hexdigest()[:16]


def whose(page):
    """Whose page it is: the name of the site, and on a shared site also the name of the writer."""
    parts = urlsplit(page)
    site = (parts.hostname or "").removeprefix("www.")
    path = [part for part in parts.path.split("/") if part]
    for shared in SHARED_SITES:
        start = shared.split("/")
        if [site, *path][:len(start)] == start:
            return "/".join([site, *path][:len(start) + 1])
    return site


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with closing(open_memory()) as db:
        memory = Memory(db)
        for subject, language in db.execute("select distinct subject, language from recommendations order by 1, 2").fetchall():
            print(f"\n{subject} ({language})")
            for teacher in memory.teachers(subject, language):
                print(f"\n  {printable(teacher.name, 80)}. Votes: {teacher.votes}. Other websites: {teacher.others}")
                for who, why, page in teacher.reasons:
                    print(f"    {who}: {printable(why, 200) or 'gives no reason'}\n      {printable(page, 200)}")
                for verdict, page in teacher.threads:
                    print(f"    people say, {verdict}:\n      {printable(page, 200)}")


if __name__ == "__main__":
    main()
