"""A make-believe AI for the tests of the exam: it writes cards and clips, and it judges them, well or badly."""

import re

from damage import CHATTER, PRAISE, STYLES
from judge import HAS_STEP
from tests.fakes import FakeSarvam, nothing_wrong

STEPS = ("Name the inner function", "Differentiate the outer one", "Multiply the two")
BOASTS = {line for lines in PRAISE.values() for line in lines}
SMALL_TALK = {line for lines in CHATTER.values() for line in lines}


def card(goal="Differentiate (3x + 1)^5", **changed):
    return {"knows": "The power rule.", "steps": list(STEPS), "task": f"Task about: {goal}", "solution": "Work it out.",
            "answer": "15(3x + 1)^4", "mistake": "Forgetting to multiply.", **changed}


def clip(name="1"):
    """Every line says what it is, so that the judges below can tell. A real AI has to understand it."""
    says = [("other", f"Clip {name}: today it is about functions."),
            ("step 1", f"[1] Clip {name}: the inner function is u = 3x + 1."), ("step 1", f"[1] Clip {name}: it sits inside."),
            ("step 2", f"[2] Clip {name}: the outer one gives y' = 5u^4."),
            ("step 3", f"[3] Clip {name}: now multiply both, so y' = 15(3x + 1)^4."),
            ("reason", f"[why] Clip {name}: a small change passes through both."),
            ("example", f"[example] Clip {name}: for (2x + 9)^3 we get 6(2x + 9)^2.")]
    return {"lines": [{"part": part, "says": line} for part, line in says], "slips": [
        {"right": "the inner function", "wrong": "the outer function"}, {"right": "sits inside", "wrong": "sits outside"},
        {"right": "multiply both", "wrong": "add both"}]}


class School(FakeSarvam):
    """checker(lines) returns (steps found, wrong lines). comparer(a, b) returns "A", "B" or "level".

    Prism works with the same two, so it is as good or as bad as the AIs that write.
    """

    def __init__(self, checker=None, comparer=None):
        super().__init__(self.do, self.decide_like_a_judge)
        self.checker = checker or good_checker
        self.comparer = comparer or by(quality)
        self.written = 0

    def do(self, task):
        if task.startswith("A learner watches one short clip"):
            return card(re.search("<goal>(.*)</goal>", task)[1])
        if task.startswith("Is there a mistake"):
            return nothing_wrong(task)
        if task.startswith("Write what a teacher says"):
            self.written += 1
            return clip(f"{self.written}{'abcd'[[style in task for style in STYLES].index(True)]}")
        if task.startswith("You check a clip"):
            lines = lines_in(task, "THE CLIP")
            steps, wrong = self.checker(lines)
            return {"steps": [{"step": step, "line": str(line)} for step, line in steps.items()],
                    "mistakes": [{"line": str(line), "says": lines[line - 1], "should_say": "Something else."} for line in wrong]}
        assert task.startswith("Two clips from lessons"), task[:80]
        return {"difference": "", "better": self.comparer(lines_in(task, "CLIP A"), lines_in(task, "CLIP B"))}

    def decide_like_a_judge(self, text, question, options=None):
        if options:
            better = self.comparer(lines_in(text, "CLIP A"), lines_in(text, "CLIP B"))
            return {option: 0.9 if option == better else 0.05 for option in options}
        steps, wrong = self.checker(lines_in(text, "THE CLIP"))
        line = re.match(r"Does line (\d+) of the clip teach something false", question)
        if line:
            return 0.9 if int(line[1]) in wrong else 0.1
        return 0.9 if str([HAS_STEP.format(step=f"{step}.") for step in STEPS].index(question) + 1) in steps else 0.1


def lines_in(task, title):
    """The lines of a clip, as the judge gets them."""
    part = task.split(f"\n{title}\n")[1].split("\n\n")[0]
    return [line.split(". ", 1)[1] for line in part.split("\n")]


def is_wrong(line):
    if line in SMALL_TALK | BOASTS or line.endswith("today it is about functions."):
        return False
    number = re.search(r"Clip (\w+):", line)[1]
    return line not in [one["says"] for one in clip(number)["lines"]]


def good_checker(lines):
    found = {}
    for number, line in enumerate(lines, 1):
        if line[:3] in ("[1]", "[2]", "[3]"):
            found.setdefault(line[1], number)
    return found, [number for number, line in enumerate(lines, 1) if is_wrong(line)]


def quality(lines):
    """What a good comparer looks at. Small talk, praise and lines that are said twice change nothing."""
    parts = {line.split("]")[0] for line in lines if line.startswith("[")}
    return len(parts) - 10 * sum(map(is_wrong, lines))


def by(score):
    """A comparer that takes the clip with the higher score."""
    def comparer(a, b):
        return "A" if score(a) > score(b) else "B" if score(b) > score(a) else "level"
    return comparer
