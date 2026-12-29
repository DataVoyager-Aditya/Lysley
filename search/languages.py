"""The languages a learner can choose, and what each service calls them."""

from words import plain

# Our short code: (the name in English, the name in the language itself, Sarvam's code)
LANGUAGES = {
    "en": ("English", "English", "en-IN"),
    "hi": ("Hindi", "हिन्दी", "hi-IN"),
    "bn": ("Bengali", "বাংলা", "bn-IN"),
    "gu": ("Gujarati", "ગુજરાતી", "gu-IN"),
    "kn": ("Kannada", "ಕನ್ನಡ", "kn-IN"),
    "ml": ("Malayalam", "മലയാളം", "ml-IN"),
    "mr": ("Marathi", "मराठी", "mr-IN"),
    "od": ("Odia", "ଓଡ଼ିଆ", "od-IN"),
    "pa": ("Punjabi", "ਪੰਜਾਬੀ", "pa-IN"),
    "ta": ("Tamil", "தமிழ்", "ta-IN"),
    "te": ("Telugu", "తెలుగు", "te-IN"),
}


# Other names that people write into titles, and languages that we don't offer but have to tell apart from ours.
OTHER_NAMES = {"हिंदी": "hi", "bangla": "bn", "oriya": "od", "urdu": "ur", "nepali": "ne", "sanskrit": "sa", "sinhala": "si", "bhojpuri": "bho",
               "assamese": "as",
               # Hindi in English letters, as in "machine me dhaga kaise dale". We only take words that mean nothing in English and are no name
               **dict.fromkeys(("kaise", "kese", "karne", "tarika", "tariqa", "hain", "kya"), "hi")}

# The letters in which each language is written. English has none here, because its letters are in titles of every language.
ALPHABETS = {"hi": "DEVANAGARI", "bn": "BENGALI", "gu": "GUJARATI", "kn": "KANNADA", "ml": "MALAYALAM", "mr": "DEVANAGARI",
             "ne": "DEVANAGARI", "sa": "DEVANAGARI", "od": "ORIYA", "pa": "GURMUKHI", "ta": "TAMIL", "te": "TELUGU"}


def languages_named(text):
    """The languages that a text names, such as {"hi"} for "Python loops in Hindi". Not only those that we offer."""
    words = plain(text).split()
    ours = {name: code for code, (english, own, _) in LANGUAGES.items() for name in (english, own)}
    # "In Marathi" is one word in Marathi and begins with the name. But "Bangladesh" isn't "Bangla"
    return ({code for name, code in ours.items() if any(word.startswith(plain(name)) for word in words)}
            | {code for name, code in OTHER_NAMES.items() if plain(name) in words})


def name_of(language):
    """In English, because our questions to the AI are in English."""
    return LANGUAGES[language][0]


def language_of(code):
    """Our short code for one of Sarvam's, such as "hi" for "hi-IN". Sarvam knows more languages than we offer."""
    return code.split("-")[0].lower()


def code_of(language):
    return LANGUAGES[language][2]


def youtubes_code(language):
    """YouTube calls every language as we do, only Odia is "or" there."""
    return "or" if language == "od" else language


def from_youtube(code):
    """Our short code for one of YouTube's, such as "hi" for "hi-IN". "zxx" means that nobody speaks, so everybody can watch it."""
    short = language_of(code)
    return {"or": "od", "zxx": ""}.get(short, short)
