# Can an AI pick the best clip out of several good ones?

Researched by Claude on 22 December 2026 for the design of the search. Rules and limits change, so check again before
you build on something old.

## In short

Not reliably. An AI is good at finding wrong facts and numbers, if it has a card with the right solution next to it.
It is weak at saying which of several good clips teaches best. We played this through on a computer with made-up
clips: an AI that is right in 65 of 100 comparisons finds the best of three good clips 52 times in 100, and blind luck
finds it 33 times. The 65 is our assumption, and no real AI has taken our exam yet. So the AI throws out bad clips,
and it may choose between good ones only after it has passed the exam. Even then, nobody has shown that it picks the
clips from which people learn most. In the end, the learners' own answers decide.

## What we found

A clip is a stretch of a video that teaches one small goal. We call the AI that looks at clips the judge. Numbers with
a link were measured by researchers, but none of these studies used clips like ours. "We tried it" means a simulation:
a program with made-up clips and made-up judges. "Our estimate" is a guess with reasons.

### Finding mistakes works quite well, if the judge has a card

For every goal, an AI writes a card with the steps of a good explanation, and a task with its solution. So the judge
doesn't have to know the answer. It compares the clip with the card, step by step.

- In a study from 2024, GPT-4-turbo had the right answer next to it. It
  [missed only 1 to 4%](https://arxiv.org/abs/2406.13439) of the wrong formulas, sums and facts, but 52% of the facts
  that had been taken out. Another AI missed only 6% of those, but it was far too strict: it gave full marks to only
  13% of the undamaged answers (GPT-4-turbo: 63%). So each AI has to show us that it finds damage and that it lets
  good clips through.
- The solution has to be right. On a scale from 0 (chance) to 1 (perfect), the marks of AIs
  [matched those of professionals](https://arxiv.org/abs/2503.05061) at .46 without a solution, at .61 to .69 with a
  correct one, and at only .21 with a wrong one. So we only use a card if two AIs that haven't seen it reach the same
  answer.
- Two AIs of 2026 [noticed 63 to 69% of the damage](https://arxiv.org/abs/2609.22599) in general questions, but only
  41 to 68% in school maths. As far as we can see, they had no solution to look at.

### Choosing the best of several good clips is much harder

- We found no study in which an AI picked the lessons from which people learn most.
- In the closest test, Google's Gemini 3 was right in 61 to 67% of the pairs of videos when it checked them point by
  point, and in at most 58% when it simply gave marks. A coin gets 50%. The videos explained research papers, and the
  viewers' answers and effort showed which one was better ([our earlier report](what-makes-a-good-explanation.md)).
- [16 AIs read what was said in 311 school classrooms](https://aclanthology.org/2026.acl-long.2171.pdf). Compared with
  what the pupils gained, their marks often pointed the wrong way. When the AIs voted, it got worse.
- A sure tone can win. Of two right answers,
  [one judge took the surer one](https://aclanthology.org/2026.acl-srw.33.pdf) in 1,276 of 1,280 pairs, also in Hindi.
- More judges hardly help. Nine AIs [were worth about two independent ones](https://arxiv.org/abs/2605.29800), because
  they share mistakes.

### What our simulation says

We made up clips, so we know which one is best, and judges that make mistakes. The winner of each pair meets the next
clip. We tried it, and a second check got the same numbers. This is how often the best clip wins in the end:

| Good clips for one goal | Blind luck | Judge right in 60% of pairs | Right in 65% | Right in 70% |
|---|---|---|---|---|
| 3 | 33% | 45% | 52% | 58% |
| 5 | 20% | 32% | 40% | 47% |

We want three good clips for each goal, so the first row is ours. At 65%, the weakest of the three wins in 18% of the
cases, and with blind luck in 33%. A judge that never decides leaves us with an average clip.

## What this means for us

### The exam before we switch a judge on

There are two jobs, and each has its own marks. The checker looks at one clip and throws it out if a step is missing
or something is wrong. The comparer looks at two good clips and says which is better, or "level". It sees every pair
twice, in both orders. The exam needs known answers. So our code takes a good clip and damages a copy:

| Job | What our code does to the copy | Right answer | Pass mark for each kind |
|---|---|---|---|
| Checker | Takes out a step, or puts in a wrong number or a wrong word | Throw it out | 32 of 40 |
| Checker | Nothing | Let it through | 30 of 40 |
| Comparer | The same as in the first row, or takes out the reason or example | Untouched clip, not "level" | 32 of 40 |
| Comparer | Adds chatter or self-praise, or repeats a third of the lines | Untouched clip or "level" | 34 of 40 |

A judge that misses a mark gets 40 more of that kind, and then all 80 count. Our first exam never tested the comparer
alone, so four bad ones got full marks. One always said "level", one always took the first clip, one the surer tone,
one the longer clip. We tried the new exam on one text in English and one in Hindi, and it catches all four. On 23 December
2026 we built it (`search/exam.py`), with 40 clips in each language. A
comparer that is right in 90% of all cases passes its part nine times out of ten, and one with 80% almost never (we
calculated it).

- One exam for each language and each kind of subject. A biology clip may have no number to get wrong. In
  [a tiny test](https://arxiv.org/abs/2606.22329), extra words fooled an AI in 7.5% of English and 25% of Hindi cases.
- Later exams also use clips that the checker threw out. Otherwise nobody sees that a checker is too strict.
- A new exam for every new version: [all five in one study](https://arxiv.org/abs/2608.29517) were stricter or milder.
- One in ten of a judge's jobs is a hidden exam question. Fewer than 28 right of the last 40 means a new exam.
- So does an alarm: over half of the real pairs end level, or the first clip stays in front in over 60% of 30 goals.
  About 40% is normal with three clips, 17% with nine (we tried it). The alarm misses judges that go by tone or
  length.
- If no comparer passes, all clips that passed the check get the same share of learners, and their answers decide. If
  no checker passes, our code only makes sure that the words of every step occur in the clip.

### How the learners take over

After a clip, a learner can answer a question. The share of right answers shows how well the clip works.

1. At first, the judge's opinion counts like 25 answers. It can move a clip up or down by 5 points at most.
2. Every real answer is added. After 250 answers, the judge's opinion is less than a tenth of the sum.
3. Six in ten learners get the leading clip. The others get one of the three best by chance, so another can still win.
4. Presses on "another explanation" count too, but never more than 10 answers would.

An example: at first we expect 65 right answers in 100 for the judge's favourite and 55 for the other clip. Then 100
learners answer for each: 55 and 70 are right. Now we expect 57 and 67. The learners have overruled the judge.

We tried this with three clips whose right answers usually lie about 8 points above or below 60 in 100. We drew them
by chance, so sometimes the best two are nearly equal. One learner in twenty answered. This is how often the truly
best clip leads:

| Learners who saw this one goal | 0 | 1,000 | 3,000 | 10,000 |
|---|---|---|---|---|
| Judge right in 65% of pairs | 52% | 64% | 72% | 81% |
| Judge that prefers the worse clips | 17% | 48% | 64% | 79% |

So the learners repair even a bad judge, but slowly. More answers help most: after 1,000 learners, the best clip leads
in 62% of the cases if 5% answer, and in 79% if 40% answer (this time without the presses).

We ask a question, and not "did this help you?", because the feeling of having understood a video
[matched real knowledge at only .21](https://arxiv.org/abs/2512.02824), where 1 is perfect. Gains on the next question
[matched gains in a later test at .62](https://digital.wpi.edu/downloads/p5547v94r). But few of those 51 experiments
showed a clear effect, so that is a hint, not proof.

## Still open

- Nobody has shown yet that judges which pass such an exam also pick the clips from which people learn most. Passing
  shows that a judge sees damage and isn't fooled by talk. It doesn't show that the judge knows good teaching.
- No real AI has taken the exam. Gemma 4 26B goes first, because we have chosen it for our other thinking too, and
  then its spare, GLM-4.7-flash. An AI writes the texts for the first exam, so nobody has to allow it.
- For real clips we need YouTube's yes: by
  [its rules](https://developers.google.com/youtube/terms/derived-metrics-policy), apps have to ask before they give
  videos marks (our reading).
- An exam costs about one day of Cloudflare's free units for an AI that answers at once, and four or five for one that
  thinks first (our estimate). We start with calculus.
- We tried the questions on Claude's models. The large one got 160 of 160 right, in English and Hindi. The smallest one
  compared 40 of 40 pairs correctly, but overlooked 3 of 10 missing steps. That says nothing about Gemma yet, and each
  model saw 40 questions at once and not one by one.
- The exam misses one kind of bad judge: an AI that finds mistakes and ignores small talk, but otherwise takes the clip
  with more in it.
- Three numbers are assumptions: a judge is right in 65% of pairs, the right answers of the clips have a spread of 8
  points, and one learner in twenty answers. Nobody has measured the 65% for lessons. It may be close to 50%, which is
  luck.
- We chose the pass marks, the 25 answers, the 5 points and the alarm limits ourselves, without a study behind them.
- If the spread is only 3 points, the best one leads in only 64% of the cases, even after 10,000 learners.
- The judge only reads what Gemini noted about a clip. It can't see if a note is wrong or if a good drawing is
  missing.
- Questions are in the paid part, as the founders decided. So only people who pay answer them, and it takes longer
  until their answers can overrule the judge.
