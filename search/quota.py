"""Counts our calls to YouTube, so we never run out by surprise.

YouTube gives us a free allowance every day, in two separate purses:

  search   100 searches
  other    10,000 units for everything else. Each call we make costs 1 unit, and one call can cover 50 videos

So searching is precious and everything else is nearly free. Both purses refill when a new day starts in California.

The counter only sees calls from this folder. If another program uses the same key, YouTube says no earlier than we expect, and then
we stop as well. Google's own page shows the true total: console.cloud.google.com -> IAM & Admin -> Quotas.
"""

from datetime import datetime, timedelta, timezone

from store import utc_now

DAILY_ALLOWANCE = {"search": 100, "other": 10_000}
NEW_DAY = "at midnight in California. In India that is 1:30 pm, or 12:30 pm from mid-March to early November"


class QuotaError(Exception):
    """Today's allowance is used up."""


class Quota:
    def __init__(self, db, clock=utc_now):
        self.db = db
        self.clock = clock

    def spend(self, purse, what):
        """Take 1 from a purse, or stop with a QuotaError if it is empty.

        We write it down before the call goes out. If the program crashes half way, we have counted too much, never too little.
        Failed calls cost quota too.
        """
        now = self.clock()
        day = pacific_day(now)
        with self.db:
            spent = self.db.execute(
                "insert into quota_log select ?, ?, ?, ? where "
                "(select count(*) from quota_log where day = ? and purse = ?) < ?",
                (day, purse, what, now.isoformat(), day, purse, DAILY_ALLOWANCE[purse]),
            )
            if spent.rowcount == 0:
                raise QuotaError(f"Today's {DAILY_ALLOWANCE[purse]} YouTube calls for '{purse}' are used up. There are new ones {NEW_DAY}.")

    def used_today(self, purse):
        return self.db.execute("select count(*) from quota_log where day = ? and purse = ?",
                               (pacific_day(self.clock()), purse)).fetchone()[0]


def pacific_day(now):
    """The date in California at this moment, like "2026-12-22".

    California is 8 hours behind UTC in winter and 7 in summer. Summer time runs from the second Sunday of March to the first
    Sunday of November, changing at 2 am local time. Python on Windows has no table of time zones, so we work it out here.
    """
    summer_starts = _nth_sunday(now.year, month=3, n=2) + timedelta(hours=10)  # 2 am = 10:00 UTC
    summer_ends = _nth_sunday(now.year, month=11, n=1) + timedelta(hours=9)    # 2 am = 09:00 UTC
    hours_behind = 7 if summer_starts <= now < summer_ends else 8
    return (now - timedelta(hours=hours_behind)).date().isoformat()


def next_reset(now=None):
    """The next midnight in California, in UTC."""
    now = now or utc_now()
    tomorrow = datetime.fromisoformat(pacific_day(now)).replace(tzinfo=timezone.utc) + timedelta(days=1)
    summer_midnight = tomorrow + timedelta(hours=7)
    return summer_midnight if pacific_day(summer_midnight) == tomorrow.date().isoformat() else summer_midnight + timedelta(hours=1)


def _nth_sunday(year, month, n):
    first = datetime(year, month, 1, tzinfo=timezone.utc)
    days_to_sunday = (6 - first.weekday()) % 7  # Monday is 0, Sunday is 6
    return first + timedelta(days=days_to_sunday + 7 * (n - 1))
