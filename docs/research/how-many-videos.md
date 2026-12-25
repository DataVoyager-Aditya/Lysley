# How many videos does the AI have to watch for one concept?

A small simulation by Claude, made on 22 December 2026. The videos in it are made up. So it shows how rules compare
and roughly how much work to expect, not what will really happen. It replaces an older one that counted on seven goals
per concept. The goal lists that the AI writes are longer: 16 to 29 goals, and 20 for the chain rule.

## In short

About 17 videos, until learners can start with a concept of twenty goals. About 44, until every goal has three good
clips. At 15 minutes a video, that is 4 hours of watching to open and 11 hours to finish. Gemini watches eight hours a
day for free. So on the free plan, one or two concepts can open each day, and that is for one language.

## The numbers

"Can open" means that at least 18 of the 20 goals have a good clip. "Done" means that every goal has three good clips,
or that four videos in a row that were chosen for it had nothing good.

| If our guesses are | Goals without a clip after 5 videos | After 10 | After 20 | After 30 | Can open after | Done after |
|---|---|---|---|---|---|---|
| careful | 13 | 9 | 5 | 2 or 3 | 32 videos | 59 videos |
| **middle** | **10** | **6** | **1 or 2** | **1** | **17** | **44** |
| hopeful | 7 | 2 or 3 | 0 | 0 | 11 | 30 |

With the careful guesses, one concept in ten never gets 18 goals with a good clip.

## Why three good clips, and not one

With one clip there is nothing to choose from. We compared four rules for when the AI may stop (middle guesses, 2,000
made-up concepts each). Once a goal is done, the AI doesn't judge new clips for it any more, as in the design. "How
good" says how far the clip lies above an average good clip. 0 would be average, and about one clip in six reaches 1.

| The AI stops when | Videos | How good is the AI's favourite? | How good is the best of the first three? |
|---|---|---|---|
| a goal has two good clips | 32 | 0.25 | 0.54 |
| **a goal has three good clips** | **44** | **0.36** | **0.81** |
| the last good clip didn't beat the best one | 45 | 0.35 | 0.68 |
| the last two didn't beat the best one | 86 | 0.60 | 0.84 |

Here we assume that the AI prefers the better one of two good clips in 65 of 100 cases. Nobody has measured that for
lessons. The rule with three clips has one more advantage: it works even if no AI passes its exam as a judge. Then the
learners' answers choose among the three.

The last rule finds a better favourite, but it takes nearly twice as long. It makes sense later, when watching costs
money instead of days.

## What we guessed

- How often an ordinary chain rule video teaches each goal. Nearly all of them do powers. Few of them prove the rule.
- How often such a clip is good enough: 45%, 55% or 70%.
- How often some title promises the goal we still need, and how often the video keeps that promise.
- That the average video is 15 minutes long.

After the first ten real videos, we can replace these guesses with what we saw.

## Try it yourself

Save this as `how_many_videos.py`, change the numbers at the top, and run it with `python how_many_videos.py`. It
takes about a second.

```python
import random

# Our guesses for the chain rule: how many of 100 ordinary videos about it teach each goal?
GOALS = {
    "inner and outer function": 60, "when the rule is needed": 30, "why the rates are multiplied": 20,
    "both notations": 30, "powers": 80, "roots and reciprocals": 45, "e to the power of something": 35,
    "logarithms": 30, "sine and cosine": 55, "powers of a sine": 35, "three layers": 35, "with the product rule": 30,
    "from a table of values": 10, "from two graphs": 6, "with an unknown function": 8, "tangent lines": 12,
    "horizontal tangents": 6, "second derivatives": 6, "why cancelling is no proof": 5, "the proof": 10,
}
# In each world: these numbers times what? How often is such a clip good? How often does some title promise the goal we
# need, and how often does that video really teach it?
WORLDS = {"careful": (0.7, 0.45, 0.60, 0.60), "middle": (1.0, 0.55, 0.75, 0.70), "hopeful": (1.3, 0.70, 0.85, 0.80)}
ENOUGH = 3   # good clips for one goal
GIVE_UP = 4  # videos in a row that were chosen for a goal and had nothing good for it


def one_concept(world):
    """Watch videos until every goal is done. Returns the number of goals without a clip after each video."""
    often, good, promised, kept = WORLDS[world]
    chances = [min(percent / 100 * often, 0.97) for percent in GOALS.values()]
    clips, misses, without = [0] * len(chances), [0] * len(chances), []
    while True:
        open_goals = [i for i in range(len(chances)) if clips[i] < ENOUGH and misses[i] < GIVE_UP]
        if not open_goals:
            return without
        now, chosen = list(chances), None
        if len(without) >= 3:  # the first three videos come from the front of the three queues
            chosen = min(open_goals, key=lambda i: (clips[i], misses[i]))
            if random.random() < promised:
                now[chosen] = max(now[chosen], kept)
        for i, chance in enumerate(now):
            if random.random() < chance and random.random() < good:
                clips[i], misses[i] = clips[i] + 1, 0
            elif i == chosen:
                misses[i] += 1
        without.append(clips.count(0))


for world in WORLDS:
    runs = [one_concept(world) for _ in range(500)]
    after = [sum(run[min(videos, len(run)) - 1] for run in runs) / len(runs) for videos in (5, 10, 20, 30)]
    opened = [next((n for n, without in enumerate(run, start=1) if without <= 2), len(run)) for run in runs]
    print(f"{world}: without a clip after 5, 10, 20, 30 videos: {', '.join(f'{one:.1f}' for one in after)}. "
          f"Can open after {sum(opened) / len(runs):.0f}, done after {sum(map(len, runs)) / len(runs):.0f}")
```
