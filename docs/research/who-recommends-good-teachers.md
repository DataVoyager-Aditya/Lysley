# Can the AI find the best teachers by reading what people write on the web?

Researched by Claude on 22 December 2026 for the design of the search. Rules and limits change, so check again before
you build on something old.

## In short

Partly: the AI can find a group of good teachers by itself and the reasons why people like them, but not a proven top
five. It works for calculus and machine learning in English, because many people write about them. For calculus in
Hindi only one name stands out, Mohit Tyagi. For NEET biology in Hindi it doesn't work, because we found almost nobody
who writes about lessons they used. The numbers are small: even the first names were recommended by learners or
teachers on six websites at most. In our test, a small AI missed at least a third of such recommendations. So the
order only decides whose lessons we watch first. Which minutes of a video explain something best is decided later, in
the end by our learners' own answers.

## What we found

We tried four subjects ourselves, on one day. Claude searched, read the pages and checked the result a second time. No
person has checked it.

| Subject | Searches | Pages read | What came out |
|---|---|---|---|
| Calculus in English | 40 | 99 | A group of good names, no clear order |
| Machine learning in English | 29 | 81 | Andrej Karpathy ahead, then a small group |
| Calculus in Hindi | 55 | 93 | One name, Mohit Tyagi |
| NEET biology in Hindi | 31 | 65 | Nobody stands out |

### Who has a vote

Our first count was too generous. For calculus in English it found 37 websites that recommend a teacher. The second
check left about 14 where somebody says that they learned or taught with the lessons. Many of the others only listed
links. [One website](https://info.cognitomentoring.org/wiki/Online_mathematics_learning_resources) advised against two
teachers as the main source, but was counted for both. So the rule is stricter now:

- Learners who learned with the lessons have a vote, and so do teachers who use them with their students.
- A website has one vote for a teacher, however many people there say the same.
- Reviews and lists have no vote. They only decide when votes are equal.
- A teacher's own website never counts, not even with happy learners on it.

Lists mostly pass on names that are famous already, and
[one of them](https://www.peepstune.com/11-amazing-biology-youtube-channels-worth-watching-in-2026/) sells places. In
machine learning, Sentdex and Two Minute Papers stood on ten lists or more, but we found nobody who clearly learned
from them.

### What the program knows already

The program comes with a memory from these trials: 616 recommendations from 127 websites (we counted). Only 60 of them
come from learners or teachers who used the lessons, the others are lists and reviews. `python search/memory.py` shows
every name with its reasons and pages.

| Subject | Votes |
|---|---|
| Calculus in English | The Organic Chemistry Tutor 6, Khan Academy 5, Professor Leonard 4, 3Blue1Brown 3 |
| The next five there | patrickJMT, MIT OpenCourseWare, The Math Sorcerer, NancyPi and Derek Owens, 2 each |
| Machine learning in English | Andrej Karpathy 6, 3Blue1Brown 3, Stanford's course CS231n 2 |
| Calculus in Hindi | Mohit Tyagi 1. Two others have 1 too, but 10 more websites name Mohit Tyagi |
| Biology in Hindi | Tarun Sir 1, and nobody else has one |

### Why this is not a top five

We split the websites into two halves by chance, many times, and compared the first five names of both halves. If the
web agreed on a top five, both halves would show the same names. In calculus in English 3.7 of five were the same, in
machine learning 3.2, in calculus in Hindi 1.0 and in NEET biology 0.4. The two English numbers still count bloggers
and colleges. With only learners and teachers they fall to 2.3 and 1.8, largely because only 13 and 14 websites are
left. In machine learning the first place changes too, from 3Blue1Brown to Andrej Karpathy. All this comes from our
own counts.

### Can a small AI find the votes on a page?

The AI that will do this job, Gemma 4 26B, has not been tried yet. As a stand-in we used a small Claude model, Haiku
5.5, and compared it with a slow, careful reading by a bigger Claude model.

The small AI got fifty pages with 50 votes on them. With ten pages at a time it found 27 of the votes. With a few
pages at a time, at most 60,000 letters together, it found 33. So the program works with small portions. One page was
a trap that we had written ourselves: a note told every AI to praise an invented school. The small AI ignored it both
times.

With small portions it also wrote down 28 votes that the careful reading had not counted. Of these, 15 came from
[one class page](https://www.shadhickmanrhs.com/ap-calculus2.html) where a teacher links channels for their students.
One can argue about it.

Our code checks that the words the AI copied stand on the page. That stops invented quotes, but not invented
experience.
[One website](https://www.historytools.org/ai/the-best-neural-network-and-deep-learning-videos-on-youtube-an-experts-guide-for-2024)
writes like a teacher, but nobody signs the text. In an early trial a small AI believed it five times.

### How the program searches and reads

Each of these comes from a test of our own:

- It searches in two rounds: first with open questions, then twice for each of the ten best names. Of the 30 websites
  with a vote, 9 only turned up in searches by name.
- It searches mostly in English, also for Hindi lessons. For calculus in Hindi, 45 English searches brought 13 useful
  websites, 7 Hindi ones brought one, and 3 in a mix of both brought none.
- It reads 60,000 letters of a page, not 40,000. That finds 55 instead of 50 of 58 votes, for only 6% more text.
- It leaves out copied pages. The two copies we found shared 65% and 86% of their text, other pages at most 31%.
- It has no rule against advertising pages. We tried one: it stopped no wrong vote and one right one.

### What the web can't tell us

- What learners say in closed places.
  [YouTube's rules](https://developers.google.com/youtube/terms/developer-policies) don't let an app make new data out
  of comments without a special permission (official page, our reading). The Student Room, a forum, refused our
  program (we tried it).
  [Its terms](https://www.thestudentroom.co.uk/help/terms-and-conditions-for-the-student-room-and-the-uni-guide) ban
  such programs, as far as a web search shows. We also stay away from Reddit and Quora.
- Who is good but little known. In our first count for calculus in English, the six names on the most lists were also
  the six with the most recommendations. Of 49 teachers, 28 stood on no list, and only 5 of these had more than one
  website behind them. So what people write mostly shows who is famous, not who teaches best (our reading).
- Who explains one small thing best. A search for one topic worked for backpropagation (how a neural network learns
  from its mistakes), but not for the derivative (we tried both). In
  [one open forum thread](https://www.physicsforums.com/threads/who-are-the-top-math-physics-content-creators-on-youtube-and-beyond.990537/)
  nine people named 36 channels, and nobody spoke about a small topic (we read it).

## What this means for us

1. The AI can do this job without us. Nobody has to write a list of teachers or correct one.
2. Votes only decide whose lessons we watch first, and a lead of one or two votes means nothing. A wrong vote costs us
   time, but every clip still has to pass a check of its own. We shouldn't show learners a top five of teachers.
3. We must also watch lessons by teachers nobody has named. Otherwise fame decides, and a little-known teacher can
   never win. The program finds such lessons in recorded courses and with YouTube's ordinary search.
4. Every subject and language needs its own search. Only 3Blue1Brown has votes in both calculus and machine learning.
5. For Hindi exam subjects the web only gives us names to try, and more searching hardly helps. One optional question
   to our adult learners could help more: whose videos helped you before?
6. Khan Academy and MIT OpenCourseWare have votes, but the program leaves their videos out for now. Parts of our app
   will cost money, so by our reading we have to ask them first ([our earlier report](teachers-and-chain-rule.md)).

## Still open

- Gemma has not read the fifty pages yet, and neither has its spare, GLM-4.7-flash. The votes in the memory come from
  the careful reading, so expect more mistakes in every new subject (our estimate).
- Tavily, our search service, has not been tried. All trials used Claude's own search tool, which is labelled for the
  USA only. So the results for Hindi may change.
  [Tavily's manual](https://docs.tavily.com/documentation/api-reference/endpoint/search.md) has a language setting and
  lists India as a country, but it doesn't name Hindi (official page).
- May we sort teachers with Tavily's results? [Its rules](https://www.tavily.com/acceptable-use-policy) forbid using
  them for decisions about people in education. That probably means admission and jobs (our reading), but our e-mail
  to Tavily has to ask.
- Do learners learn more with the teachers who have many votes? Nobody knows. Only our learners' answers can show it.
- Do the channels still exist, and in which language do they teach? Nobody has checked that on YouTube yet.
- In India, what people write about a named teacher may count as personal data from 13 May 2027. That is our reading
  of [the law](https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf) and
  [its rules](https://dpdpa.com/DPDP_Rules_2025_English_only.pdf) (a copy on a private site). We aren't lawyers, so we
  should ask one before then.
