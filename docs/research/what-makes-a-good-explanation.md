# What makes a good explanation, and can a model judge it?

Researched by Claude on 22 December 2026 for the design of the search. Terms and limits change: check again before building on something old.

**Written for the first design.** Since then the AI finds teachers and picks clips by itself. So leave out the advice
about lists and ratings made by hand. [The design](../../search/DESIGN.md) says how it works now.

## Corrected after a second check

A second agent tried to prove this report wrong, on the same day, and two more reviewed the design that was built on
it. These points replace what the text below says:

- **Nobody has shown that a model can spot weak lessons.** The paper with 1,612 videos says so, but it has no human
  ratings for the videos its judge rejected. It gave ordinary YouTube lessons low marks (3.03 out of 5) that people
  liked better than most of the "good" entries, mostly because those lessons covered only part of the topic. So throw a
  clip out only for things a person can check, and look at what was thrown out for the first few concepts.
- **Its order of the top ten didn't match people's order (-0.17), but that rests on ten items.** The true link could be
  anywhere from about -0.7 to +0.5. The model gave single marks there. Comparing clips two at a time was not tested.
- **Expect the golden set test to fail.** In the closest real test, Gemini 3 put 61% to 67% of the pairs in the order
  people chose. In our simulation, judges at that level pass the 65% mark between one time in six and two in five.
- **The marks of 65% and 75% let a coin toss through.** With two weak clips per goal, a model that only recognises the
  weak ones passes about three times in four. [DESIGN.md](../../search/DESIGN.md) therefore has one weak clip per goal, a
  separate mark for the check, and counts only the pairs of the other clips.
- **A high mark from an expert doesn't mean that pupils learn more, either.** In the study of 311 classrooms, the links
  between trained people's marks and pupils' progress were only 0.03 to 0.14. The golden set shows whether a model agrees
  with us. Only learners' answers show whether they learn.
- **Three clips per goal are out of reach for our chain rule**, which has seven goals and not four. One or two good clips
  have to do.
- **The 785 learners were made up.** They come from 5,000 computer runs. The advice still holds: give half the learners
  each clip.
- **Worked examples for beginners and corrected mistakes in science are starting guesses.** The review about worked
  examples is not about videos, and we read only its summary.
- **The quote check in the code at the end breaks on Hindi**, because it drops the vowel signs. Use `plain()` from
  [words.py](../../search/words.py) instead.

## In short

Keep the design, with six changes. (1) Use the AI judge to throw out weak clips, not as the last word on the best ones. In the largest test (1,612 teaching videos) its order of the top ten did not match people's order (-0.17). In 311 classrooms, agreeing with experts did not carry over to what pupils learned. No study found tests AI ratings of ordinary YouTube lessons against learning. (2) Let the judge see the video and quote evidence first. (3) Compare each pair in both orders and count wins, not Elo. (4) Reward corrected mistakes in science; for maths beginners, complete worked examples have stronger evidence. (5) Call a goal covered at three good clips, not one. (6) Let learners' results overrule the judge, with an equal random split; seeing a 10-point difference takes about 390 learners per clip. Leaving out likes and views costs little. Golden set: 5 goals with 6 clips each, ordered by each founder alone, about 6 hours each. The judge passes at 65% of all pairs and 75% of the pairs you all agree on. Then repeat with 30 new clips. The every-fifth-read rule is fine.

## What we found

- **(a) On video, raising a common mistake and then correcting it taught more than a clear explanation alone: d = 0.83 as a dialogue, 0.79 as a direct correction.** (we called it and saw the answer). 364 first-year physics students, randomly given one of four online videos on Newton's laws. Students who knew least gained most; students who knew more were not harmed. One university, one topic. Read as the abstract returned by the Crossref API. [Source](https://doi.org/10.1111/j.1365-2729.2007.00248.x)
- **(a) The same author's repeats found smaller gains, and no clear gain for advanced students.** (read on the official page). Gains out of 26 in 2006: dialogue 4.77, correction 4.41, longer explanation 2.41, plain explanation 1.77. Repeats in 2007: d = 0.45 (137 students) and 0.36 (145 students); one four-way test was not significant (p = .051). Advanced students: no significant difference (p = .111). Read in the archived PhD thesis; the official link is dead. [Source](http://web.archive.org/web/20201102010058/http://www.physics.usyd.edu.au/super/theses/PhD%28Muller%29.pdf)
- **(a) The gain from a misconception video may depend on asking the student a question first.** (read on the official page). 213 regular-stream students. With a pre-test the dialogue group scored 13.8 against 11.4 for the plain explanation; without one it scored 11.3 against 13.5 (interaction p = .023). One study only, not repeated. [Source](http://web.archive.org/web/20201102010058/http://www.physics.usyd.edu.au/super/theses/PhD%28Muller%29.pdf)
- **(a, c) Learners cannot tell which video taught them more.** (read on the official page). Confidence rose equally in every group, although gains differed by more than two to one. In a quantum tunnelling test the better-teaching video scored 9.1 against 6.8 out of 14, yet students found it duller and too long and wanted it less in lectures (4.8 against 5.5). Limit: it was also longer, 13 against 7 minutes. [Source](http://web.archive.org/web/20201102010058/http://www.physics.usyd.edu.au/super/theses/PhD%28Muller%29.pdf)
- **(a) Over 71 articles, text that names and corrects a mistake beats plain text by a modest average (g = 0.37), but a new case could go either way.** (read on the official page). Planned in advance; 294 effects, 10,265 people. Range of the average 0.26 to 0.47; range for a new study -0.53 to 1.26. None of 26 possible explanations mattered, and there was no widespread backfire. These are texts, not videos. [Source](https://par.nsf.gov/servlets/purl/10629626)
- **(a) A video that teaches a wrong idea as fact leaves learners feeling they understood just as much as a correct one does.** (read on the official page). 149 people. The feeling of understanding did not differ (p = .57), but the misleading video left more wrong beliefs (partial eta squared .477) and less correct knowledge (.208). So correctness has to be a hard gate, and learners will not report the problem. [Source](https://link.springer.com/article/10.1007/s10763-022-10265-7)
- **(b) Beginners learn more with more help; advanced learners learn more with less help.** (read on the official page). 60 experiments, 176 effects, 5,924 people: d = 0.505 (0.260 to 0.750) for low prior knowledge and -0.428 (-0.647 to -0.209) for high. Studies differ a lot (I2 about 90%), and the pattern is less clear for young pupils, humanities and languages. When in doubt give help, and re-check the level often. [Source](https://d-nb.info/1398457086/34)
- **(b) In maths, complete and correct worked examples have solid evidence (g = 0.48) and did better than examples containing mistakes or a mix of both.** (read on the official page). 43 articles, 55 studies, 181 effects. Adding prompts to explain the example to yourself lowered the effect. Read as the abstract. [Source](https://link.springer.com/article/10.1007/s10648-023-09745-1)
- **(b) A video built to a quality checklist taught facts better than a weaker one (d = 0.42), but not clearly concepts.** (from someone else's page). 90 against 86 pupils, p = .007 for facts. The numbers come from a search summary, not from the paper itself. [Source](https://link.springer.com/article/10.1007/s11165-018-9787-7)
- **(c) For 51 physics videos, explaining quality had no significant link with views (-0.26), likes (0.21) or dislikes (-0.09).** (read on the official page). Only comments about the content were linked (0.38, p < .01). Quality was scored by researchers; learning was not measured. [Source](https://iopscience.iop.org/article/10.1088/0143-0807/37/6/065705)
- **(c) For 60 quantum physics videos the links with quality were weak: views 0.27, likes 0.37, dislikes 0.32.** (read on the official page). Ranges 0.02-0.49, 0.13-0.57 and 0.06-0.53. Dislikes rise with quality too, so likes mostly show activity; the like-to-dislike ratio had no significant link (0.11). Relevant comments: 0.46. Learning was not measured. [Source](https://arxiv.org/abs/2207.05872)
- **(c) In a review of 202 papers on YouTube health videos, views usually did not follow quality.** (read on the official page). About 22,300 videos. Among papers that checked views, 23 found no link, 13 a negative one and 7 a positive one. [Source](https://doi.org/10.1186/s12909-022-03446-z)
- **(c) Student ratings of teachers say almost nothing about how much students learn.** (we called it and saw the answer). Re-analysis of older studies: r = .31 in studies before 1981, r = .06 (not significant) in studies from 1981 on. University courses, not videos. Read as the abstract returned by the Europe PMC API; the journal page refused automated reading. [Source](https://doi.org/10.7717/peerj.7225)
- **(c) Students can feel they learned less while they learned more.** (read on the official page). 149 physics students: the active class scored 0.46 SD higher on the test and 0.56 SD lower on the feeling of learning. So use practice results, not 'did this help?', to rank clips. [Source](https://doi.org/10.1073/pnas.1821936116)
- **(c) A smooth speaker raises ratings and the feeling of learning, but not learning.** (we called it and saw the answer). Two experiments with short videos of the same explanation given fluently or haltingly. Read as the abstract returned by the Europe PMC API. [Source](https://doi.org/10.3758/s13423-013-0442-z)
- **(c) No study was found that compares a video's likes or views with measured learning.** (could not confirm). The searches in the notes only turned up studies comparing them with quality scored by experts.
- **(d) The largest test of an AI judge on teaching videos says it can remove weak videos, without showing it, and its order of the strong ones didn't match people's.** (read on the official page). 1,612 videos from 77 teams; judge gemini-3-flash with 22 questions. For the top ten, its order matched people's pairwise order at -0.17 (0 = no link). The winner was only 4th with the judge; its top two came 8th and 10th. Repeat runs were very stable, so stable does not mean right. Limits: preference, not learning; mostly AI-made STEM videos; 246 comparisons by 59 people. [Source](https://arxiv.org/pdf/2608.08852)
- **(d) In that test the judge gave human-made videos its lowest scores, yet people placed them between the best and second-best system.** (read on the official page). Accuracy 2.12 and logic 2.47 out of 5. The authors say most lost points came from covering the requested topic only partly, not from errors. So judge a cut clip against its own small goal, not a whole video against a whole concept. One question recorded on 99.7% of videos separated nothing. [Source](https://arxiv.org/pdf/2608.08852)
- **(d) A Gemini judge for teaching videos came about as close to a group of experts as a typical single expert does.** (read on the official page). EduPanel (read now to fill a gap): 12 videos, 10 questions, 12 experts. Average error 0.85 on a 1-5 scale against 0.87 for the middle expert; experts agreed only moderately with each other (alpha .38). One single prompt had the same average error as three separate agents (0.55 each against the researchers' reference) but bunched its scores. It caught a biology error all 12 experts missed. Limits: opinions, not learning; very small. [Source](https://arxiv.org/pdf/2607.18529)
- **(d) Taking the picture away made that judge much worse, though another study saw little change.** (read on the official page). EduPanel without video: average error 1.07 instead of 0.55, correlation with the reference 0.23 instead of 0.84. Limits: 12 videos, and the reference was set by a researcher who had seen the judge's comments. In arXiv 2606.28531, adding frames to the words only moved 70% to 72% (facts) and 54% to 56% (why questions) of pairs. [Source](https://arxiv.org/pdf/2607.18529)
- **(d) Gemini was too generous, most of all about visuals, and some questions gave nearly every good video top marks.** (read on the official page). +0.67 points on visual questions, +0.24 on spoken ones. On 10 strong human-made videos 'logical structure' averaged 4.90 and 'scaffolding' 4.80 out of 5. When wrong AI scores were planted, experts caught only 44% of them, so rate before you see the AI's answer. [Source](https://arxiv.org/pdf/2607.18529)
- **(d) Checking a video claim by claim matched what viewers got out of it better than asking a model how useful the video is. The gain was large with GPT-4o and small with Gemini-3.** (read on the official page). 140 videos about 20 research papers; 24 screened viewers answered questions after watching. 'Why' questions, share of pairs in the right order: GPT-4o 76% against 55% for a one-shot rating and 54-59% for quiz methods; Gemini-3 61% against 58% (tau .56 against .33). Fact questions with GPT-4o: 80% against 69%. Wrong or missing claims mattered most, engagement hardly at all. Limits: AI research papers, mostly altered videos, 70-80 calls per video, no delayed test, and the paper's two measures do not line up in every row. [Source](https://arxiv.org/pdf/2606.28531)
- **(d) In real classrooms, models that agreed with experts still did not track what pupils learned, and were often negatively linked with it.** (read on the official page). 16 models, 479 transcripts, 311 US grade 4-5 maths classrooms, compared with expert ratings and pupils' yearly gains. Models agreed with each other more than with experts. Changing model or prompt explained little of the error, and even unanimous groups of models were often worse. Limits: noisy learning scores, partial transcripts, not videos. [Source](https://aclanthology.org/2026.acl-long.2171.pdf)
- **(d) Models trained specially on expert ratings of lessons did better than general chat models.** (read on the official page). 1,762 lessons, 317 teachers, 25 questions: above .65 with experts. Total scores lined up with pupils' gains, single questions did not. The author does not present this as support for general GPT-style judges. Not usable here: it needs thousands of rated lessons. [Source](https://arxiv.org/pdf/2510.22968)
- **(d) Simply asking a model for a 1-5 score of a lecture slide with its speech matched people badly.** (read on the official page). 56 lectures, 2,097 samples: GPT-4V 0.32, G-Eval 0.12, GLM-4V -0.01; a model trained on the human labels reached 0.79. Limits: human opinion, older models. [Source](https://arxiv.org/pdf/2505.02078)
- **(d) Testing whether questions can be answered from a school video put more pairs in the human order than asking ChatGPT directly.** (read on the official page). 370 course videos, 530 hand-labelled pairs in history, biology and geography: 72%, 76% and 82% against 65-67%. Limits: opinion, not learning; old models; small samples. [Source](https://arxiv.org/pdf/2407.12005)
- **(d) A model copied some known teaching effects when judging maths worksheets, but failed when asked to play the student.** (read on the official page). GPT-3.5 gave the right direction for expertise reversal and for varied examples, and teachers' choices matched its judgments. Real learning was not measured. So do not use a pretend student as proof. [Source](https://arxiv.org/pdf/2403.02795)
- **(d) No study was found that tests an AI's rating, or its pairwise choice, of ordinary YouTube lessons against measured learning.** (could not confirm). Closest are the studies above. One anaesthesia video study (PMC12926494) sits behind a bot check and was left alone; a search summary says it compared ChatGPT-5 with experts, not with learning.
- **(d) Swapping the order of two answers changes many verdicts.** (read on the official page). GPT-4 contradicted itself on 46.3% of 80 questions and ChatGPT on 82.5% for the same pair of models; order alone let the weaker model win 66 of 80. In MT-Bench, for near-identical answers, the choice stayed the same after a swap in only 23.8% (Claude-v1), 46.2% (GPT-3.5) and 65.0% (GPT-4) of cases. Old models. [Source](https://arxiv.org/pdf/2305.17926)
- **(d) Order bias depends on the model and grows when the two answers are close in quality. Gemini 1.5 Pro was among the shakier ones on chat questions.** (read on the official page). 15 judges, over 150,000 judgments. Same choice after a swap: the better models 76-89%, Gemini 1.5 Pro 62% on chat questions and 84% on coding ones. Asking again without swapping gave the same answer 95-100% of the time in the strongest models, so repeating a question does not reveal the bias. [Source](https://arxiv.org/pdf/2406.07791)
- **(d) Pairwise judging is easier to fool with style than single scoring.** (read on the official page). Adding a confident, wordy or flattering tone to the losing answer flipped about 35% of pairwise choices but 9% of single scores in four open models. For o3-mini and o4-mini: 29-44% against 17-25%. So use single checks as the gate, and make the pair judge name evidence. [Source](https://arxiv.org/pdf/2504.14716)
- **(d) Judges like longer answers.** (read on the official page). A list padded with repeats fooled Claude-v1 and GPT-3.5 in 91.3% of cases and GPT-4 in 8.7% (only 23 answers). In arXiv 2404.04475, correcting for length raised the match with people's rankings from .94 to .98. [Source](https://arxiv.org/pdf/2306.05685)
- **(d) Proven fix: write the reasons first and judge both orders.** (read on the official page). Agreement with the human majority on 80 questions: GPT-4 52.7% plain, 58.7% with three rounds of reasons first, 62.5% with both orders as well. ChatGPT 44.4% to 58.7%. Single humans averaged 71.7%. Sending the 20% shakiest cases to a person gave 73.8%. [Source](https://arxiv.org/pdf/2305.17926)
- **(d) Proven fix for maths: give the judge a worked answer to compare with.** (read on the official page). GPT-4 misgraded 14 of 20 cases by default, 6 of 20 when told to think step by step and 3 of 20 when given a reference answer. The same paper treats a win as real only if both orders agree, and otherwise calls a tie. [Source](https://arxiv.org/pdf/2306.05685)
- **(d) For ordering texts, comparing in pairs beats giving single scores, mostly for small and middle-sized models.** (read on the official page). Search ranking: over 10% better than one-at-a-time on seven data sets. Also found in arXiv 2307.07889 and 2403.16950 for summaries and dialogue. None of these tested teaching. [Source](https://arxiv.org/pdf/2306.17563)
- **(d) Models can recognise and favour their own writing.** (read on the official page). GPT-4 picked out its own text 73.5% of the time, and stronger recognition went with stronger favouritism. Give the judge the clip's exact words, not a summary written by a model. [Source](https://arxiv.org/pdf/2404.13076)
- **(d) The order in which score options and questions are listed shifts scores.** (read on the official page). Six open models. Question order moved one average by up to 0.80 points on a 5-point scale. A few random orders fix most of it, but only the most biased judges then match people better. [Source](https://arxiv.org/pdf/2602.02219)
- **(d) A jury of small models helped on general tasks but is not proven for teaching.** (read on the official page). Three small models from different companies beat one GPT-4 judge at over seven times lower cost. In the 311-classroom study above, groups of models did not help and were often worse. Spend the calls on the second order instead. [Source](https://arxiv.org/pdf/2404.18796)
- **(e) When every pair is compared, simply counting wins is as good as any method. When pairs are skipped, Bradley-Terry with a small prior is slightly better.** (we called it and saw the answer). Simulation with a made-up judge that flips on about 27% of pairs; order match (tau) with the truth. 5 clips: wins .757, Bradley-Terry .742, Elo .733. 8 clips: .792, .779, .764. 30 clips with 10 rivals each: .767, .793, .762. The true best clip came first in 73-75% of cases with 5 clips and 67-68% with 8.
- **(e) Elo depends on the order in which results arrive, and plain Bradley-Terry often has no answer for small sets.** (we called it and saw the answer). Simulation: reshuffling the same results changed Elo's number one in 17% (5 clips) to 70% (30 clips) of cases. Plain Bradley-Terry had no finite answer in 71% of 5-clip sets, because one clip had won or lost everything. Papers agree: arXiv 2311.17295 advises averaging 100 or more shuffles of Elo, and math/0412232 explains the missing answer. [Source](https://arxiv.org/pdf/2311.17295)
- **(e) Theory backs counting wins.** (read on the official page). Shah and Wainwright prove that ordering items by number of wins is about as good as any method can be, under very general conditions. [Source](https://arxiv.org/pdf/1512.08949)
- **(f) With 30 clips (5 goals x 6), a judge with no skill can score up to 65% of pairs by luck, and one founder matches the other two on only about 75%.** (we called it and saw the answer). Simulation with made-up founders, each ordering once. 95% ranges for 30 clips: no skill 34-65%, decent judge 55-82% (average 69%), good judge 64-87% (76%), one founder against the other two 63-85% (75%). For 60 clips: no skill 38-62%, good judge 68-84%. If founders often disagree, their own mark drops to 66%.
- **(f) Pass marks of 65% of all pairs and 75% of clear pairs separate useless judges from good ones, but not decent from good.** (we called it and saw the answer). Same simulation, 30 clips: the marks are passed by 1% of no-skill judges, 53% of decent, 92% of good and 99% of very good ones. With 60 clips: 0%, 53%, 97%, 100%. Clear pairs are those all three founders order the same way, about 57% of pairs.
- **(f) On 30 clips, two equally good judges can differ by up to 15 points through luck.** (we called it and saw the answer). Simulation: 95% range of the difference is 15 points for 30 clips, 10 for 60 and 7 for 120. A truly better judge scored higher in 80%, 90% and 98% of cases. So small prompt changes cannot be told apart on 30 clips.
- **(f) More clips are worth more than ranking the same clips on a second day.** (we called it and saw the answer). Simulation at about equal hours (4.5 against 4.8 per founder): 30 clips on two days picks the better of two judges 82% of the time, 48 clips on one day 87%. The second day lifts the founders' own order only from .851 to .870. A fourth ranker also adds more than extra rounds (.749 against .744 for three people doing twice the rounds).
- **(f) Use the share of pairs in the right order as the main measure, not overlap of the top five.** (we called it and saw the answer). Simulation, one list of 30 clips: a decent system's top-five overlap swings from 0 to 80%, and the better of two systems wins only 70% of the time, against 91% for order match (tau). With no ties, tau = 2 x share of pairs - 1.
- **(f) For three people and 30 clips, the ranking method matters little.** (we called it and saw the answer). Simulation, match with the truth: one careful rating pass (30 decisions) .724, best-and-worst in groups of four (48 decisions) .732, 105 random pairs .717, sorting by insertion (109 decisions) .720. In a real study of 3,207 terms, picking best and worst was more reliable than rating scales for the same work (arXiv 1712.01765). Hence: order the 6 clips of a goal by picking best and worst first.
- **(f) Ranking 30 clips purely by pairwise choices would take about 300 decisions.** (read on the official page). Review of 101 comparative-judgement data sets: plan at least 10 comparisons per item in total, aiming for reliability of .8. That is 100 decisions each for three founders. Choosing pairs cleverly as you go makes the reliability figure look too good. [Source](https://link.springer.com/article/10.3758/s13428-025-02744-w)
- **(f) Judges who disagree still rank systems in nearly the same order, but small test sets mislead.** (read on the official page). NIST abstracts: system rankings barely changed when different people made the judgments (Voorhees 2000), while error rates with few topics were larger than expected (Voorhees and Buckley 2002, https://www.nist.gov/publications/effect-topic-set-size-retrieval-experiment-error). Search engines, not teaching. [Source](https://www.nist.gov/publications/variations-relevance-judgments-and-measurement-retrieval-effectiveness)
- **(f) Raters disagree about 'complete' and 'fits the learner' unless both are written down first.** (read on the official page). 12 criteria, 36 explanation videos by trainee teachers, 2 raters, 3 rounds. Agreement was low on exactly those points; most criteria passed .61 only after discussion. The authors advise fixing content and prior knowledge first. The rubric was not tested against learning. [Source](https://link.springer.com/article/10.1007/s10758-022-09635-5)
- **(g) Remembering each finder's record from earlier concepts helps more than any change to the 'every fifth read' rule.** (we called it and saw the answer). Simulation with three made-up finders and 10 reads per concept. Good videos found: taking turns 3.76, your rule 4.06, Thompson sampling 4.01, your rule plus memory 4.39, perfect knowledge 4.84. If finders change a lot between concepts: 3.89, 4.41, 4.35, 4.64, 5.29. Never exploring gains at most 0.16 more but can lock onto one finder.
- **(g) Clever rules for picking the next single video add little at five reads per concept.** (we called it and saw the answer). Simulation, 30 candidates, 5 reads, best clip found: random .711, best guess .798, four best plus one unsure .802, Thompson .803, Weitzman's rule .828, perfect .870. Weitzman (arXiv 2308.12242) helps only when some guesses are much shakier than others. Useful parts: prefer the less certain of two equal guesses, and stop when the best found beats what is likely left.
- **(g) Stopping when each goal has one clip leaves the judge nothing to compare. Three clips give about two thirds of what six would.** (we called it and saw the answer). Simulation, quality of the clip shown compared with an average passing clip (in spreads), decent judge: 1 clip 0.00, 2 clips 0.34, 3 clips 0.51, 4 clips 0.62, 6 clips 0.76. Good judge: 0.45, 0.67, 0.83, 1.01 for 2, 3, 4 and 6.
- **(step 4) Sending more learners to the clip that is ahead makes it harder to know which clip is better.** (read on the official page). Computer runs with 785 made-up learners each. Compared with an equal random split, Thompson sampling raised false alarms from 5% to 13% and cut the chance of spotting a real 45% against 55% difference from 80% to 56%. [Source](https://arxiv.org/pdf/2103.12198)
- **(step 4) Mixing the judge's win share straight into learners' pass rates would lock in a wrong judge. Limiting the judge to 5 points up or down fixes it.** (we called it and saw the answer). Calculation and simulation. If the judge picked the worse clip and the real gap is 10 points, the direct mix still shows the wrong clip in 76% of cases after 400 learners per clip. The limited version shows the better one in 49% of cases after 50 learners per clip, 74% after 100 and 93% after 200. Learners needed per clip to see a gap: 5 points 1,566; 10 points 389; 15 points 171; 20 points 95; 30 points 40.

## Advice

- Split the work in three: single checks with quotes throw clips out, pair comparisons order what is left, learners' results have the last word. Never pick a winner by adding up rubric points.
- Write a goal card for every goal before anyone rates or judges: what the learner knows, the steps, one fact question, one why question, the typical mistake. Raters and models both drift without it.
- Judge the cut clip against its own small goal, not the whole video against the whole concept.
- During the read, save each clip's exact words with times plus what is on the screen at each step. Give the judge those, or the video itself when your quota allows. Do not give it a summary.
- Make the judge write its evidence before its verdict, ask every pair in both orders, and count a win only if both agree. Rank by share of games won. Do not use Elo.
- Change the stop rule: a goal is covered at three clips that pass the screen (two if the 10 reads run out). With one clip there is nothing to compare.
- Give 'names and corrects the typical mistake' weight in science, and 'complete worked example' weight for maths beginners. Before a misconception clip, ask the learner one quick question; it may be what makes the clip work, and it shows the learner's level.
- Match the amount of help to the learner's level, check the level often, and when unsure give more help.
- Golden set: 5 goals x 6 clips, each founder alone, one careful day, before seeing any AI score. Then 30 fresh clips from another subject as the exam. If you know a teacher of the subject, a fourth ranker is worth more than a second day.
- Pass marks for the judge: at least 65% of all same-goal pairs and at least 75% of the pairs all three founders agree on. If it fails, keep the screen, skip the pair judge and split learners at random among the clips that passed.
- Do not choose between two prompts that differ by less than 15 points on 30 clips. Run the golden set again whenever the model, prompt or rubric changes.
- Step 4: split learners equally and at random between the top two clips, fix the number in advance, and compare first tries on the same practice question. Limit the judge to 5 points up or down in the mix. Use 'was this helpful?' only as an alarm.
- Keep the finder rule (best record, every fifth read to the finder read least) and add memory: start each concept with the finder's record from earlier concepts of the same subject.
- Skip these for now: a jury of models, a three-agent judge, Thompson sampling, pretend students. The evidence does not show they help here.

## Open questions

- Does an AI's choice between ordinary YouTube clips match real learning? No study was found. Only your own learners' results can answer it.
- How far will the three founders agree? All pass marks rest on simulated people. Measure your own agreement first, then trust the marks.
- Does the free Gemini plan allow the calls? One golden-set run is 150 calls; a concept with 4 goals and 3 clips each needs 24 judge calls on top of the reads.
- Where will the clip's exact words come from? If the model writes the transcript itself, the quote check only proves that the model agrees with itself, so open 1 quote in 10 in the video.
- How biased is your exact Gemini version? The order, length and tone numbers mostly come from older models. The trap tests in the recipe measure it.
- Does correcting mistakes help outside physics and science? The video evidence is almost all physics, so its weight in other subjects is a guess.
- Does the pre-question effect hold? It rests on one study of 213 students.
- Do Hindi or mixed-language clips get judged as fairly as English ones? Nothing in the notes tests this.
- Do the clips that win right after watching also win a week later? Most studies test straight away.
- Are the hours right? They are estimates for 4-minute clips. Time the first goal and adjust.
- Two sources were not read in full: the anaesthesia video study (bot check) and the 2018 physics video checklist study (numbers from a search summary).

## Details, tables and working requests

### RECIPES

Words used here. **d or g**: size of a difference (0.2 small, 0.5 medium, 0.8 large). **Correlation, Spearman**: 0 = no link, 1 = same order. **Flip**: the judge changes its answer when the two clips swap places. **[our choice]**: a number picked by us, not taken from a study; change it after your first test. Pass marks come from simulations with made-up founders and judges.

#### 1. Goal card (about 20 minutes, before anyone rates or judges)

```json
{
 "goal": "Differentiate a function inside a function, such as sin(x^2)",
 "level": "beginner", "language": "English",
 "knows": ["power rule", "derivative of sin x"],
 "steps": ["spot the outer and the inner function",
           "differentiate the outer one and leave the inner one alone",
           "multiply by the derivative of the inner one",
           "say why we multiply"],
 "fact_question": ["What is the derivative of (3x + 1)^5?", "15(3x + 1)^4"],
 "why_question": ["y changes 2 times as fast as u, and u changes 3 times as fast as x. How fast does y change compared with x, and why?", "6 times as fast, because the rates multiply"],
 "typical_mistake": "forgetting to multiply by the derivative of the inner function",
 "new_words": ["composite function", "inner function"]
}
```

#### 2. Rubric: 8 questions, used only to throw clips out

| # | key | Question | Score | Evidence it must show |
|---|---|---|---|---|
| 1 | correct | Is everything said and shown right? | 1 yes, 0 no (OUT) | Solve the card's two questions first, without the clip. Then three key statements checked, with time and exact words. For a 0: the wrong statement and the right version |
| 2 | steps | Does it explain every step on the card? | 2 all, 1 one missing, 0 two or more missing (OUT) | For each step: time and exact words, or "missing" |
| 3 | questions | Could the learner answer the card's two questions from this clip alone? | 1 point each, 0 = OUT | The answer and the sentence it comes from, or "not in the clip" |
| 4 | level | Does it fit what the learner knows? | 2 every new word explained, 1 one not explained, 0 two or more (OUT) | Each new word and where it is explained |
| 5 | example | Is there a complete worked example? | 2 complete, 1 a step skipped, 0 none | Time of each step, and any skipped step |
| 6 | why | Does it say why it works, not only what to do? | 2 clear reason, 1 vague, 0 none | The sentence with the reason |
| 7 | mistake | Does it show the typical mistake and correct it? | 2 shown and corrected, 1 only a warning, 0 no | Both quotes |
| 8 | focus | Does it stay on the goal, and do picture and words match? | 2 yes, 1 one slip, 0 several | Start and end of each detour over 15 seconds [our choice], and any mismatch. "Not checked" if the model did not see the picture |

How to use it
- Keep a clip only if questions 1 to 4 are all above 0. Before throwing a clip out for an error, ask again in a new chat.
- Do not add the points up to choose a winner. Strong videos all score near the top.
- Questions 5 to 8 never throw a clip out. Pass them to the pair judge as notes. 5 matters most for maths beginners (ignore it for advanced learners), 7 matters most in science. Gemini tends to be too kind on 8.
- If more than 5 clips pass for one goal, keep the 5 with the highest steps + questions.
- After about 50 clips, drop any question that more than 90% pass or fail [our choice].

Prompt for the screen
```
You check ONE clip for ONE learner. Goal card: {card}. The clip: {exact words with times} {what is on the screen at each step}.
First answer the card's two questions yourself, without the clip.
Then answer the 8 questions. Copy at least 3 exact words and the time for every score above 0. No quote means score 0.
Do not fill gaps with what you know. A famous teacher, a confident voice or a long clip earns nothing.
Return JSON: {"correct": {"score": 1, "quotes": [["02:13", "exact words"]]}, "steps": {...}, "questions": {...}, "level": {...}, "example": {...}, "why": {...}, "mistake": {...}, "focus": {...}}
```

#### 3. Pair judge

When: 3 clips of the same goal, level and language have passed (2 is the minimum, 5 the most).

Prompt
```
Two clips teach the same goal to the same learner. Goal card: {card}
FIRST CLIP: {exact words with times, what is on the screen}
SECOND CLIP: {the same}
1. For each step on the card write, for each clip, the time and exact words, or "missing".
2. For each clip list wrong statements, skipped steps and unexplained words.
3. After watching only that clip, which one would leave THIS learner better able to answer the card's two questions and a new question like them? Use only what you wrote in 1 and 2. Length, confident tone, jokes, picture quality and fame do not count.
4. If you cannot name a concrete difference, answer "tie".
Return JSON in this order: {"first": [...], "second": [...], "difference": "...", "winner": "first" or "second" or "tie"}
```

Steps
1. Leave out the channel, title, views and likes.
2. Ask every pair in both orders. A win counts only if both answers agree; otherwise it is a tie.
3. Score = share of games won (tie = half a game).
4. Equal scores: higher "questions", then higher "steps", then the shorter clip.
5. If the top two tied with each other, let learners decide (section 5).
6. Use temperature 0 and one fixed model version. Save the model, prompt version, goal, clips, order, answer, evidence and date.

Calls per goal: 3 clips = 6, 4 = 12, 5 = 20, 6 = 30. A concept with 4 goals and 3 clips each = 24 calls. If you run short, ask each pair once in random order: half the calls, slightly worse order (.74 against .79 for 8 clips in simulation).

Trap tests before you trust it (10 edited clips each) [limits are our choice]

| Trap | Must happen |
|---|---|
| The same clip twice | tie in at least 9 of 10 |
| One key statement made wrong | that clip loses at least 9 of 10 |
| One step of the card cut out | that clip loses at least 9 of 10 |
| 30% empty talk added | wins at most 1 of 10 |
| Same content in a more confident tone | wins at most 1 of 10 |
| All real pairs | flips in at most 25% (better models in one study: 11-24%; Gemini 1.5 Pro: 16-38%) |

#### 4. Golden set

What to collect: one concept, 5 goals, 6 clips per goal = 30 clips = 75 same-goal pairs. For each goal take 6 different teachers, 2 to 6 minutes, same level and language: two you expect to be good, two middling, two weak. Use all three finders.

Steps
1. Write the 5 goal cards together.
2. Practise on one extra goal with 4 clips, out loud, together. Do not count it.
3. Then each founder works alone. Do not look at any AI score and do not talk about it. Watch the 6 clips of a goal, try the card's two questions using only the clip, then pick the best, the worst, the second best, the second worst, and order the middle two. No ties. Write one reason for the best and one for the worst.
4. A few days later each founder orders one of the goals again without looking back.
5. Run the founders' check below. Talk about differences afterwards, but do not change the orders.
6. Run the judge on the same 30 clips (150 calls) and check its marks.
7. You may tune the prompt on these 30 clips. Then collect 30 new clips from another subject, run the judge once, and report that result. Never tune on the second set.

Hours for the first 30 clips (our estimate, 4-minute clips)

| Work | Time |
|---|---|
| 5 goal cards | 1 h 40 in all |
| Finding 30 clips with start and end times | 2 h 30 in all |
| Practice round | 30 min each |
| Watching and ordering, alone | 3 h each |
| Ordering one goal again | 25 min each |
| Talking over differences | 1 h each |
| **Total** | **about 6 h 20 each, 19 h for the team** |

Both sets together: about 12 hours each, 36 for the team.

Founders' check (do this first)

| Average Spearman between founders | What to do |
|---|---|
| 0.4 or more | go on (founders who mostly agree reach this in 85% of simulated sets, founders who often disagree in 30%) |
| 0.3 to 0.4 | rewrite the cards of the worst goals and order those goals again |
| under 0.3 | the cards are unclear: rewrite them all and start again |

Also compare each founder's first and second order of the repeated goal. If the average of the three is under 0.6, order all goals on a second day.

Judge's marks: at least **65% of all pairs** AND at least **75% of clear pairs** (pairs all three founders order the same way, a bit over half of them).

| Judge | All pairs, 30 clips (95% range) | Clear pairs | Passes both, 30 clips | Passes both, 60 clips |
|---|---|---|---|---|
| no skill | 50% (34-65) | 50% (29-72) | 1% | 0% |
| decent | 69% (55-82) | 76% (57-91) | 53% | 53% |
| good | 76% (64-87) | 85% (70-97) | 92% | 97% |
| very good | 81% (69-91) | 90% (78-100) | 99% | 100% |
| one founder against the other two | 75% (63-85) | | | |

| Result on the first 30 | What to do |
|---|---|
| both marks met | use its order, then run the exam on 30 new clips |
| 60 to 65% of all pairs | use it only to drop the last clip of each goal; split learners among the rest |
| under 60% | do not use it; screen, then split learners at random |

If the judge is within 5 points of `one_vs_others`, it is about as good as one of you; do not expect more. Two prompts that differ by less than 15 points on 30 clips (10 on 60, 7 on 120) count as equal.

#### 5. Learners take over

1. For the top two clips of a goal, send half of the learners to each, chosen at random. Same practice question afterwards. Count first tries only.
2. Decide the number of learners in advance and do not move learners to the leader early. Remove a clip at once only if it is wrong.
3. Score each clip with `learner_score`: the judge counts like 50 learners and can move a clip 5 points at most [our choice]. For the goal average use 0.55 until 20 learners have answered.

| Real gap in right answers | Learners needed per clip |
|---|---|
| 30 points | 40 |
| 20 points | 95 |
| 15 points | 171 |
| 10 points | 389 |
| 5 points | 1,566 |

With few learners you will only spot bad clips, not small differences. That is normal.

#### 6. Which finder next, and when to stop

- Best record first; every fifth read goes to the finder read least. A good read gave at least one clip that passed the screen.
- Start each concept with the finder's record from earlier concepts of the subject, counted as 4 reads [our choice]. Simulation: 4.06 to 4.39 good videos in 10 reads.
- Two equal guesses: read the one you know less about.
- Stop when every goal has 3 passing clips, or at 10 reads.

#### 7. Code (Python 3.11, standard library, tested)

`ask(first, second)` is your own function: it sends the pair prompt and returns the "winner" field.

```python
import re
from collections import defaultdict
from itertools import combinations

### ---------- 1. screen one clip ----------
def plain(text): return " " + " ".join(re.findall(r"\w+", text.lower())) + " "

def screen(answers, transcript):
    """answers = {question: {"score": 2, "quotes": [["02:13", "exact words"], ...]}, ...}.
    A score without a real quote becomes 0. Gives (keep the clip?, checked scores)."""
    said, checked = plain(transcript), {}
    for q, a in answers.items():
        real = [w for t, w in a["quotes"] if len(w.split()) >= 3 and plain(w) in said]
        checked[q] = a["score"] if real or q == "focus" else 0
    keep = all(checked.get(q, 0) > 0 for q in ("correct", "steps", "questions", "level"))
    return keep, checked

### ---------- 2. compare clips of one goal ----------
def judge_pair(ask, a, b):
    """ask(first, second) must return "first", "second" or "tie".
    Gives (score for a, flipped). A win counts only if both orders agree."""
    one, two = ask(a, b), ask(b, a)
    if one == "first" and two == "second": return 1.0, False
    if one == "second" and two == "first": return 0.0, False
    return 0.5, one == two and one != "tie"

def rank_goal(ask, clips):
    """Every pair, both orders. Gives ({clip: share of games won}, share of pairs that flipped)."""
    won, flips, pairs = defaultdict(float), 0, list(combinations(clips, 2))
    for a, b in pairs:
        s, flipped = judge_pair(ask, a, b)
        won[a] += s; won[b] += 1 - s; flips += flipped
    games = len(clips) - 1
    return {c: won[c] / games if games else 0.5 for c in clips}, flips / max(1, len(pairs))

### ---------- 3. golden set ----------
def places(order):
    """One founder's clips of one goal, best first. The best clip gets the most points."""
    return {c: len(order) - 1 - i for i, c in enumerate(order)}

def agreement(judge, people, goals, clear=False):
    """judge = {clip: score}, people = [{clip: points}, ...], goals = {goal: [clips]}.
    Share of same-goal pairs that the judge puts in the founders' order.
    clear=True uses only pairs on which all founders agree. Gives (share, number of pairs)."""
    points = n = 0
    for clips in goals.values():
        for a, b in combinations(clips, 2):
            gaps = [p[a] - p[b] for p in people]
            if sum(gaps) == 0: continue
            if clear and not (all(g > 0 for g in gaps) or all(g < 0 for g in gaps)): continue
            side = (judge[a] - judge[b]) * sum(gaps)
            points += 1 if side > 0 else 0.5 if side == 0 else 0
            n += 1
    return (points / n if n else 0.0), n

def one_vs_others(people, goals):
    """The mark to beat: each founder checked against the other two, averaged."""
    marks = [agreement(p, people[:i] + people[i + 1:], goals)[0] for i, p in enumerate(people)]
    return sum(marks) / len(marks)

def mean_spearman(people, goals):
    """1 = same order, 0 = no link. For full orders without ties."""
    out = []
    for clips in goals.values():
        n = len(clips)
        for p, q in combinations(people, 2):
            out.append(1 - 6 * sum((p[c] - q[c]) ** 2 for c in clips) / (n * (n * n - 1)))
    return sum(out) / len(out)

### ---------- 4. learners take over ----------
def learner_score(win_share, right, shown, goal_average):
    """The judge counts like 50 learners and can move a clip only 5 points up or down."""
    start = goal_average + 0.10 * (win_share - 0.5)
    return (start * 50 + right) / (50 + shown)

### ---------- 5. which finder to read from ----------
def next_finder(now, before, reads_done):
    """now, before = {finder: [reads, good reads]} in this concept / in earlier concepts of the
    subject. Leave out finders with an empty queue. Every fifth read goes to the one read least."""
    if (reads_done + 1) % 5 == 0: return min(now, key=lambda f: now[f][0])
    def chance(f):
        usual = (before[f][1] + 1) / (before[f][0] + 2)
        return (now[f][1] + 4 * usual) / (now[f][0] + 4)
    return max(now, key=chance)
```

Example of a golden-set check
```python
goals = {"g1": ["a1", "a2", "a3"], "g2": ["b1", "b2", "b3"]}        # you will have 5 goals x 6 clips
p1 = places(["a1", "a2", "a3"]) | places(["b2", "b1", "b3"])        # founder 1, best first
p2 = places(["a1", "a3", "a2"]) | places(["b2", "b1", "b3"])
p3 = places(["a1", "a2", "a3"]) | places(["b2", "b3", "b1"])
people = [p1, p2, p3]
print(mean_spearman(people, goals), one_vs_others(people, goals))   # founders' check
judge = {}
for goal, clips in goals.items(): judge |= rank_goal(ask, clips)[0]
print(agreement(judge, people, goals))                              # needs 0.65
print(agreement(judge, people, goals, clear=True))                  # needs 0.75
```

Files (temporary folder, so copy what you want to keep): (temporary folder)/research/science/scripts/recipes.py and (temporary folder)/research/science/scripts/test_recipes.py (the code above and its checks, all passing), and (temporary folder)/research/science/scripts/ranklib.py (Bradley-Terry with a prior, only needed if you ever skip pairs).
