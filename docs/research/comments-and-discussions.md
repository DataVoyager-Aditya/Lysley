# Where people talk about lessons, and what our AI may read there

Researched by Claude on 22 December 2026 for the design of the search. Rules and limits change, so check again before
you build on something old.

## In short

Most places where learners compare teachers are closed to programs. Among them are Reddit, Quora, the Stack Exchange
sites and the big student forums. YouTube comments are closed too, unless YouTube gives us a special yes. Our AI may
read a few smaller forums, some lists that are free for everybody, and the blogs and course pages that don't say no.
There it finds names of teachers, but hardly any comparisons, and almost nothing about teachers in India. So the web
only tells us whose lessons to look at first, never whose are best. Two buttons in our own app take the place of
comments: learners tell us what is wrong, and what explains it better.

## What we found

"Official" means that we read it on the company's own page, "tried" that we tried or counted it ourselves, and "others
say" that we only know it from somebody else. "Our reading" is our own conclusion. We aren't lawyers.

### YouTube comments

Programs get comments through YouTube's API, its official way in for programs.
[YouTube's rules](https://developers.google.com/youtube/terms/developer-policies) (part III.E.4.h) forbid making new
data out of what the API sends, and they forbid copying the website (official). An AI that uses comments to pick
teachers or to find mistakes makes new data. That is our reading, and a second check agreed.

Taking the comments from the website instead, with a program such as yt-dlp, is no way around it. Part III.E.6 of the
same rules forbids everybody who uses the API to scrape YouTube, directly or indirectly, and to get such data from
others (official, read on 23 December 2026). So copies such as Piped and Invidious are out as well.
[YouTube's terms](https://www.youtube.com/static?template=terms) forbid programs on the website too, without a written
yes (official). It could cost us the API, and without the API we find no videos.

There is [one exception](https://developers.google.com/youtube/terms/derived-metrics-policy), for services that
analyse YouTube. An AI that reads comments is one of its examples. The results may then stay for 36 months, the
comments for 30 days (official). A person has to ask for it in
[a long form](https://support.google.com/youtube/contact/yt_api_form), and YouTube decides. The form speaks of tools
that follow views and trends, so we think that a learning app fits badly. We found no report of anybody who got a yes,
and
[some developers say](https://github.com/Jarrod-Bob/contention/blob/research/youtube-api-enforcement/docs/research/youtube-api-enforcement.md)
that YouTube cut their free daily requests after they asked.

One sign of mistakes is open to us. Creators can write `Correction:` and a time into
[the description of their video](https://support.google.com/youtube/answer/57404). We may read that through the API,
but must delete it or fetch it again after 30 days (official).

### The places

A website can say no in its terms, which are its rules of use. It can also say no in its robots.txt, a small file that
tells programs what they may read. In the table, the name of a place links to our source.

| Place | Open to us? | Why | How we know |
|---|---|---|---|
| YouTube comments | no | new data made from them needs a special yes from YouTube | official, see above |
| [Reddit](https://oag.ca.gov/sites/default/files/Reddit,%20Inc.%20-%20AB%20587%20Terms%20of%20Service%20Report%20%28H2%202024%29.pdf/Reddit,%20Inc.%20-%20AB%20587%20Terms%20of%20Service%20Report%20%28H2%202024%29.pdf) | a few lines, through a search engine | no collecting without a yes; its API [closes in March 2027](https://startupfortune.com/reddit-is-cutting-off-free-api-and-rss-access-while-keeping-google-and-openai-paying/) | official (a copy of 2024), others say |
| [Quora](https://crawlindex.org/bots/claude-searchbot) | no | it shuts out at least one big AI search program | others say; we didn't read its rules |
| [Stack Exchange sites](question-sites.md) | a few lines, through a search engine | an AI tool needs a written yes to collect there | official, see our earlier report |
| [The Student Room](https://www.thestudentroom.co.uk/help/terms-and-conditions-for-the-student-room-and-the-uni-guide), [Careers360](https://www.careers360.com/terms-of-use), [College Confidential](https://talk.collegeconfidential.com/t/terms-of-service/4) | no | their terms forbid programs | only seen in search results |
| [Hacker News](https://www.ycombinator.com/legal/) | a few lines, through a search engine | a business like ours needs their permission to collect there | official |
| [Student Doctor Network](https://www.studentdoctor.net/about-sdn/ai-attribution-license/) | no | a business like ours needs their permission | official |
| [freeCodeCamp](https://www.freecodecamp.org/news/terms-of-service), [fast.ai](https://forums.fast.ai/tos), [Substack](https://substack.com/tos), [LeetCode](https://leetcode.com/terms/), [DEV](https://dev.to/terms), [Goodreads](https://www.goodreads.com/about/terms) | no | no programs, or only for personal use | official |
| Medium, GATE Overflow, Codeforces, GMAT Club, MetaFilter, PaGaLGuY | no | robots.txt says no, mostly to AI | tried |
| Shiksha, ClearIAS, Class Central | no | they refused our program | tried |
| Telegram, Instagram, Facebook, X and others | no | we leave them out to be safe | we didn't read their rules |
| [ForumIAS](https://forumias.com/community/post/detail/YouTube-channels-which-may-help-you-during-your-preparation-1653628196), askIITians, goIIT | unclear | we found no terms, so neither a yes nor a no | tried |
| Blogs, course pages, library pages | site by site | their robots.txt decides; most library pages say no | tried |
| [Hashnode](https://hashnode.com/terms) | in part | its terms allow it, but robots.txt says no to AI training, so we skip it | official, tried |
| Lemmy: [lemmy.world](https://legal.lemmy.world/tos/), lemmy.ca, feddit.org | yes | one visit a minute; lemmy.world is for adults | official, tried |
| [Physics Forums](https://www.physicsforums.com/threads/who-are-the-top-math-physics-content-creators-on-youtube-and-beyond.990537/) | yes | its terms say nothing against programs | official, tried |
| [LessWrong](https://www.lesswrong.com/api/post/dDGLbAzEiAJSodsnH), Mathstodon, Bluesky | yes | robots.txt lets us in; little for us, and Bluesky's search refused us | tried |
| Free lists, such as [awesome-math](https://github.com/rossant/awesome-math) | yes | everybody may use it for anything | official |

A second check confirmed what we say about lemmy.world, Physics Forums, awesome-math and Hashnode. At the other open
places we found no ban, but that isn't a yes. The open forums give us little. Ten searches on Lemmy brought 198
different comments, and none of them mentions the chain rule, our test topic (tried). A thread on Physics Forums names
36 channels, but only 2 of them were named by more than one person. None of the eight Indian exam sites that we
checked is clearly open. Our tests were small, and nobody knows how much the closed places would add.

### How our program asks a website

Tavily, our search engine, sends us the text of the pages. Before our AI gets a page, the program does this by itself:

1. With every search, Tavily gets our stop list of closed places. Their pages then don't come back.
2. For every other page, the program opens the robots.txt of the website, again on every run. It asks with five names.
   The first one stands for every program, because nobody knows our small one by name. The second is Google's AI,
   which is called Google-Extended there: sites that say no to AI usually name that one. The others are three AIs that
   open single pages for people, as ours does: ChatGPT-User, Claude-User and Perplexity-User.
3. One no is enough, and our AI doesn't get the page. The newer signs `ai-train=no` and `ai-input=no` count as a no,
   and so does a refusal or no answer. If a website has no robots.txt, that counts as a yes.

In our trials, 34 of 223 sites were closed to us, by our own count. We need the stop list as well as robots.txt: nine
places let programs in there, although their terms say no (tried).

### What we may keep

Tavily's help pages say that we may
[keep results, links and our own notes](https://help.tavily.com/articles/1612400809-storing-caching-retaining-output)
without a time limit and
[use them in a paid app](https://help.tavily.com/articles/5880393096-permitted-use-customer-applications), even on the
free plan (official). But [its rules](https://www.tavily.com/acceptable-use-policy) forbid collecting by program
unless Tavily allows it. We read the help pages as a yes, and still want it by e-mail before our AI fills its memory.
That yes doesn't open a closed place, because the same rules forbid us to break an agreement with others.

A bare fact, such as who is recommended for what,
[isn't protected by copyright in the US](https://www.copyright.gov/help/faq/faq-protect.html) (official).
[India's Copyright Office](https://copyright.gov.in/Documents/handbook.html) says nearly the same, but we didn't check
that twice. The words of a post can be protected. So our program keeps the teacher, the subject, a reason in its own
words and the link, but no sentences or writers' names.

### Our two buttons under the player

- "Something is wrong here" replaces comments that point out a mistake. Our AI then checks the clip again. We don't
  publish the report, because a wrong remark could harm a teacher.
- "I know a better explanation" replaces comments that send people to another video. The learner pastes a link, and
  that video goes through all our checks.

What learners press doesn't come from YouTube. So YouTube's 30 days don't count for it, and we may keep it. This is
our reading, and a second check agreed. A press is about one clip, and it comes from somebody who is learning just
that. But it is only a hint: in the end, the learners' own answers decide which clip is best.

Nobody has to press a button. [YouTube forbids](https://developers.google.com/youtube/terms/developer-policies) (part
III.F.3) asking for more than a click on play before a video goes on. It also wants a clear note that the buttons are
ours (official). In the door for pupils, we should only count presses and not store whose they are.
[India's data law](https://prsindia.org/files/bills_acts/bills_parliament/2023/Digital_Personal_Data_Protection_Act,_2023.pdf)
will forbid watching the behaviour of anybody under 18, even if a parent agrees (official). That counting is allowed
is our reading.

## What this means for us

- Reddit, Hacker News and Stack Exchange are in, since 23 December 2026, the way the lawyer's verdict describes for
  Reddit. Our program never opens them. The search engine sends links and a few lines, our AI says if they praise a
  teacher or warn about them, and we keep only the link and that verdict (`search/opinions.py`). A risk stays: Reddit is
  [suing a company](https://datapacts.com/cases/reddit-perplexity/) that got its text through others (others say). So
  the numbers stay small, and one command switches a place off.
- We build nothing for YouTube comments or Quora. We also don't get their text from another company or another AI.
  [YouTube's rules](https://developers.google.com/youtube/terms/developer-policies) forbid taking such copies, and
  [Google's terms](https://aistudio.google.com/docs/terms.md) forbid making a list from what Gemini's web search finds
  (official).
- What people write on the web only decides whose lessons our AI looks at first. Famous channels come up most, so
  anything more would be unfair to the others (our estimate).
- The e-mail to Tavily comes before the first search.
- lemmy.world and Mathstodon are for adults only, so our app for pupils must not link to them.
- Both buttons belong in the app from the first day. Until learners press them, the web has to give us the names.
- If we want a closed place one day, we have to write to it and ask. The app works without it.

## Still open

- YouTube: would its special yes cover counting which teachers and which mistakes people name in comments? No page
  answers that. Our form to YouTube doesn't ask it, because the app works without comments.
- Tavily: may we rank teachers with its results? [Its rules](https://www.tavily.com/acceptable-use-policy) forbid
  using them for decisions about people in education. That is probably about things like getting into a school, but we
  should ask in the same e-mail. We also don't know yet how well Tavily finds forums and pages in Hindi.
- Websites we don't know: their terms may say no even if their robots.txt says yes. Our AI could read the terms first.
  That isn't built, and we have to decide if we want it.
- India's data law: it
  [leaves out](https://www.india-briefing.com/news/india-dpdp-act-publicly-available-personal-data-46899.html/) what
  people made public themselves (others say). In our reading, it covers what strangers write about a teacher. Its main
  duties start on 13 May 2027. We should ask a lawyer, and until then we only note what is good about the lessons and
  what kind of page says so.
