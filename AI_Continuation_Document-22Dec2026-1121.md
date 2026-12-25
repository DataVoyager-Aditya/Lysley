# PROJECT CONTINUATION DOCUMENT
## Session 5 — 22 December 2026

*The project has no official session numbering. This is the fifth Lysley session in the Claude app's list.*

**Read section 4 before designing anything.** While writing this handoff I found that YouTube's rules forbid part of the ranking design in the current plan. The user has not discussed this yet.

---

### 1. PROJECT IDENTITY

- **Project Name:** Lysley
- **What This Project Is:** A web app that turns "I want to learn X" into a personal course. It finds the best-explained minutes of existing videos, plays them back to back, adds notes and practice, and adapts as the learner goes. It is for students. The team is in India and expects many Indian learners, some under 18.
- **Primary Objective:** A private beta with 20 students, with every MVP feature working. The plan puts this at about week 53. That is an estimate, and no start date for week 1 is recorded.
- **Strategic Intent:** Rank explanations by whether learners at a given level understood them, measured by a check after each clip. Anyone can copy the clip finding. Nobody can copy the results data without the learners. "Search intelligence" is the public positioning.
- **Hard Constraints:**
  - Everything discussed so far is in the MVP. Never label anything "v2" or move a feature to "later". The user has pushed back on this twice.
  - No downloading or scraping of YouTube. Use the official API and the official embedded player only.
  - Watching stays free, and no video is locked behind a quiz.
  - YouTube API data is refreshed or deleted within 30 days.
  - Written sources at launch are Tier 0 (open licence) and Tier 1 (free to read) only. NC and ND licences are treated as all rights reserved.
  - Learner data never goes to Gemini's free tier. Reddit text never goes to any model.
  - Free plans only while building.
  - The three founders are learning the stack as they build, so they must be able to follow and explain the code.

### 2. WHAT EXISTS RIGHT NOW

- **What is built and working:**
  - The landing page, live at https://lysley.vercel.app. Checked today: it loads, and it is identical to `site-draft/index.html`.
  - The plan: a 23-page PDF on the Desktop, with its HTML source in the project.
- **What is partially built:**
  - The waitlist. The form, the ticket and the email-code sign-in are in the page. The database table and its access rules are written in `supabase/schema.sql`.
- **What is broken or blocked:**
  - **The live waitlist saves nothing.** The Supabase URL and key in the page are empty, so sign-ups stay in the visitor's own browser. It is waiting on the user to follow `supabase/SETUP.md` and send the two public values.
  - **Several planned ranking signals are blocked** by YouTube policy (section 4).
  - **No YouTube or Gemini API key exists in the project folder.** Ask whether the user has them. They are needed to run lane A, not to design it.
- **What has NOT been started yet:**
  - All product code: lanes A to E, the player, the planner, the server and every database table except the waitlist.
  - The learner onboarding form. The live page has a waitlist form only.
  - The golden set, the licence matrix, the takedown route and the DMCA agent registration. No video host's terms have been checked except YouTube's.
  - Version control. The project folder is not a git repository.

### 3. ARCHITECTURE & TECHNICAL MAP

- **Tech stack / tools / platforms** (planned; none of it is set up yet except Vercel):
  - Python with FastAPI for scripts and server, Next.js with TypeScript for pages, Supabase for database, login and storage.
  - Gemini API (free tier) for reading videos and text work. Whisper, run locally, for open-licence video.
  - The site runs on Vercel, although the plan names Cloudflare Pages. The plan notes that Vercel's free plan is for non-commercial use.
  - The user's PC: Windows 11, Python 3.11.0, Node 24.14, uv 0.13, git, gh and Vercel CLI 69.5. It has 15 GB RAM and an RTX 3050 with 4 GB. ffmpeg is not installed. Python has no Google, Gemini, web or test packages yet.

- **Key data structures, tables, files, or repos:**

| Path | What it is |
|---|---|
| `C:\Users\Lenovo\Desktop\Lysley-pipeline-and-learning-plan.pdf` | The plan. Source of truth, apart from the corrections in this document |
| `C:\Users\Lenovo\Desktop\Lysley\docs\pipeline-plan.html` | The plan's editable source |
| `C:\Users\Lenovo\Desktop\Lysley\site-draft\` | The live landing page |
| `C:\Users\Lenovo\Desktop\Lysley\supabase\` | Waitlist table and setup steps |
| `scene-blockout\`, `scene-plan\`, `site-pixel\` (same project folder) | Landing page film and design work. Not needed for search |

The planned clip record, one per clip:

```json
{
  "clip_id": "clip_01842",
  "host": "youtube", "video_id": "VIDEO_A", "start": 250, "end": 570,
  "licence": "youtube_standard", "transcript_source": "gemini_youtube_link",
  "concept": "chain_rule", "assumes": ["derivative_basics"],
  "level": 2, "language": "en", "style": "visual",
  "symbols": { "derivative": "dy/dx" },
  "starts_clean": true, "ends_clean": true,
  "rubric_score": 0.86, "judge_rating": 1540, "citations": 7,
  "outcome_score": null, "times_served": 0,
  "recheck_by": "2027-01-13"
}
```

Planned tables: `concepts`, `concept_edges`, `hosts`, `licence_matrix`, `channels`, `videos`, `video_signals`, `clips`, `judgments`, `citations`, `reddit_items`, `sources`, `notes`, `creators`, `takedowns`, `learners`, `mastery`, `courses`, `course_items`, `events`, `uploads`, `templates`.

- **How the system works end-to-end:**
  1. **Lane A (video library)** runs once per concept. It gathers candidate videos, filters them, reads the best few, cuts them into single-idea clips, scores the clips and saves them.
  2. **Lane E (written library)** does the same for blogs, papers, docs and notes. It also supplies video links found in those sources, which lane A counts as citations.
  3. **Lane B (one learner's course)** runs for every learner. It takes the onboarding form, plans the concepts in order, picks the best saved clip for each, checks the joins, plays them, and adds notes and practice.
  4. **Lane C** builds a course from an uploaded document by feeding its concepts through the other lanes.
  5. **Lane D** ties check results back to clips and re-ranks them.

- **Naming conventions or standards in use:**
  - Lanes are A to E, with numbered steps (A1 to A8, B1 to B8, C1 to C5, D1 to D4, E1 to E6).
  - Levels run from 1 (school) to 4 (graduate). Source tiers run from 0 to 3.
  - Table and field names are snake_case. Concept ids look like `chain_rule`. The plan uses British spelling.

- **External dependencies:**

| Service | Limits that matter |
|---|---|
| YouTube Data API | 100 search calls a day in their own bucket, and each extra page of results counts as another call. 10,000 units a day for everything else, at 1 unit per page of videos, video details or comments |
| Gemini API, free tier | Reads public YouTube links directly, up to 8 hours of video a day. Google may use free-tier content to improve its products |
| Google Web Risk | 100,000 free lookups a month |
| Supabase, Vercel, GitHub | Free plans |

### 4. RECENT WORK — WHAT JUST HAPPENED (HIGH PRIORITY)

- **What was worked on in this session:**
  1. A list of 66 source categories for search.
  2. A design for finding and ranking the best videos. The user liked it.
  3. Extending video from YouTube to any host.
  4. Rewriting the plan in place so that all of this is in the MVP, then adding the user's Reddit setup.
  5. Checking YouTube's policy while preparing this handoff.

**New finding: YouTube's rules forbid part of the ranking design.**

The [Developer Policies](https://developers.google.com/youtube/terms/developer-policies), section III.E.4.h, say API clients must not use API data "to create new or derived data or metrics". They give a direct example: likes may not be used to calculate "a score that factors in likes, total views, or any other API Data". There is no exception for internal use. My earlier design recommended exactly that kind of score, and the plan still contains it.

There is an [approval route](https://developers.google.com/youtube/terms/derived-metrics-policy), but the service "must reflect an analytics use case", it requires an audit, and Lysley is a learning app. That page lists custom channel scores, comment sentiment analysis and content tagging as things that need approval. Even with approval, inferring a viewer's age is barred.

| Lane A step | Design in the plan | My reading of the rules |
|---|---|---|
| A1 Concept | Match the request to a concept map with prerequisites | Fine |
| A2 Discover | Gather 200 to 500 candidates: about 10 hand-picked channels per subject, video links found in written sources, tips in comments, 2 or 3 searches with model-written query variants, submissions, and reserved slots for small channels | Mostly fine. Mining comments and judging channel size are unclear |
| A3 Filter | Four host checks (can we embed it, cut it, read it, and do the terms allow it), language and length. Then a metadata score keeps the top 60 | Filters are fine. **A score using likes, views or channel averages is banned** |
| A4 Signals | Tag comments for comparisons, praise, confusion and corrections, note who is commenting, add citation counts, keep 10 to 15 | Citations are fine. **Comment tagging needs approval.** "Class 11 here" comes close to inferring age |
| A5 Read | Read only the top five | Fine |
| A6 Segment | Cut into single-idea clips on sentence boundaries | Fine |
| A7 Score | Grade against a rubric, then a pairwise judge ranks clips per level | Fine, because it uses Gemini's reading and not API data |
| A8 Store | Save the clip and re-check it within 30 days | Fine, if YouTube statistics are not kept past 30 days |

**My recommendation, not yet agreed with the user:** build the ranker only on signals that do not come from YouTube's API: hand-picked channels, citations from written sources, Gemini's reading against the rubric, the pairwise judge, the golden set and, later, learner results. Leave like and comment signals out until the lawyer or YouTube clears them. This leaves one hard design problem to solve first: **how to get from hundreds of candidates to five reads without like or comment scores.** YouTube's own result order, hand-picked channels, citation counts and the hard filters are what remain. Matching titles to concepts with a model is unclear, because content tagging is on the approval list.

- **What decisions were made and WHY:**
  - **Read only the top five videos per concept.** Gemini's free tier reads 8 hours a day. At about 15 minutes per video, reading 20 to 40 videos per concept would allow roughly one new concept a day. Reading five allows roughly six.
  - **Golden set first.** The three founders rank about 30 clips for one concept without seeing any scores. Every ranking change is measured against that set, because otherwise nobody can tell whether a change helped.
  - **Pairwise judging instead of only absolute scores.** The view, from general knowledge, is that models compare two clips more reliably than they score one.
  - **A separate ranking per level.** Worked examples help beginners and can slow down experts.
  - **Reward clips that name and correct a common misconception.** Learners can find a clean explanation clear and still learn less from it.
  - **Any host, through one player adapter per host.** The user wants the best video from anywhere. Each host's official player does the playing, so nothing is copied. When a video is also on YouTube, use that copy, because Gemini can read it by link.
  - **Reddit follows the user's own six-layer plan, with fixes** (below). Do not redesign it.
  - **The plan is edited in place** under the same file name, with no version labels.

- **What changed in the system:**
  - `docs\pipeline-plan.html` was created and the PDF re-rendered twice, on 20 and 22 December. It grew from 12 to 23 pages and from 10 to 12 sprints. Older PDFs are in the Recycle Bin.
  - No product code was written.

- **What was discussed but NOT yet implemented:**

**Build order the user liked,** adjusted here for the YouTube finding:
  1. Pick one concept (the plan's example is the chain rule) and about 10 trusted channels.
  2. Write a candidate finder: channels, playlists, 2 or 3 searches, hard filters, and a quota counter.
  3. Build the golden set.
  4. Read the top five, cut them into clips, and score them with the rubric and the pairwise judge. Compare the result with the golden set.
  5. Extract citations from written sources.
  6. Add learner results and the bandit (a method that keeps trying new clips in proportion to their chance of being best) once learners exist.

  A comment-tagging script was step 3 in the original order. It is on hold because of the policy.

**Getting a transcript, in order:** Gemini reads the YouTube link; the host's own captions through its API; download and transcribe with Whisper if the licence is CC BY, CC BY-SA, CC0 or public domain; the creator provides it; otherwise recommend the whole video uncut.

**Written source rules, agreed on 19 December.** The plan does not list most of these:

| Source | Rule |
|---|---|
| Hacker News, dev.to | Free read APIs. Use |
| Stack Exchange | API for votes. Short quotes under CC BY-SA. Read the data dump's agreement before using the dump |
| arXiv | Metadata and abstracts are CC0. One request every 3 seconds on one connection. Each paper's licence is in the OAI-PMH metadata, and the default licence gives no reuse rights |
| OpenAlex, Crossref | Use. OpenAlex needs a free key, and its published limits conflict. Crossref carries Retraction Watch data |
| Substack | RSS plus the official developer API. No internal endpoints |
| Medium | The writer's own site first, RSS as a fallback |
| X | Official embeds for display only |
| Wikipedia | Quote word for word with a CC BY-SA badge. Never paraphrase a single passage |
| Web search API | Not chosen. Candidates are Exa, Tavily and Kagi. Ruled out: SearXNG, Brave (bars storing results), Bing (retired), Google Custom Search (closes 1 January 2027) |
| Semantic Scholar, URLhaus | Dropped over commercial-use terms |
| robots.txt and Content Signals | `ai-input=no` means skip. A missing signal means use our default rules, not yes |

**Notes pipeline, from the user's 19 December plan.** The plan's section 8 only summarises this:
  - Detect the tier when fetching (`isAccessibleForFree`, `article:content_tier`, truncated RSS, member markers). The model never receives text from a gated body.
  - Use 3 to 5 sources per note. The best one is the anchor and may supply one credited word-for-word line. The rest are rewritten as bullets.
  - No source supplies more than about 40% of the points. Reorder if the note follows one source's order by more than about 70%.
  - Write our own examples and analogies. Keep names, numbers, units and formulas exact.
  - Any run of 25 or more identical words goes back for a rewrite. Papers get a retraction check through Crossref.
  - Check each claim against its source before the note ships. Logs keep hashes and scores, never extracted sentences.
  - Every note shows a public "Built from" block with author, title, link and licence.
  - Budget two model calls per note: one to draft, one to check.

**Reddit reviews.** A learner who picks "whose reviews count: Reddit" sees a one-line conclusion, the thread and a link:
  1. Official embeds, loaded on click.
  2. Search results, only through a paid API whose terms allow keeping them.
  3. Wayback, as a labelled last resort for threads archived before August 2025, read by a founder.
  4. Arctic Shift, for finding threads only, labelled.
  5. Bought data: not used at launch.
  6. A founder reads the thread in a normal browser and writes the conclusion. This replaces a headless browser, which would mean getting past Reddit's block.

  Guardrails: at most 3 Reddit items per concept, a one-click swap (in bulk too), and every item labelled with its layer.

- **Open threads or unresolved questions:**
  - What does the user want to do about the YouTube finding: drop those signals, ask the lawyer, or apply for approval?
  - Which concept comes first, and which channels count as trusted?
  - Does the user have YouTube and Gemini API keys?
  - Which web search API?
  - Does the lawyer cover Indian law? Everything cited so far is US, EU or UK law.
  - Do Reddit embeds still work, and what are the terms of Arctic Shift and Kagi?
  - Does clipping a YouTube link in Gemini save money? One forum report says the whole audio is still billed.
  - Six suggested fixes to the notes pipeline are unconfirmed: remove "open access" from Tier 0; use Gemini's paid tier for writers' text; keep a claim-to-source map as IDs; fetch once per concept; claim outcome ranking only once it is measured; use a 36-hour takedown window instead of 48.

### 5. WHAT COULD GO WRONG

- **Known bugs or issues:**
  - The plan still contains the banned signals. In `docs\pipeline-plan.html`, see lines 190, 191, 312, 314 to 317, 337, 338 and 588.
  - The plan has no rule for videos marked Made For Kids. YouTube requires tracking to be turned off for them, which affects the confusion map and the event log.
  - The player code in sections 1 and 7 of the plan has never been run. It has no handling for a video that fails to load, so a course would stall there.
  - The plan (line 424) says nobody offers search across all video hosts. That was never checked and is probably wrong.
- **Edge cases to watch for:**
  - Long lectures can use up the daily Gemini limit. Prefer videos that cover several concepts.
  - Transcripts and web pages can contain instructions aimed at the model. Pass them as data, give the model no tools or keys, and accept only a fixed JSON shape.
  - Any page fetcher must reach public addresses only, cap download size, strip hidden text and avoid following redirects.
  - The same video can appear on several hosts.
  - Videos can go private or lose embedding after they are saved.
- **Technical debt or shortcuts taken:**
  - The plan was patched by one-off scripts in a temp folder. Edit the HTML directly from now on. To re-render it: `msedge --headless --no-pdf-header-footer --user-data-dir=<temp folder> --print-to-pdf=<output.pdf> file:///C:/Users/Lenovo/Desktop/Lysley/docs/pipeline-plan.html`
- **Assumptions being made that could be wrong:**
  - The "fine" entries in the lane A table are my reading of the policy. Neither YouTube nor the lawyer has confirmed them.
  - The 53-week estimate, and the 16 weeks added to get there, are mine. The user has not reacted to them.
  - The research claims about misconceptions and worked examples come from memory, not a checked source.
  - What the Vimeo, Dailymotion and PeerTube players can do is also from memory.
  - The plan says the founders write the lane A code. The user has now asked Claude to code it. Follow the user.

### 6. HOW TO THINK ABOUT THIS PROJECT

1. **What is the core architectural pattern or design philosophy, and why was it chosen?** Do the expensive work once per concept and reuse it for every learner. Inside that expensive step, run a funnel from cheap checks to costly ones. Reading video is slow, capped and billed by length, so each saved clip makes the next course cheaper. Learner results then replace predictions about which clip is best.
2. **What is the most common mistake a new person working on this would make?** Treating popularity as teaching quality. Likes and views measure reach, and here they are also a policy problem. The second most common mistake is building on a platform before reading its terms. This project has already had to change course on Reddit, on several search APIs and now on YouTube's metrics.
3. **What looks like it should be refactored or redesigned but intentionally should NOT be? Why?**
   - **Embedding through one adapter per host.** Downloading everything into one player would be simpler, but it breaks YouTube's terms and most other hosts' terms.
   - **People writing the Reddit conclusions.** Automating it would mean pulling Reddit text in bulk, which is what Reddit is suing companies over.
   - **Reading only five videos per concept.** It looks too few, but the daily cap sets it.

### 7. DO NOT TOUCH LIST

- Do NOT refactor stable, working systems without being asked.
- Do NOT redesign architecture unless explicitly instructed.
- Preserve existing naming conventions.
- Maintain previously chosen tradeoffs. They were chosen for the reasons documented above.
- Ask before introducing new frameworks, libraries, or dependencies.
- Do NOT compute scores from YouTube likes, views or comments until the user has decided what to do about the policy.
- Do NOT build anything that gets past a platform's block, a paywall or a login.
- Do NOT edit or redeploy the landing page while working on search.
- Do NOT ask for API keys in chat. The user puts them in a local `.env` file.
- Do NOT use the words "v2" or "later" for features. If something adds time, say how much.
- Do NOT re-derive a plan the user says they already shared. Search earlier sessions and follow it.
- Work one step at a time and explain new technology in plain words. The user writes casually. When they push back, answer that point first.
- Run one heavy process at a time on this laptop, and send files you clean up to the Recycle Bin.

### 8. CONFIDENCE & FRESHNESS

| Section | Flag | Basis |
|---|---|---|
| 1. Project identity | ✅ HIGH | From the plan and the user's own messages. The week count is an estimate |
| 2. What exists | ✅ HIGH | Files, the live site and the empty Supabase keys were checked today |
| 3. Architecture | ⚠️ MEDIUM | Files, tool versions and YouTube limits were checked today. The architecture is a design with no code behind it |
| 3. Gemini limits | ⚠️ MEDIUM | From a search summary of Google's docs on 19 December. Re-check before coding the read step |
| 4. YouTube policy finding | ✅ HIGH | I read the policy text today. How it applies to each step is ⚠️ my interpretation |
| 4. Source rules, notes and Reddit | ⚠️ MEDIUM | Agreed on 19 December and copied from that session. The terms were not re-checked |
| 4. Build order | ⚠️ MEDIUM | The user liked the original order. They have not seen the adjusted one |
| 5. What could go wrong | ⚠️ MEDIUM | The plan's errors were checked by line today. The rest is judgement |
| 6. How to think about it | ⚠️ MEDIUM | Reasoning from this session |
| 7. Do not touch | ✅ HIGH | The user's stated rules, plus the template's |
| Other hosts' players, Arctic Shift, Kagi, Exa and Tavily terms | ❓ LOW | Validate before use |
