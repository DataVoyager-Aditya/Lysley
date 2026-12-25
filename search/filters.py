"""Yes/no checks. A video that fails one can't be used, however well it teaches.

Nothing here gives a video points. Each check answers one question and says why in plain words.
"""

import re

from words import alphabets, mentions_any, plain

# These teachers say that their videos may not be part of something people pay for. Watching will be
# free on Lysley, but the notes and practice around it won't be, so we have to ask them first. Once
# one of them agrees, take the name off this list. It counts for every channel with that name in it.
# NPTEL also has channels with names like "IIT Kanpur July 2018".
ASK_FIRST = ["Khan Academy", "MIT OpenCourseWare", "NPTEL", "July 2018"]

# Owners often don't tell YouTube which language they speak, but their titles give it away.
# Greek letters are fine in any language, because maths uses them. "English medium" means that the
# school book is in English. Those teachers mostly speak Hindi mixed with English.
ALPHABETS = {"en": {"LATIN", "GREEK"}, "hi": {"LATIN", "GREEK", "DEVANAGARI"}}
LANGUAGE_NAMES = {
    "en": ["english"],
    "hi": ["hindi", "hinglish", "english medium", "हिंदी", "हिन्दी"],
    "other": ["tamil", "telugu", "kannada", "malayalam", "marathi", "gujarati", "punjabi", "bengali",
              "bangla", "odia", "assamese", "urdu", "nepali", "sinhala", "arabic", "spanish",
              "french", "german", "portuguese", "indonesian", "filipino", "tagalog"],
}

# Classes and exams of a school. A video with one of them in its title is made for pupils. It waits for the app for under-18s,
# because the first app is for adults and has to look like it ("Two doors" in DESIGN.md). If a video for adults has to wait as well,
# that costs us one video. So "12th" alone is enough, but not in "12th century". कक्षा alone isn't, it can be the orbit of a satellite.
_SUBJECT = r"(?:maths?|physics|phy|chem|bio|science|cbse|गणित|विज्ञान)"
_FROM_FIVE = "पांच|पाँच|छह|सात|आठ|नौ|दस|ग्यारह|बारह"
_FROM_FIFTH = "पांचवीं?|पाँचवीं?|छठी|छठवीं?|सातवीं?|आठवीं?|नौवीं?|नवीं"
FOR_SCHOOL = re.compile(rf"""(?<![^ ])(?:
    # a class with its number: class 12, class xii, class12maths, cbseclass12, year 12, 5th grade, 12th maths, 12th
    (?:cbse)?(?:class|std|standard|grade|कक्षा|क्लास)[ ]?(?:1[0-2]|[1-9]|xi{{0,2}}|ix|vi{{0,3}})(?:[ ]?(?:th|वीं|वी))?(?:{_SUBJECT}[^ ]*)?
  | class[ ](?:six|seven|eight|nine|ten|eleven|twelve)(?:th)? | (?:कक्षा|क्लास)[ ](?:{_FROM_FIVE})
  | (?:1[0-2]|[6-9])th(?:{_SUBJECT}[^ ]*|class|board)?(?![ ](?:amendment|century|derivative|roots?|symphony|order|term|edition|day))
  | (?:1[0-2]|[6-9]|xii?)[ ]class | xii?[ ](?:maths?|physics|chemistry|biology)
  | (?:1st|2nd|3rd|[45]th|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth)[ ]grade(?:rs?)?
  | year[ ](?:[7-9]|1[0-3]) | year[ ][1-6][ ](?:maths?|english|science|sats?|spelling) | ks[1-4] | key[ ]stage[ ][1-4] | 11[ ]plus
    # the same in Hindi. 12वीं शताब्दी is the 12th century
  | (?:1[0-2]|[6-9])[ ]?(?:वीं|वी)(?![ ](?:सदी|शताब्दी)) | (?:दसवीं?|ग्यारहवीं?|ग्यारवीं|बारहवीं?)(?![ ](?:सदी|शताब्दी))
  | (?:5वीं|{_FROM_FIFTH})[ ](?:कक्षा|क्लास)
    # schools, their boards and their exams
  | (?:high|middle|elementary|primary)[ ]?school | homeschool[^ ]* | kindergarten | plus[ ](?:one|two) | matric
  | (?:cbse|icse|ncert|bseb|rbse)[^ ]* | (?:up|mp|ap|bihar|maharashtra|rajasthan|gujarat|kerala|telangana|cbse|state)[ ]board
  | board[ ]?exams? | boards[ ]20\d\d | (?:यूपी|एमपी|बिहार|राजस्थान)[ ]बोर्ड | बोर्ड[ ]परीक्षा | सीबीएसई | एनसीईआरटी | मैट्रिक
  | neet(?:\d+|ug|{_SUBJECT}[^ ]*)? | (?:iit)?jee(?:\d+|mains?\d*|adv[^ ]*|{_SUBJECT}[^ ]*)? | जेईई | नीट | eamcet | wbjee | mht[ ]?cet | kcet | cuet | hsc | sslc
  | i?gcse | bitesize | (?:as?|o)[ ]levels?(?![ ](?:curve|set|surface)) | psat | sat[ ](?:maths?|reading|writing|prep) | digital[ ]sat | act[ ]maths?
  | ap[ ](?:calc|physics|chem|bio|stat|computer|psych|human|world|us[ ]|environ|macro|micro|lang|lit)[^ ]* | ib[ ](?:math|physics|chem|bio|econ|psych)[^ ]*
)(?![^ ])""", re.VERBOSE)
HINDI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def for_school(title):
    return bool(FOR_SCHOOL.search(plain(title).translate(HINDI_DIGITS)))


def why_not(facts, concept):
    """The first reason this video can't be used, or None if it can. The facts are from youtube.py."""
    if facts is None:
        return "it was deleted or made private"
    if not facts["public"]:
        return "it is not public"
    if not facts["embeddable"]:
        return "its owner doesn't allow embedding"
    if not facts["plays_here"]:
        return "it is blocked in India"
    if facts["live"]:
        return "it is a live stream"
    if facts["age_restricted"]:
        return "it is for adults only"
    if facts["made_for_kids"]:
        return "it is marked as made for kids"
    if not mentions_any(facts["title"], concept.names):
        return "its title doesn't name the concept"
    if mentions_any(facts["title"], concept.not_about):
        return "its title is about something else"
    if _speaks_another_language(facts, concept.language):
        return "it is in another language"
    if must_ask(facts["channel"]):
        return "we have to ask its teacher first"
    return None


def must_ask(channel):
    # Without spaces, because Khan Academy also has a channel called "khanacademymedicine".
    return any(plain(name).replace(" ", "") in plain(channel).replace(" ", "") for name in ASK_FIRST)


def _speaks_another_language(facts, language):
    if facts["language"]:  # the owner told YouTube
        return facts["language"] != language
    others = [word for name, words in LANGUAGE_NAMES.items() if name != language for word in words]
    says_other = mentions_any(facts["title"], others)
    says_ours = mentions_any(facts["title"], LANGUAGE_NAMES[language])
    strange_letters = alphabets(facts["title"]) - ALPHABETS[language]
    return bool(strange_letters) or (says_other and not says_ours)
