# How the search works

The design of the search in plain words. Written by Claude on 22 December 2026. It replaces the first design, in which
founders had to pick teachers and clips by hand.

**The AI does all of it.** It works out what has to be taught, finds good teachers on the web, watches their videos,
throws out bad clips, picks the best one for each goal and puts the course together. Nobody keeps a list of good
teachers, and nobody picks clips by hand. Afterwards, the answers of the learners show it where it was wrong.

## The idea

A video often explains one thing very well and three other things badly. So we don't look for the best video. The AI
splits every concept into small goals, such as "differentiate a power of a whole expression, such as (3x + 1)^5", and
looks for the best minutes for each goal. A course is a row of such clips, from many teachers.

| Step | What the AI does | State |
|---|---|---|
| 1. Find | Works out the goals, finds out on the web who teaches well, lines up the videos | Built. It needs keys to run |
| 2. Watch | Watches the videos and notes which minutes teach which goal | Built and switched on for our own trials. It has never met the real Gemini. Before launch, YouTube should say yes |
| 3. Judge | Throws out bad clips and picks the best one for each goal | The judge and its exam are built. No real model has taken the exam yet |
| 4. Teach | Puts the course together, as long as it has to be | Designed |
| 5. Learn | Lets the answers of learners overrule its own choice | Designed |

## What was decided

| Decision | What the search does |
|---|---|
| The AI does everything | No founder writes lists, picks clips or ranks examples. Even the tests of the AI run by themselves |
| It finds the teachers and remembers them | It reads what learners and teachers write on the web, and keeps for good whom they recommend and why, in `memory.db` |
| One clip for each goal | The learner sees one clip. If it doesn't help, one press brings another explanation |
| The AI decides how much it watches | It watches until each goal has three good clips, or until nothing new turns up |
| The AI picks the best clip | As soon as it has passed its exam (step 3). After that, answers of learners can overrule it |
| No limit on length | A course is as long as its goals need. Learners can choose a time themselves |
| Everybody can learn | There are two doors: adults first, then pupils from 13 on with a parent's checked consent. Younger children stay out, because YouTube's terms ask for 13 |
| Lysley earns money | Questions, practice and notes are paid. Watching stays free, because YouTube forbids charging for it |
| Only free tools | No Claude. An open model by Google does the thinking |

## What is free, and what it costs us instead

| Tool | Its job | Free | Enough for |
|---|---|---|---|
| Gemma 4, an open model by Google, run by Cloudflare | Thinks, reads web pages, judges clips | 10,000 units a day | One new subject a day, or 10 to 20 new concepts, or judging the clips of one to five concepts |
| Tavily | Searches the web | 1,000 searches a month | At most 19 new subjects a month |
| YouTube's API | Finds the videos | 100 searches a day | Five or six concepts a day |
| Gemini, Google's own model | Watches the videos | 8 hours of video a day | One or two concepts a day, until they can open |

So we pay with time. Watching and judging are the slow parts. We estimate that a course with ten concepts can open
after a week or two, and a subject with sixty concepts after a month or two. Until every goal has its three good
clips, it takes about two and a half times as long. A second language takes the same time again.

So the AI has to start early. A timer will start the program every day, and the AI will write the list of courses that
it prepares: first what most colleges teach, then what learners ask for. These two aren't built yet. Until then,
somebody has to type the command.

Every course is prepared only once and is then there for everybody, if YouTube lets us keep the AI's notes. If it
doesn't, the AI has to watch everything again every month. Then the free plans are enough for about fifty concepts
that can just open, or about twenty with three good clips for every goal. When Lysley earns money, paid plans take
these limits away. By our estimate, all the watching for one concept then costs about two dollars with Gemini's
smallest model, and about nine with a better one.

Why Gemini doesn't do the thinking as well: Google forbids it in apps that under-18s are likely to use, and on the
free plan nothing personal may be sent. We found neither rule at Cloudflare. That is also why Gemini only ever works
in the background and never meets a learner.

Free models are weaker than paid ones, sometimes busy, and a free plan can end from one month to the next. So every
company has its own file in our code, a second model is always ready for the thinking, and changing one takes a few
lines. For watching there is no second one: only Gemini can open YouTube links, and Google calls that a preview.
[docs/research/free-ai-and-web-search.md](../docs/research/free-ai-and-web-search.md) has the comparison.

## What we have to ask first

The four letters are ready in [docs/letters.md](../docs/letters.md).

- **Tavily, before the first web search.** Its help pages allow what we do, but two of its rules could also mean that
  we may not. One short email settles it.
- **YouTube, before launch.** Google offers a function with which Gemini watches public YouTube videos, and says
  nothing against using it in an app. But YouTube's rules for apps with a YouTube key say that only its own tools may
  open a video's picture and sound, and that nobody may make new data out of what its API tells us. The two don't fit
  together, and nobody at Google has cleared that up. On 24 December 2026 the founders decided to use the function for
  our own trials. What we risk is the YouTube key: YouTube can switch it off. So we ask before learners see the clips.
  The form wants to see a website, a privacy policy and something to try out, so we send it when we have those.
- **Teachers, at any time.** If a teacher agrees and sends us the files of the lessons, the AI may work with them
  without asking YouTube. These files never go to Gemini's free plan: Google uses what it gets there to improve its
  products, and people may read it. Gemma works with the words of the lesson instead, until we pay for Gemini.
- **Teachers whose website sets limits, before launch.** Khan Academy, MIT OpenCourseWare and NPTEL stay out until
  they agree. The fine print at the end names three more.

If YouTube says no, the AI may only watch lessons from teachers who agreed, and openly licensed ones from other
websites, if their licence allows use in something people pay for. There are few of those. For the chain rule we found
three, made for school, and step 1 doesn't look for them yet. For everything else, learners would get whole videos
from the queues of step 1, and it takes thousands of learners to find out which one helps best. So no other answer
matters as much as this one.

## Two doors

We ask everybody for the month and year of their birth, in a way that doesn't hint at the "right" answer.

1. **18 or older.** The whole product. This door opens first. It also has to look like an app for adults, with
   subjects from college and work, because Google asks who is likely to use the app and not only who signed up. So
   calculus is shown as college maths there, not as class 12. YouTube wants us to show its titles as they are. So a
   video with a school class or a school exam in its title, such as Class 12, CBSE or JEE, waits for the second door.
   In Hindi that is probably most of calculus, so there we start with other subjects.
2. **Under 18.** A parent signs in and agrees. From 13 May 2027, India also wants us to check that this parent is an
   adult, for example with DigiLocker. Two things stay forbidden even if the parent agrees: Gemini, by Google's rules,
   and following what a single child does, by India's law. So pupils get their own address without Gemini, and we only
   count per clip, never per child. We start with 16 and 17, then 13 to 15, and never go below 13.

The second door needs lessons that were prepared without Gemini, or a clear yes from Google. That is the hard part,
because only Gemini can open YouTube links. So this door starts with lessons whose teachers send us their files, and
there will be few of them. A lawyer should look at it before it opens.
[docs/research/learners-under-18.md](../docs/research/learners-under-18.md) has the details.

## What we may keep

| Shelf | What is on it | How long |
|---|---|---|
| Ours, in `memory.db` | What the AI found on the web and worked out by itself. From step 5 on also the counts of learners' answers | For good |
| Borrowed, in `data/library.db` | Everything YouTube's API tells us, and the queues made from it | YouTube allows 30 days. We delete it after ten |
| Borrowed, but renewed (comes with step 4) | The address, title and channel of every clip in a course | As long as we ask YouTube again at least every 30 days |
| The teachers' (comes with step 2) | The files that teachers send us, and what the AI notes about them | Until the teacher says stop. Then we delete all of it |
| Open, in `data/library.db` | What the AI notes about clips in steps 2 and 3, and which videos it has watched | We ask YouTube. Until then it counts as borrowed, so we delete it after ten days too. After a yes, 36 months at most |
| The learners' own (comes with the app) | Name, month of birth, answers, payments | Deleted within 7 days after somebody closes the account, as YouTube wants it. From 13 May 2027, India wants one copy kept for a year. YouTube accepts that, because the law goes first. We lock the copy away and use it for nothing else |

One rule stands above all others: a number that ranks videos may never be made from YouTube's data, such as likes,
views or comments. YouTube forbids it.

One thing is open. From 13 May 2027, India may count what people write about a named teacher as personal data. We only
note what is good about the lessons and what kind of page says so, but the lawyer should tell us if we may keep even
that for good.

## Step 1: find the teachers and their videos (built)

1. **What has to be taught?** You type a wish in your own words. The AI splits it into concepts, and each concept into
   goals: twenty for the chain rule, for example. It also lists the words that titles use for the concept. Our code
   tries these words on thirty titles, good and bad ones, and sends them back if they fail.
2. **Who teaches it well?** The AI writes twelve web searches that lead to people who talk about how they learned. It
   reads the pages and notes who recommends whom, and why. Then it searches twice more for each of the ten best names.
   Our code checks that every recommendation really stands on the page. After 90 days it looks again.
3. **Which videos?** Three finders look on YouTube: inside the channels of the ten most recommended teachers, inside
   whole recorded courses, and with an ordinary search. Videos that we can't use drop out, each with a reason. The
   rest goes into three queues.

**Who has a vote.** Only people who used the lessons: learners, and teachers who use them with their students. Every
website has one vote at most for each teacher. Reviews and lists only decide when votes are equal, because most of
them pass on names that are famous already. The teacher's own website never counts.

**What the memory knows already.** 616 recommendations from 127 websites, found by Claude in our trial runs. Only 60
of them come from people who used the lessons. The others are lists and reviews.

| Subject | Most votes |
|---|---|
| Calculus, in English | The Organic Chemistry Tutor 6, Khan Academy 5, Professor Leonard 4, 3Blue1Brown 3 |
| Calculus, in Hindi | Mohit Tyagi 1, and 10 other websites. The next ones have 1, and one other website |
| Machine learning, in English | Andrej Karpathy 6, 3Blue1Brown 3, Stanford's CS231n 2 |
| Biology, in Hindi | Tarun Sir 1. Nobody else has a vote |

**What the web can't tell us.** It gives us a group of good teachers, not a proven order. Six votes against four means
very little. So the order only decides whose lessons the AI watches first. In Hindi, few people write about their
teachers, and for biology we found almost nothing. That is why there are two other finders: they also meet teachers
nobody has written about.
[docs/research/who-recommends-good-teachers.md](../docs/research/who-recommends-good-teachers.md) shows what we tried.

**What people say in discussions.** The lawyer's plan of 19 December 2026 says that Reddit ships at launch, and the
verdict of 23 December says that our AI may read the short text that a search engine sends. We do the same with Hacker
News and Stack Exchange:

- **Search.** For each of the ten best teachers we search twice, once on Reddit and once in the other two places. Tavily
  sends links and a few lines from each thread. We never open these places. Our own code picks the threads that name
  the teacher and the subject, six at most. The places take turns, so that Reddit doesn't drown the others.
- **Verdict.** The AI says for each thread: praise, a warning, or neither, and if it is sure. We keep the link, the
  verdict and the day, never the text. After 30 days we ask again.
- **Only a nudge.** Praise minus warnings decides when votes and other websites are equal. A verdict that the AI isn't
  sure about doesn't count. A thread can never put somebody in front who has fewer votes.
- **The swap.** One command takes out a thread, and a spare one takes its place. Another switches off a whole place.

Don't expect much from the two new places in school maths. When we looked in December 2026, Hacker News had no tip for
a chain rule video, and most posts on Stack Exchange were questions about a video. Hacker News should help more with
computer science, where its readers are at home.

On the page (step 4), it stands under "What people say", with at most three threads for each concept, and the name of
the place next to each. A Reddit thread opens in Reddit's own frame, only after a tap, and there is always an ordinary
link under it, in case the frame is blocked. The other two get only the link. We don't use the lawyer's other layers:
the Internet Archive, Arctic Shift (a free copy of Reddit) and bought data.

All three places forbid programs to collect from them without a yes, and Reddit is suing a company that got its text
through others. We don't collect there, but nobody has confirmed that this is enough. That is a question for the lawyer
before launch.

**Where the AI may not look.** YouTube's comments, Quora and many student forums are closed to programs, or closed to
programs that earn money. We respect that. Before it reads a page, the program asks the website if an AI
may. [docs/research/comments-and-discussions.md](../docs/research/comments-and-discussions.md) lists who is open and
who isn't.

## Step 2: watch

The command is `watch.py`. One line in `eyes.py` is the switch: with `MAY_WATCH = False`, Gemini opens no video, and the
AI only writes the cards.

**First a card for each goal.** It gives the goal a level, from school to graduate, and says what a learner who starts
with it knows already. It lists the steps of a good explanation, with words that give away each step, and the usual
mistake. And it has a solved task and two test questions with answers. The exam in step 3 uses the same cards, without
the level, the words and the test questions. Two models solve every task and every question without seeing the
answer. If they come to something else, the AI writes a new one, three times at most. After that, the goal counts as
one without a good clip, because a card with a mistake would be worse than none.

**Then the AI watches.** It starts with the first video of each queue. After that it always looks at the goal that has
the fewest good clips, and takes a video whose title promises exactly that goal. About half of the videos come from
YouTube's ordinary search and not from recommended teachers, and every fifth from a channel it has never watched.
Otherwise a good teacher nobody knows would never get a chance. If the search finds a video of a recommended teacher, it
counts as one of theirs. If several videos fit, it prefers a teacher who has no
clip for this goal yet. It watches long lectures in parts of up to 30 minutes, so no video is too long.

For each goal it notes the minutes that teach it, and what is said and shown there. Before a clip reaches a learner,
another Gemini model looks at just these minutes. It gets the notes with three wrong lines mixed in, from another clip
about the same goal if there is one, and has to find at least two of them. Otherwise it didn't care, and a third model
gets a turn. If it calls more than three quarters of the real lines wrong, we also ask the third one before we believe
it. Lines of the clip that it doesn't find in the video are taken out, and then the clip must still have its steps. So
we notice if the first model made something up. The very first clip waits until there is another one.

This catches a model that waves everything through. It doesn't prove that a model has really watched: in our trial, a
clever model that only read the notes found nearly all of the wrong lines. Question 9 below is about that.

**When it stops.** A goal is done when it has three good clips, or when four videos that were chosen for it had
nothing good. More clips for a goal that is done aren't judged any more, unless a learner sent them. If Gemini
answers about other videos but not about one, that one gets one more chance in the next run. After three troubles in a
row the program stops, because then something else is wrong. If three clips of a goal wait for their second look, the AI
looks for no more until they had it. A course goes one concept after the other: first those that never had their turn,
then those that had it longest ago. If the thinking stops for the day, concepts whose cards are ready are still watched.
In our simulation, a concept with twenty goals can open after about 17 videos, with a clip for 18 of its goals, and is
done after about 44. At 15 minutes a video, that is 4 hours of watching to open, and 11 to finish, without the second
look. The rest runs in the background. [docs/research/how-many-videos.md](../docs/research/how-many-videos.md) shows the
sums.

## Step 3: judge

**Check first.** The judge is an AI too. It gets the card and the words of the clip in numbered lines. For each step
it must name the line that explains it, and it must say if a line is wrong. A clip with a missing step or a wrong line
is out. The judge doesn't check yet if a clip needs more than a learner at this level knows, because the exam can't
test that yet either.

**Then choose.** Every new good clip meets the best one so far. The judge sees both without names, twice, once in each
order, because models tend to prefer what they read first. The clearer explanation takes the first place. If the judge
can't decide, the clip wins that gives a reason, shows an example or clears up the usual mistake.

**The exam.** With the right solution in front of it, an AI finds wrong formulas and numbers well. But it may overlook
a missing step: in one study, models overlooked between 6 and 52 of 100 facts that had been taken out. So every judge
takes an exam before it may work. An AI writes 40 good clips, line by line, and says for each line what it is for. Our
own code then damages copies of them: a step cut out, a number changed, the reason missing, praise or chatter added.
For wrong words, the AI also writes down a few slips of the tongue, and our code puts them in. Some clips stay good,
and the judge has to let them through. As the code did the damage, it knows the right answers. There are two marks:

- **Finding damage.** Without this mark, a model may not check clips. If no model gets it, our own code does a simpler
  check: at least one of the words that give away a step has to be in the clip, for all steps but one. Learners get
  these clips in turn, and every new model may try the exam. Until the judge is connected, step 2 uses this check.
- **Choosing between two clips.** Without this mark, there is no favourite. Learners get the good clips in turn, and
  their answers decide.

**The simpler check is coarse.** We tried it on 40 good clips about ten goals of the chain rule, with a small Claude
model in the place of Gemma:

| | English | Hindi |
|---|---|---|
| Good clips that get through | 19 of 20 | 15 of 20 |
| The same, if no step may be missing | 12 of 20 | 4 of 20 |
| Clips about another goal that are thrown out | 91% | 95% |
| Clips with two steps cut out that are thrown out | 50% | 76% |
| Clips with one step cut out that are thrown out | 20% | 54% |

So it finds clips about something else, but it can't replace the judge. That is why one step may be missing: a strict
check would throw out four of five good clips in Hindi.

The exam also has a gap that we know of: an AI that finds every mistake and ignores small talk, but otherwise simply
takes the clip with more in it, would pass.

The exam can't show if an AI picks the explanation from which people learn most. Nobody has shown that yet. That is
why the learners' answers have the last word (step 5).

Every model gets the same exam, for each language and each kind of subject. There are four judges: both of our models,
once answering at once and once thinking first. The cheapest one starts, and the first one that passes gets the job.
With step 3, one in ten of its jobs will be another exam question, so that we notice when a model gets worse. Then it
takes the exam again, and if it fails, the next one gets a turn. This part isn't built yet.

The exam is `exam.py`. It needs nobody's permission and no video, because an AI wrote the clips.
[docs/research/ai-as-a-judge.md](../docs/research/ai-as-a-judge.md) explains the numbers behind it.

## Step 4: teach

- **As long as it takes.** By our estimate a goal takes about three minutes, so a concept with twenty goals takes an
  hour. Hard concepts build on others. The AI notes which ones each concept needs, and the course teaches those that
  the learner doesn't know yet. So a medium concept that needs five others takes about six hours, and a very hard one
  that needs eleven others takes twelve. Step 1 can't do this yet: a wish for one concept brings only this one.
- **Or as long as you like.** A learner can choose a time. Then the goals come first that others build on, and the app
  says what it had to leave out.
- **At the right level.** A few questions at the start show what a learner knows, as in the plan. Then the course has
  the goals for this level, and with them the clips.
- **Another explanation.** One press brings the next best clip, from another teacher if there is one. When a course
  has just opened, some goals have only one clip. Then the app says so.
- **The question after a clip is part of the paid practice.** It never stands in the way of the next video, because
  YouTube forbids making people do something before a video goes on.
- **A goal without a good clip** isn't hidden. The app says so, and people who pay get notes for it.
- **A course that isn't ready yet.** The app says so and shows what is ready. The wish goes on the AI's list. On the
  free plans only one or two concepts get ready each day, for all learners together. So this takes days, not minutes.
- **The app says that an AI chose the clips**, that this choice is ours and not YouTube's, and names the teacher under
  each one.

How the clips are joined, the notes and the practice stay as the plan describes them.

## Step 5: learn from the learners

The AI's choice is a good guess. What shows if a clip teaches is whether people can answer the question afterwards.

- Six in ten learners get the best clip so far. The other four get one of the three best, chosen at random. Without
  that, we would never find out that another one is better. Chance also spreads strong and weak learners evenly.
- We keep four counts for each clip: how often our app has shown it, presses on "another explanation", answers, and
  right answers. They belong to the clip, not to the learner, and none of them comes from YouTube.
- At first the AI's opinion counts as much as 25 answers. The more learners answer, the less it matters.
- Two buttons are free for everybody: "something is wrong here" and "I know a better explanation". They bring in clips
  to watch and clips to check again.
- When somebody signs up, we ask one question that they may skip: whose videos have helped you before? That is the
  best source of all, because it brings us real voices that no website has.
- A teacher whose clips help learners most moves up in the memory. The AI then watches this teacher's videos first
  when it prepares a new concept.

If the AI's first choice was wrong, this puts it right, but it takes many learners. In our simulation the truly best
of three clips is in front in 52% of cases at the start, in 64% after 1,000 learners of this one goal, and in 81%
after 10,000. That counts on three guesses: one learner in twenty answers, the AI is right in 65 of 100 pairs, and the
right answers of the clips usually lie about 8 points above or below their average. If it is only 3 points, the best
clip is still only in front in 64% of cases after 10,000.

## How it tests itself

| What could go wrong | What the program does | Built |
|---|---|---|
| The AI makes up a recommendation | Our code looks for the name and the words on the page. If they aren't there, it is thrown out | Yes |
| A page orders the AI to praise somebody | The AI is told that pages are no orders. In our trial runs, a small Claude model ignored such a page. Gemma still has to show it | Yes |
| One page is copied to many sites | Our code compares the texts. Copies count once | Yes |
| The word list throws out good lessons | It is tried on thirty titles first | Yes |
| The free units run out half way | What the AI has read and thought is saved piece by piece. The next day it only reads what is new | Yes |
| One concept of a course fails every time | It goes to the end of the line, so the others still get their turn | Yes |
| The AI notes something that isn't in the video | A second model looks for the wrong lines | Yes, but never tried with the real Gemini |
| The solution on a card or of a test question is wrong | Two models have to reach the same one without seeing it | Yes |
| Three videos can't be opened | The program stops, and leaves them out the next time | Yes |
| Gemini always fails at one video | The other videos go on. It gets one more chance in the next run and is then left out | Yes |
| The judge can't judge | It fails its exam and is switched off | Step 3 |
| The judge never changes its mind | Alarm, if it calls more than half of the pairs equal, or if the first clip stays the best too often | Step 3 |
| A video disappears | Once a week the program asks YouTube if the videos of all our clips still exist and may be shown. If one is gone, the next good clip takes its place. If there is none, the AI looks for a new one | Step 4 |
| People learn little from the AI's favourite | Their answers push it down | Step 5 |

## What is different from the plan

The plan (`docs/pipeline-plan.html` and the PDF) still says the left side. It changes only when the founders say so.

| The plan | Now |
|---|---|
| Founders pick about ten channels for each subject | The AI finds them on the web |
| Founders rank 30 clips by hand to test the AI | Our code writes the exam |
| A founder reads Reddit threads, two or three hours for each course | The AI reads a few lines that the search engine sends, and says praise, warning or neither. Learners read the thread in Reddit's own frame |
| Likes and comments on YouTube show what is good | YouTube forbids scores made from its data. Web pages give the first hint, learners' answers decide |
| Links to single videos count, from universities and forums | The AI notes teachers and not single videos. Only people who used the lessons have a vote |
| The AI looks at the top five videos of a concept | It goes on until each goal has three good clips |
| Very long videos drop out | Nothing is too long. The AI watches them in parts |
| A clip has a level and a style, such as visual or worked example | The goal has a level, and the clip has to fit it. Styles are not in the design |
| Clips also come from Vimeo, Dailymotion and open libraries | Only from YouTube so far. Vimeo and Dailymotion have to agree in writing first |
| A map shows where learners pause and rewind | No map. Only what happens in our own app counts, such as answers and presses on our buttons. India's law forbids the map for pupils, and what the player reports may belong to YouTube's data |
| A course nobody asked for before is ready after a short wait | After some days, on the free plans |
| Gemini does all the thinking | Gemma 4 thinks, and Gemini only watches |
| A parent's consent before a beta at school | Two doors, adults first |

## What we try first with real keys

So far, everything ran with fake copies of these services, because the accounts are yours to open. Claude tries these
things as soon as the keys are there. Nobody has to compare pages by hand.

1. How well does the real Gemma read web pages? In our trials a small Claude model did this job. It found 33 of the 50
   votes that careful readers had found, and wrote down 28 more that they had not.
2. Are its words for titles as good, above all in Hindi?
3. Does it split a wish into the right concepts? We couldn't try this at all.
4. How many units does a new subject really take?
5. How well does Tavily find pages in Hindi?
6. Can Gemini watch only a part of a YouTube video, and does only this part count towards the 8
   hours? If the whole video counts, the second look takes as long as the first.
7. Are the words that give away a step as good when the real Gemma writes them? And how many units do the cards of a
   concept take? We guess 7,000, which is most of a day.
8. How many questions a day does Gemini's free plan give us? Others report 20 for the better models and 500 for the
   small ones, and a concept needs about 35 until it opens.
9. Does the second model really watch? We could also ask it for the second at which each line is said, and compare that
   with the first model. That only works if both give the right times, and nobody can know that before a trial.

## Fine print

- **Order of teachers.** Votes first, then other websites, then discussions (threads with praise minus
  threads with a warning, out of three at most), then the alphabet.
- **Pages.** We read at most three pages of a website, and at most 60,000 letters of a page. Two pages are copies if
  more than half of all groups of eight words in a row are the same.
- **Websites that say no.** Before reading, the program opens a site's `robots.txt`, a file that says which programs
  may read it. It must allow programs in general, the AI of Google, and three AIs of other companies that open single
  pages for people, as ours does. About 45 sites are never asked at all. The terms of most of them say no, others
  refuse programs in another way, and a few we leave out to be safe. Of all other sites, we have read the terms of
  only a few, such as Physics Forums. So if one of them says no only there, the program still reads it.
- **Clips.** A clip is 15 seconds to 20 minutes long. The parts of a long video overlap by six minutes, so that an
  explanation at the border isn't cut in two. If it is longer than that and lies on a border, we may lose it.
- **What the judge doesn't see yet.** If the first model quietly corrects a mistake of the teacher, the second one finds
  that the line is wrong, and we take it out. Then nobody knows about the mistake. When step 3 is connected, the second
  model has to say what the teacher really says there.
- **Channels, search and titles.** Every fifth video from a new channel comes first, then a title that promises the
  goal, then a teacher without a clip for it, then the balance between the search and the other finders. So if only one
  of them has fitting titles, it can be more or less than half.
- **Queues.** At most two videos of one channel stand at the front of each queue. A queue disappears after ten days. If
  the searches of the day ran out before it was complete, the next run finishes it.
  So from step 2 on, the AI lines up the videos of a concept only when it is about to watch them. Today, the command
  for a whole course still lines up as many concepts as the searches of the day allow.
- **Teachers we have to ask.** Khan Academy, MIT OpenCourseWare and NPTEL don't want their videos in something people
  pay for. Until they agree, their videos drop out. Before launch we also write to 3Blue1Brown, Magnet Brains and
  Competishun (Mohit Tyagi's school). Their websites limit what others may do with the lessons, but don't say if that
  counts for YouTube's own player.
- **Views for the teachers.** YouTube [only counts a view](https://developers.google.com/youtube/iframe_api_reference)
  if the learner presses the play button of YouTube's own player. A clip that our page starts by itself, as in the
  plan, brings the teacher none. So step 4 has to choose: one more press for the learner, or no views for the teacher.
- **How learners' answers count.** Expected share of right answers = (25 × the AI's guess + B × buttons + right
  answers) / (25 + B + answers). B is a tenth of how often our app has shown the clip, but never more than ten.
  "Buttons" is the average share of right answers for this goal, minus how much more often than usual people press
  "another explanation" at this clip.
- **When the judge gets an alarm.** If it calls more than half of the pairs equal, or if the first clip it saw stays
  the best in more than six of ten goals, counted over at least 30 goals. With three clips for a goal, about four of
  ten is normal, and with more clips it is less. After an alarm the judge takes the exam again.
- **One computer.** The memory is one file next to the code. Copy it to a second place now and then.
