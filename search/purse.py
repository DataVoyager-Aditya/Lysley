"""Counts what we spend at Sarvam, in rupees, so that a mistake in our code can never use up all our credits.

One credit is one rupee. We write every cost down in our library, so the count goes on over many runs. When the limit is
reached, everything stops. The limit is 500 rupees, or the number after SARVAM_BUDGET= in search/.env. The rest stays for the
people who try the app.

These are the public prices of December 2026. Sarvam's own page shows the true sum: indus.sarvam.ai.
"""

from store import utc_now

BUDGET = 500  # rupees

READING_AND_WRITING = {"sarvam-105b": (10, 25), "glm5.3-flash": (13.5, 45)}  # rupees for a million tokens. A token is a piece of a word
DECIDING = 4             # rupees for a million tokens that Prism reads. Its answers are free
LISTENING = 0.49         # rupees for a minute of sound


class PurseEmpty(Exception):
    """We have reached our own limit."""


class Purse:
    def __init__(self, db, limit=BUDGET, clock=utc_now):
        self.db = db
        self.limit = limit
        self.clock = clock

    def check(self, coming=0):
        """Stop if something that costs this much is too much."""
        if self.spent() + coming >= self.limit:
            raise PurseEmpty(f"We have spent {self.spent():.2f} rupees, and our own limit is {self.limit:g}. "
                             "To raise it, change SARVAM_BUDGET in search/.env.")

    def pay(self, product, rupees):
        with self.db:
            self.db.execute("insert into spending values (?, ?, ?)", (product, rupees, self.clock().isoformat()))

    def spent(self):
        return self.db.execute("select total(rupees) from spending").fetchone()[0]

    def by_product(self):
        """What went where, the biggest sum first."""
        return [tuple(row) for row in self.db.execute(
            "select product, total(rupees) from spending group by product order by total(rupees) desc")]


def limit_from(text):
    """The limit somebody wrote into .env, or our own one if that isn't a number."""
    try:
        limit = float(text or BUDGET)
    except ValueError:
        return BUDGET
    return limit if 0 <= limit < float("inf") else BUDGET
