"""The three finders. Each one looks for videos in a different place.

  trusted   the teachers that people on the web recommend most: one search inside each one's channel
  courses   whole courses that somebody recorded and put in a playlist. This is how we meet good
            teachers nobody has written about. The same playlists serve every concept of a subject
  search    YouTube's search, asked from several angles

Every finder hands over "lines": one list of videos per teacher, per course or per search, each in
the order it came in. No finder gives a video points. Which finder is best is something we learn
in the next step, when the AI watches what they found.

"yield" gives lines to the caller one at a time. If YouTube stops answering half way, we keep
every line we already have.
"""

from itertools import zip_longest

from filters import must_ask
from memory import short
from words import mentions_any, plain
from youtube import YouTubeRefusal

MOST_TEACHERS = 10    # each one costs one of our 100 searches a day
BIGGEST_COURSE = 600  # videos. A bigger playlist is a pile of videos, not a course


def trusted(youtube, concept, note):
    searched, ask_first, not_found = set(), [], []
    for teacher in concept.teachers:
        if len(searched) == MOST_TEACHERS:
            break
        if must_ask(teacher.name):
            ask_first.append(teacher.name)
            continue
        channel = _channel_of(youtube, teacher)
        if channel is None:
            not_found.append(teacher.name)
            continue
        searched.add(channel["id"])  # it stays one channel if the web knows this teacher under two names
        try:
            line = youtube.search(concept.names[0], concept.language, channel_id=channel["id"])
        except YouTubeRefusal as problem:
            note(f"YouTube won't search inside {teacher.name}'s channel. {problem}")
            continue
        yield line
    if ask_first:
        note(f"Recommended, but we have to ask them first: {', '.join(ask_first)}")
    if not_found:
        note(f"Recommended, but we found no YouTube channel with their name: {', '.join(not_found)}")


def courses(youtube, concept, note):
    found = [youtube.search_playlists(words, concept.language) for words in concept.course_searches]
    skipped = 0
    for playlist_id in take_turns(found):
        lessons = _course(youtube, playlist_id)
        if lessons is None:
            skipped += 1
            continue
        yield [lesson["video_id"] for lesson in lessons if mentions_any(lesson["title"], concept.names)]
    if skipped:
        note(f"Playlists skipped because they are gone or hold more than {BIGGEST_COURSE} videos: {skipped}")


def search(youtube, concept, note):
    for one in concept.searches:
        yield youtube.search(one.words, concept.language, one.length)


FINDERS = {"trusted": trusted, "courses": courses, "search": search}


def take_turns(lines):
    """Merge lines fairly: everyone's first, then everyone's second, and so on. Repeats go in once."""
    merged = []
    for one_round in zip_longest(*lines):
        for one in one_round:  # None if that line has run out
            if one and one not in merged:
                merged.append(one)
    return merged


def _channel_of(youtube, teacher):
    """The teacher's channel, as {"id", "name"}, or None.

    Web pages often give only a name, or an old address. So we try the address, then a guess, then YouTube's search.
    Whatever we find must have the teacher's name. Otherwise a wrong address would lead us to a stranger.
    """
    guess = "@" + short(teacher.name)
    for address in (teacher.link, guess):
        channel = youtube.find_channel(address)
        if channel and _same_name(channel["name"], teacher.name):
            return channel
    found = [channel for channel in youtube.search_channels(teacher.name) if _same_name(channel["name"], teacher.name)]
    found.sort(key=lambda channel: short(channel["name"]) != short(teacher.name))  # exactly the same name goes first
    return found[0] if found else None


def _same_name(channel, teacher):
    """True if a channel's name fits the name that the web uses for a teacher:

    "Black Pen Red Pen" and "blackpenredpen", "Trefor Bazett" and "Dr. Trefor Bazett", "StatQuest with Josh
    Starmer" and "StatQuest". But a channel called "Professor" is not "Professor Leonard".
    """
    if short(channel) == short(teacher):
        return bool(short(channel))
    channel, teacher = plain(channel).split(), plain(teacher).split()
    fewer, more = sorted((channel, teacher), key=len)
    return set(fewer) <= set(more) and (len(fewer) > 1 or teacher == channel[:1])


def _course(youtube, playlist_id):
    """Every video in a playlist, in the teacher's order. None if it is gone or too big."""
    page = youtube.playlist_page(playlist_id)
    if page is None or page["size"] > BIGGEST_COURSE:
        return None
    videos = []
    while page:
        videos += page["videos"]
        page = youtube.playlist_page(playlist_id, page["next_page"]) if page["next_page"] else None
    return videos
