"""Compares and cleans text, in English, Hindi or any other language."""

import re
import unicodedata
from functools import cache


# In these names only the sign tells two things apart: C, C++ and C#, a B tree and a B+ tree, and the search called A*.
SIGNS = ((re.compile(r"\bc\+\+"), "cpp"), (re.compile(r"\b([a-g])[#♯]"), r"\1sharp"), (re.compile("♭"), " flat "),
         (re.compile(r"\bb ?\+[ -]*(?=tree|ट्री)"), "b plus "), (re.compile(r"(?<![\w*])([a-z])\*(?![\w*])"), r"\1 star"))


# In "chain-rule" and "u-substitution" it joins two words. In "x-1", "a-b" and "x-sin x" it is a minus sign.
HYPHEN = re.compile(r"(?:(?<=\w)-(?=[^\W\d_]{2})|(?<=[^\W\d_]{2})-(?=\w))"
                    r"(?!(?:arc)?(?:sin|cos|tan|cot|sec|csc|cosec|ln|log|exp|sqrt)[\W\d]*[^\W\d_]{1,2}\b)", re.IGNORECASE)


def plain(text):
    """Small letters, no punctuation, single spaces: "The Chain-Rule!" becomes "the chain rule"."""
    text = unicodedata.normalize("NFKC", text).casefold().replace("^", "")  # this makes "x2" of "x²", so "x^2" has to become that too
    for sign, word in SIGNS:
        text = sign.sub(word, text)
    return " ".join("".join(map(_letter, text)).split())


def signs(text):
    """The signs in a text: "/+" for "1/(1+x)", "@" for "What does @ mean?". plain() drops them, because titles are easier to compare without."""
    text = "".join("^" + c if unicodedata.decomposition(c).startswith("<super>") else c for c in text)  # "x²" is "x^2"
    text = HYPHEN.sub(" ", unicodedata.normalize("NFKC", text).replace("!=", "≠"))
    return "".join(c for c in text if c in "-*/^%#@&" or unicodedata.category(c) in ("Sm", "Sc", "So"))


def mentions_any(text, names):
    """True if one of the names is in the text: all its words, next to each other.

    Words count from their beginning, so "chain rule" is in "Product and Chain Rules". Only words of one
    or two letters or digits must be the same to the end: "no" is not in "Notes". Three dots allow other
    words in between: "derivative ... composite" is in "Derivatives of a Composite Function".
    """
    text = " " + plain(text)
    return any(_pattern(name).search(text) for name in names)


def alphabets(text):
    """The alphabets a text uses, by their Unicode names: {"LATIN", "DEVANAGARI"}."""
    letters = (c for c in unicodedata.normalize("NFKC", text) if c.isalpha())
    return {unicodedata.name(c, "UNKNOWN").split()[0] for c in letters}


def printable(text, most):
    """Text that is safe to print: one line, no hidden characters, cut to a length.

    Text from the internet can contain invisible codes that change what a terminal shows.
    """
    text = "".join(c for c in text
                   if c.isspace() or c in JOINERS or unicodedata.category(c)[0] != "C")
    text = " ".join(text.split())
    return text if len(text) <= most else text[:most - 1].rstrip() + "…"


# Two invisible characters that Hindi uses to join letters. They are part of the word.
JOINERS = "\u200c\u200d"

# Invisible marks at the end of some emoji. They are not part of the word that follows.
EMOJI_MARKS = "\ufe0e\ufe0f\u20e3"


def _letter(c):
    if c in EMOJI_MARKS:
        return " "
    kind = unicodedata.category(c)[0]
    if kind in "LMN":  # letters, the marks on them (Hindi vowel signs are marks) and numbers
        return c
    return "" if c in JOINERS else " "


@cache  # we have few names and thousands of titles, so build each pattern only once
def _pattern(name):
    """Turn a name into a search pattern."""
    parts = ["".join(map(_word, plain(part).split())) for part in re.split(r"\.\.\.|…", name)]
    return re.compile(".*".join(parts))


def _word(word):
    """The pattern for one word: "[^ ]*" lets it go on, "(?= |$)" says that it must end here."""
    return " " + word + ("(?= |$)" if len(word) < 3 else "[^ ]*")
