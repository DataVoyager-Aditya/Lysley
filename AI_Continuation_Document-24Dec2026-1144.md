# PROJECT CONTINUATION DOCUMENT
## Session 6 — 24 December 2026

*Covers the work from 22 December (after the previous handoff) to 24 December 2026. The project has no official session numbers; the previous handoff called itself session 5.*

**Three things to know first**

1. The previous handoff, `AI_Continuation_Document-22Dec2026-1121.md`, is out of date for the search. Hand-picked channels, a golden set ranked by founders, "read only the top five" and "no Reddit text goes to a model" were all replaced. **`search/DESIGN.md` is the current design.**
2. Step 1 of the search and the exam for the AI judge are coded and tested, but only against stand-ins. **No API key exists, so nothing has ever run against a real service.**
3. The user calls the search "search intelligence". The latest directive says "self intelligence part". I read that as the same thing (inferred, not confirmed).

---

### 1. PROJECT IDENTITY

- **Project Name:** Lysley
- **What This Project Is:** A web app that turns "I want to learn X" into a full course for one person. It takes the best parts of different full YouTube videos and plays them back to back so that they feel like one long video, adds matching notes and practice, and changes the course as the learner goes.
- **Primary Objective:** A private beta with 20 students and every MVP feature working. The plan puts it at about week 53 (an estimate; no start date is recorded). Current sub-goal: finish coding the search intelligence.
- **Strategic Intent:** Rank explanations by whether learners at that level understood them. Anyone can copy finding videos; nobody can copy the results data without the learners. The business sells the app's own work (practice, notes, adapting), never access to videos.
- **Hard Constraints:**
  - The AI does everything. No step may need manual work from the founders (no lists, no ranking clips, no reading pages).
  - Free tools only while building. No paid Anthropic API in the product.
  - YouTube: official API and official embedded player only. No downloading, merging, scraping or yt-dlp.
  - YouTube: watching stays free and nothing may stand in front of a video (Developer Policies III.F.3). Selling the app itself is allowed (III.G).
  - YouTube: no number that ranks videos may be made from its data, such as likes, views or comments (III.E.4.h). Its data is kept 30 days at most; our code deletes it after 10.
  - Everything discussed is in the MVP. Never say "v2" or move a feature to "later".
  - Learner data never goes to Gemini's free tier. Gemini may not be used in an app that under-18s are likely to use.
  - NC and ND licences count as all rights reserved.
  - The three founders are learning the stack, so they must be able to follow and explain the code.

### 2. WHAT EXISTS RIGHT NOW

- **What is built and working** (tested with stand-ins only):
  - **Search step 1, "find"**: `search/candidates.py` and its modules. 3,240 lines of Python without the tests, standard library only. **246 tests pass (run today).**
  - **The judge and its exam**: `cards.py`, `damage.py`, `judge.py`, `exam.py`.
  - **Opinions**: `opinions.py` looks up what people say about teachers on Reddit, Hacker News and Stack Exchange, through Tavily's short texts.
  - **The AI's memory**, `search/memory.db`: 616 recommendations for 216 teachers from 127 websites (calculus en/hi, machine learning en, biology hi), 1 concept (the chain rule), 20 goal cards, 80 exam clips (40 en, 40 hi).
  - **Documents**: `search/DESIGN.md`, `search/README.md`, `docs/letters.md` (4 letters ready to send), `docs/research/` (12 reports with sources).
  - **The landing page** at https://lysley.vercel.app (not touched or re-checked this session).
- **What is partially built:**
  - Step 3: the judge exists, but only `exam.py` calls it. Nothing judges real clips.
  - Goal cards hold `knows, steps, task, solution, answer, mistake`. The design also wants a level, the words no teacher can avoid, and two test questions with answers.
  - The waitlist: page, table and rules exist (`supabase/schema.sql`).
- **What is broken or blocked:**
  - No `search/.env`, so no real run. The founders make the keys: YouTube, Cloudflare, Tavily.
  - Watching YouTube videos with Gemini waits for YouTube's written answer. The form needs a website, a privacy policy and a demo first.
  - Tavily's letter should be sent and answered before its key is used.
  - The live waitlist saves nothing: the Supabase `url` and `key` in `site-draft/index.html` (line 934) are empty.
- **What has NOT been started yet:**
  - Search step 2 (watch), the rest of step 3, step 4 (teach: order, joins, player), step 5 (learn from answers), and the daily timer.
  - All other product code: lanes B to E, FastAPI server, Next.js pages, notes, practice, uploads.
  - Privacy policy, terms of use, licence matrix, takedown route.
  - Version control. The folder is not a Git repository.

### 3. ARCHITECTURE & TECHNICAL MAP

- **Tech stack / tools / platforms:**
  - Search: Python 3.11.0, standard library only, SQLite, Windows 11.
  - Planned for the app: FastAPI, Next.js with TypeScript, Supabase. The site is on Vercel, whose free plan is for non-commercial use.
  - The user's laptop: 15 GB RAM, RTX 3050 with 4 GB, Node 24, uv, git, gh, Vercel CLI. No ffmpeg.
  - Claude's notes about the user and the project: `C:\Users\Lenovo\.claude\projects\C--Users-Lenovo-Desktop-Lysley\memory\` (loaded by itself in Claude Code; start with `MEMORY.md`).

- **Key data structures, tables, files, or repos** (all paths inside `C:\Users\Lenovo\Desktop\Lysley\`):

| File | What it does |
|---|---|
| `search/DESIGN.md` | The design of all five steps. Read it before any search work |
| `search/README.md` | How to make keys and run things; order in which to read the code |
| `search/candidates.py` | The command for step 1. `line_up` is the main flow |
| `search/understand.py` | Wish → concepts → goals, test titles, word lists, course searches |
| `search/scout.py` | Reads web pages and notes who recommends which teacher |
| `search/opinions.py` | Discussion threads per teacher: praise, warning or neither |
| `search/finders.py`, `filters.py` | Three ways to find videos; yes/no checks with a reason |
| `search/cards.py`, `damage.py`, `judge.py`, `exam.py` | Goal cards, damaged clips, the judge, the judge's exam |
| `search/brain.py`, `websearch.py`, `youtube.py` | One file per outside company: Cloudflare, Tavily, YouTube |
| `search/web.py` | The only way online. Allows three hosts, no redirects, size limits |
| `search/memory.py` + `memory.db` | Ours, kept for good: `concepts, thoughts, teachers, recommendations, scouted, pages_read, threads, threads_looked, threads_removed` |
| `search/store.py` + `data/library.db` | Borrowed from YouTube, deleted after 10 days: saved answers, queues, turns |
| `search/tests/` | `fakes.py` (strict stand-ins for the services), `school.py` (make-believe AI for the exam) |
| `docs/pipeline-plan.html` and `C:\Users\Lenovo\Desktop\Lysley-pipeline-and-learning-plan.pdf` | The product plan. Its section 9 lists the 12 features that set Lysley apart |

- **How the system works end-to-end:**
  1. A wish such as "chain rule" is split into concepts, and each concept into 16 to 29 small goals. *(built)*
  2. The AI writes 12 web searches, reads the pages and notes who recommends whom. Then 2 more searches for each of the ten best names, and 2 in discussions. Our code checks that every quote really stands on the page. *(built)*
  3. Votes order the teachers: one vote per website, only from people who used the lessons. Other websites, then discussions, break ties. *(built)*
  4. Three finders collect videos (inside trusted channels, inside whole courses, ordinary search). Filters throw out unusable ones with a reason. Three queues are saved. *(built)*
  5. Gemini watches videos and notes which minutes teach which goal, until each goal has 3 good clips or 4 chosen videos brought nothing. *(designed)*
  6. The judge checks each clip against the goal's card, then compares good clips in pairs, each pair in both orders. *(judge built, not wired)*
  7. The course joins the best parts in one player. If a join fails: move the cut, swap the part, add a glossary line, add a missing part, and only then show 2–3 bridging sentences. *(in the plan)*
  8. Learners' answers overrule the AI's choice: 60% see the favourite, 40% a random one of the three best. *(designed)*

- **Naming conventions or standards in use:**
  - Simple English in names, comments and documents. One-word module names, functions that read like sentences (`where_it_says_so`). Lines up to about 130 characters.
  - "The AI watches", not "reads", for videos. Say "course" and "parts of videos" to the user, not "clips".
  - Keep the design's word "goal" for one small thing to learn. Languages are `en` and `hi`. Concept ids look like `calculus/chain_rule`.
  - Every AI question goes through `brain.think(task, form, check, quickly, only)`; every finished thought is saved with `memory.remember(about, answer, model)`, so a cut-short run continues where it stopped.
  - Tests: `python -B -W error -m unittest discover search` from the project root (about 20 seconds).

- **External dependencies:**

| Service | Job | Free limit |
|---|---|---|
| Cloudflare Workers AI | Thinking and reading. Gemma 4 26B, spare GLM-4.7-flash | 10,000 units a day |
| Tavily | Web search | 1,000 searches a month |
| YouTube Data API | Finding videos | 100 searches a day, plus 10,000 other calls |
| Gemini API | Watching videos (not coded) | 8 hours of YouTube video a day. The YouTube-link feature is a preview and free of charge today; Google says prices will probably change |

### 4. RECENT WORK — WHAT JUST HAPPENED (HIGH PRIORITY)

- **What was worked on in this session:**
  1. Designed the search intelligence in five steps and coded step 1.
  2. Built the judge and its exam ("Build the exam").
  3. Added Reddit, then Hacker News and Stack Exchange, as `opinions.py`.
  4. Measured what every API costs and tested ways to save. Nothing of that is built.
  5. Answered business questions: price, paid plan, what may be charged for, Western markets, YC and funding. No project file was changed for these, except one corrected cost line in `docs/research/free-ai-and-web-search.md`.

- **What decisions were made and WHY:**

| Decision (by the user unless marked) | Reason |
|---|---|
| The AI finds teachers, watches, judges and picks. No founder lists or rankings | "We are making an intelligence". Three people's hand work doesn't scale |
| Free models only: Gemma 4 at Cloudflare thinks, Tavily searches | "anthropic api is paid". Gemini does not think for us, because Google bars it from apps that under-18s are likely to use |
| One best part per goal, chosen by the AI | The user's rule. A judge must pass an exam first (Claude), because models overlook missing steps |
| No length limit: about 5–6 hours for a medium concept, 12 for a very hard one; learners may choose a length | A course is as long as its goals need |
| Everybody may join; under-18s need a parent's consent | Two doors, adults first (Claude), because of Gemini's age rule and India's law from 13 May 2027 |
| The question after a part is paid, like all practice | "We are not running a charity". It never blocks the next video, because YouTube forbids that |
| Reddit, Hacker News and Stack Exchange are in | The user was angry when they were left out. Route: only Tavily's short text goes to the AI; we keep link, verdict and day. Tie-breaker only |
| YouTube comments are dropped for good | The user dropped them after hearing that YouTube forbids API users to scrape them (III.E.6). Don't bring them up again |
| No tutor chat | On 24 December Claude had invented one for the paid plan. The user rejected it. The plan mentions "the tutor" once and never designs one |
| It is a course made of the best parts of several full videos, joined into one long one | Confirmed by the user on 24 December in their own words. It matches the plan |
| A monthly subscription may not cost more than $15 | The user's cap |

- **What changed in the system:** the folder `search/` is new, and so are `docs/letters.md` and `docs/research/`. The plan (HTML and PDF) was **not** edited; `DESIGN.md` lists where it differs.

- **What was discussed but NOT yet implemented:**

  **A. The next code. Order recommended by me, not yet agreed with the user:**
  1. **Finish the goal cards** (level, words no teacher can avoid, two test questions with answers). Needs no permission from YouTube and can be tested with stand-ins. **Start here.** Watch out: the 20 cards in `memory.db` are the base of the 80 exam clips. Add the new parts as separate remembered thoughts instead of changing `CARD`, `CARD_FORM` or the card's `about` text, or the exam loses its material.
  2. **The watcher** (step 2): one new file that alone talks to Gemini. It notes the minutes for each goal and what is said and shown, picks the next video by the goal with the fewest good clips, and stops by the rule in `DESIGN.md`. A second model must find planted wrong lines. Build it against stand-ins. Do not run it on YouTube links before YouTube says yes; try it on openly licensed lessons from DIKSHA, India's public school platform, once a Gemini key exists. Check the licence label of each lesson (CC BY or CC BY-SA only) and leave out NCERT's own lessons and Khan Academy copies: `docs/research/other-video-hosts.md` says why. Files from teachers never go to Gemini's free plan. Gemini's host must be added to `ALLOWED_SITES` in `web.py`.
  3. **The rest of step 3**: check, compare, keep the three best, one hidden exam question in ten jobs, alarms.
  4. **The daily timer** and the AI's own list of courses to prepare.
  5. **Step 4** (which concepts a concept needs, level questions, joins, player), then **step 5**.

  As soon as the user has put the Cloudflare keys into `search/.env`, run `python search/exam.py` first: it needs no YouTube, no Tavily and no permission, and it shows whether the free models can judge at all. `DESIGN.md` ("What we try first with real keys") has the full list.

  **B. Cost savings** (tested on 24 December, offered, no answer yet). Estimates without real keys:

| Now | After | How |
|---|---|---|
| 52 Tavily searches per new subject (78 if the AI's units run out once) | about 41 | Keep page texts until a subject is finished, then delete them (**change the Tavily letter first, it says we keep none**); look up discussions only for teachers who are level, others when their part is used; skip teachers we may not use yet |
| about 9,300 AI units per subject | about 5,100 | Send only the useful half of each page; leave out "why" and "link" for lists |
| 15 YouTube searches per concept | 5 | List a channel's uploads once and reuse the list |
| Gemini about $1.36 per concept if it charged | about $0.33 | One picture every 10 seconds, half-price mode; watch each video once for all its concepts |

  Tested and rejected, don't offer again: a second search per name only after a hit (hurts Hindi teachers), skipping the AI for known wishes (picks the wrong subject), fewer ordinary YouTube searches, a one-sided comparison inside `judge.compare` (a useless judge would pass the exam).

  **C. Business proposals by Claude, none confirmed:** ₹299 a month or ₹1,999 a year in India, $9.99 or $49.99 elsewhere. Free: all videos of finished courses, notes and practice for the first concept. Paid: notes and practice everywhere, 30 written answers checked by AI a day, one brand-new course a month. Charge for *building* a course, not for watching. Start with college students (18+) in India and the US. Prove it with one exam course before pitching to YC (deadline 22 February 2027, 8pm Pacific).

- **Open threads or unresolved questions:**
  - Will YouTube allow Gemini to open its videos for this, and may we keep the AI's notes? This matters more than any other answer. If no, only lessons from teachers who agree and openly licensed ones remain.
  - The user has "few more ideas" and will tell them. Ask before fixing the paid plan.
  - Unanswered by the user: the prices, the paid plan, the savings, the YC deadline, and whether to add a question about charging for course-building to the YouTube letter.
  - Ask the lawyer: is our use of Reddit, Hacker News and Stack Exchange enough within their rules? The pasted "lawyer verdict" of 23 December itself says to ask the lawyer the exact question, so it may not come from a lawyer. Also: may we keep who recommends a named teacher for good under India's law?
  - May the plan (HTML and PDF) be updated to match `DESIGN.md`? Ask first.

- **Still valid from the previous handoff** (its section 4; not needed for the search, needed for notes and written sources): the rules per written source (arXiv, OpenAlex, Substack, Wikipedia and others), the notes pipeline (3–5 sources, no more than about 40% from one, 25-word copy check, public "Built from" block), and the order for getting a transcript. Its section 3 has the planned clip record and table names. Everything it says about ranking videos, the golden set, YouTube comments and Reddit is replaced by `DESIGN.md`.

### 5. WHAT COULD GO WRONG

- **Known bugs or issues:**
  - If the AI's units run out in the middle of a subject, `Scout.read` repeats finished web searches the next day (up to 26 extra). `candidates.py` also starts the discussion searches after a cut-short teacher search and wastes 2.
  - `youtube.py` has `COUNTRY = "IN"`, and `filters.py` says "blocked in India". Videos are only checked for India. That must change before learners elsewhere use it.
  - Queues disappear after 10 days, and nothing watches them yet. Courses with more than about 60 concepts lose their first queues before the last are made.
  - `DESIGN.md` says watching a concept costs about two dollars on a paid plan. Newer sums say about $1.36, and Google charges nothing today.
- **Edge cases to watch for:**
  - Web pages and video text can contain orders to the AI. Always pass them as material, accept only the fixed form, and check quotes in code. Keep these checks.
  - Copied pages must count once. Any "remember finished searches" change must also save the fingerprints of read pages, or copies turn into extra votes. Python's `hash()` changes between runs; use `hashlib`.
  - Hindi has very few votes (one vote decides first place). Test every change in Hindi too.
  - Cloudflare removes models at short notice; the names stand at the top of `brain.py`.
- **Technical debt or shortcuts taken:**
  - No Git. Copy `search/` before larger edits, and ask the user about `git init`.
  - Test data and measuring scripts of this session were in a temporary folder and may be gone. The results are written down here and in `docs/research/`.
  - Step 1 brings only the concept that was asked for, not the ones it builds on.
- **Assumptions being made that could be wrong:**
  - That Gemma reads pages as well as the small Claude model that stood in for it (33–35 of 50 known votes found), and that Tavily really returns Reddit, Hacker News and Stack Exchange threads.
  - How well Gemma splits a wish into concepts is unknown. A trial of that was stopped by a safety filter. Don't repeat the trial and don't change the `WISH` prompt; look at it with the real Gemma.
  - All unit, cost and time numbers are estimates until the first real run.

### 6. HOW TO THINK ABOUT THIS PROJECT

1. **What is the core architectural pattern or design philosophy, and why was it chosen?** Do the expensive work once per concept and reuse it for every learner. The AI proposes and plain code checks: quotes must stand on the page, word lists are tried on titles, a judge must pass an exam. That is because the models are free and weak, and no person checks their work. Every company has its own file, so one that disappears can be replaced in a few lines. Learners' answers have the last word.
2. **What is the most common mistake a new person working on this would make?** Describing or changing the product without rereading its documents. In this session Claude invented a tutor, called it a clips app and forgot the plan's section 9, and the user noticed at once. Second: silently dropping a source because of someone's rules. Look for a clean route first, and say plainly what is out and why.
3. **What looks like it should be refactored or redesigned but intentionally should NOT be? Why?**
   - **No libraries, only the standard library:** the founders have to understand all of it.
   - **The judge asks twice for each pair:** models prefer what they read first.
   - **Two databases:** `memory.db` is ours for good, `library.db` is borrowed and must be deleted. Never mix them.
   - **Discussions only break ties:** the evidence is thin, and warnings about a named person need care.
   - **Khan Academy, MIT OpenCourseWare and NPTEL are filtered out** although many people recommend them: their terms don't fit a paid product until they agree.
   - **Two searches for discussions per teacher:** in a single search Reddit pushes the other two off the list.

### 7. DO NOT TOUCH LIST

- Do NOT refactor stable, working systems without being asked.
- Do NOT redesign architecture unless explicitly instructed.
- Preserve existing naming conventions.
- Maintain previously chosen tradeoffs. They were chosen for reasons documented above.
- Ask before introducing new frameworks, libraries, or dependencies.
- Do NOT edit the plan (HTML or PDF) without asking.
- Do NOT edit or redeploy the landing page while working on the search.
- Do NOT delete or overwrite `search/memory.db`. Copy it before changing its tables.
- Do NOT compute any score from YouTube likes, views or comments, and do not bring YouTube comments back.
- Do NOT run Gemini on YouTube links before YouTube has said yes.
- Do NOT build anything that gets past a platform's block, a paywall or a login. Reddit, Hacker News, Stack Exchange and Quora are never opened by our code.
- Do NOT add steps that need manual work from the founders. Do NOT add a tutor chat.
- Do NOT ask for API keys in chat. The user puts them in `search/.env`.
- Do NOT use the words "v2" or "later" for features. If something adds time, say how much.
- Do NOT create accounts, sign in, or send the letters for the user.
- Work one step at a time and explain new technology in plain words. The user writes casually. When they push back, answer that point first.
- Run one heavy process at a time on this laptop, and send files you clean up to the Recycle Bin.

### 8. CONFIDENCE & FRESHNESS

| Section | Flag | Basis |
|---|---|---|
| 1. Project identity | ✅ HIGH | Plan, `DESIGN.md` and the user's own words from 22–24 December. The week count is an estimate |
| 2. What exists | ✅ HIGH | Files, tests, database counts and the empty Supabase values checked today. The live site itself: ⚠️ not re-checked |
| 3. Search code and files | ✅ HIGH | Built this session, read again today |
| 3. App stack | ⚠️ MEDIUM | Planned, no code behind it |
| 3. Free limits and prices | ⚠️ MEDIUM | Read on official pages on 22–24 December. They change; check before relying on them |
| 4. Decisions | ✅ HIGH | From the user's messages |
| 4. Order of the next code | ⚠️ MEDIUM | My recommendation. The user has only said "now you gonna code it" |
| 4. Cost numbers and savings | ⚠️ MEDIUM | Measured with stand-ins and sums, never with real keys |
| 4. Prices, markets, YC | ⚠️ MEDIUM | Web research of 24 December, checked by a second agent. The conclusions are mine |
| 4. Rules for notes and written sources | ⚠️ MEDIUM | Agreed on 19 December, carried forward, not re-checked |
| 5. Known bugs | ✅ HIGH | Seen in the code or measured |
| 5. How the real Gemma, Tavily and Gemini behave | ❓ LOW | Never tried. `DESIGN.md` lists what to test first |
| 6. How to think about it | ✅ HIGH | Reasoning from this session |
| 7. Do not touch | ✅ HIGH | The user's rules and the platforms' terms |
| How YouTube's rules apply to Gemini and to charging for course-building | ❓ LOW | My reading. YouTube and the lawyer have not answered |
| "Self intelligence" means the search intelligence | ❓ LOW | Inferred from the user's first directive, "design the search intelligence" |
