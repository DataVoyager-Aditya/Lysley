# Video links on the written web, and web search services

Researched by Claude on 22 December 2026 for the design of the search. Terms and limits change: check again before building on something old.

**Written for the first design.** Since then the AI finds teachers and picks clips by itself. So leave out the advice
about lists and ratings made by hand. [The design](../../search/DESIGN.md) says how it works now.

**After a second check:** where this report says "paid course", keep in mind that YouTube forbids charging people to watch a video in its player, or putting any step in front of it. People can only pay for our own part: the path, the notes, the practice and the feedback.

## In short

No: nothing on the written web is allowed, polite and dense enough to be a fourth finder. Wikipedia's chain rule page has no YouTube links, and only 7 of 50 concept pages have any. Only 3 of 24 sampled LibreTexts chain rule pages have a video, at one page every 5 seconds. Eight well-known GitHub lists name no chain rule video, though they hold many course playlists.

MIT Learn's free API has the best hits: 9 of its top 10 chain rule results name it. But its terms allow only personal, noncommercial use, and it covers only MIT. MIT also says a business can't sell courses based on OpenCourseWare, so settle that before any finder puts MIT videos in a paid course.

Of the search APIs read, only Mojeek's Business plan (£3 per 1,000 searches) plainly allows both storing links and commercial use. Its hit rate is untested, so don't buy it yet.

Code two small things instead: hand-picked playlists for the "courses" finder, and a one-call Wikidata lookup that suggests English and Hindi names (tested: 43 of 50 concepts have a Hindi name).

## What we found

- **English Wikipedia is too thin to be a finder: 7 of 50 concept pages (14%) link to any YouTube video, 9 links in total. The chain rule page has 11 external links and none is YouTube.** (we called it and saw the answer). Notes step 031: one API call for 50 titles returned 7 pages with links. The youtu.be check returned 0 of 50. [Source](https://en.wikipedia.org/w/api.php)
- **Searching the sister sites for chain rule pages does not help: English Wikipedia 2 of 50 pages have a video (neither teaches the chain rule), Wikibooks 0 of 50, Wikiversity 1 of 50, Hindi Wikipedia 0 of 23.** (we called it and saw the answer). Search-plus-links calls saved in the notes, steps 017 to 039. Hindi: also 0 of 6 concept titles. [Source](https://en.wikiversity.org/w/api.php)
- **Wikidata holds 81,720 items with a YouTube video ID, but none has the chain rule as its main subject.** (we called it and saw the answer). Notes step 075: search counts for property P1651, alone and combined with main subject Q207455 (0 hits). [Source](https://www.wikidata.org/w/api.php)
- **Eight well-known GitHub learning lists name no chain rule video. They are rich in whole courses instead: 934 playlists in cs-video-courses, 455 in the Hindi list of free-programming-books, 121 in math-science-video-lectures.** (we called it and saw the answer). Notes step 072: each file was downloaded and counted. Only one list even mentions the phrase, with no video beside it. [Source](https://raw.githubusercontent.com/Developer-Y/cs-video-courses/master/README.md)
- **GitHub README search is also thin: 2 of the 16 most-starred matches (12.5%) have a video within 300 characters of the phrase chain rule.** (we called it and saw the answer). Notes step 087: 1,013 repositories matched and the top 16 were read. Whether those videos are relevant was not checked. [Source](https://api.github.com/search/repositories)
- **GitHub's rules do not clearly allow automated collection for a commercial product. They name open-access researchers and archivists as allowed users of collected information, and bar exploiting the service without written permission.** (read on the official page). Acceptable Use Policies sections 6 and 7, read in the saved copy. Limits without a login: 60 calls an hour, 10 searches a minute. [Source](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies)
- **LibreTexts has 131 pages titled chain rule, but only 3 of 24 sampled at random (12.5%) contain a YouTube video. Its robots file asks for one page every 5 seconds, and the pages carry a non-commercial licence (CC BY-NC-SA 4.0).** (we called it and saw the answer). Sitemap count in notes step 086; random samples in steps 089 and 093 and the next batch; robots file saved. The 24 pages gave 10 different videos. [Source](https://math.libretexts.org/robots.txt)
- **On one chain rule page from each of seven textbook sites, 2 of 7 had a video: MIT OpenCourseWare (1) and BetterExplained (2). OpenStax, LibreTexts, Active Calculus, Paul's Notes and Whitman had none.** (we called it and saw the answer). Notes step 037: seven pages fetched and searched for video IDs. [Source](https://openstax.org/books/calculus-volume-1/pages/3-6-the-chain-rule)
- **Mathispower4u's calculus index is dense: 782 video links on one page, 94 with chain rule in the link text (a few say no chain rule, and some repeat). It is one teacher, so it belongs in the trusted finder, not in a crawler.** (we called it and saw the answer). I recounted the saved page. No licence statement was found on it. [Source](https://mathispower4u.com/calculus.php)
- **Khan Academy, CK-12, OER Commons and calcworkshop refused the automated requests, so they were left alone.** (we called it and saw the answer). The notes show a bot challenge, two 403 answers and a closed connection. [Source](https://www.khanacademy.org)
- **MIT Learn's search API works with no key or login. For OpenCourseWare videos it returns the YouTube video ID, title, page link, length, course, year, instructor text and a Creative Commons yes/no flag.** (we called it and saw the answer). Notes step 040 and the saved 100 KB answer. 59 of the 60 saved results have a YouTube ID. The official schema lists no security on the search endpoints. [Source](https://api.learn.mit.edu/api/v1/learning_resources_search/?q=chain%20rule&resource_type=video&limit=20)
- **MIT Learn's chain rule hits are strong: 9 of the top 10 titles name it (5 single-variable, 4 multivariable). None of ranks 11 to 20 do. Five of the nine are lectures of 35 to 50 minutes.** (we called it and saw the answer). I tabulated the saved answer: 32 videos matched in total, 20 were returned. [Source](https://api.learn.mit.edu/api/v1/learning_resources_search/?q=chain%20rule&resource_type=video&limit=20)
- **MIT Learn is uneven across concepts. Titles naming the concept in the top 8: eigenvalues 7, Newton's laws 7, photosynthesis 3, Bayes' theorem 0, binary search 0 (two are about binary search trees, a different idea).** (we called it and saw the answer). I tabulated five saved answers from the notes. One Newton's laws hit is a 49-second clip that is not on YouTube. [Source](https://api.learn.mit.edu/api/v1/learning_resources_search/)
- **MIT Learn's terms allow only personal, noncommercial use of site content. They also bar scraping, bulk download, republishing content outside the site and using it to develop AI. A commercial product needs MIT's permission.** (read on the official page). I re-read the saved terms page, updated 4 November 2026. [Source](https://learn.mit.edu/terms)
- **Whether the MIT Learn API has its own terms or a rate limit is unknown.** (could not confirm). The site terms never mention the API, the schema calls it public, and no limit headers were seen. [Source](https://api.learn.mit.edu/api/v1/schema/?format=json)
- **OpenCourseWare is CC BY-NC-SA 4.0. MIT's own example says a commercial education business may not offer courses based on OCW materials if students pay and the business means to profit. The test is the use, not the user.** (read on the official page). I re-read the saved OCW terms, last updated 08/11/2026. This touches OCW videos found by any finder, not only through this API. [Source](https://ocw.mit.edu/pages/privacy-and-terms-of-use/)
- **Whether playing an OCW video in YouTube's own embedded player inside a paid course breaks that licence is unclear.** (could not confirm). Neither MIT page covers this case. It needs MIT's written answer or a lawyer. [Source](https://ocw.mit.edu/pages/privacy-and-terms-of-use/)
- **Mojeek is the only search API read whose published terms plainly allow both things we need. Commercial use is allowed without attribution, and results may be kept indefinitely on a plan with storage rights (Business or Enterprise). The Startup plan allows a one-hour cache only.** (read on the official page). I fetched the full API terms on 22 December and matched them to the saved plan page and FAQ. [Source](https://www.mojeek.com/about/legal/api-terms.html)
- **Mojeek also bars using its data as part of any search index, does not refund deposits and caps liability at £1,000. Our stored table of links per concept might be read as an index, so ask first.** (read on the official page). Usage exclusions, payment clause and clause 6 of the API terms. [Source](https://www.mojeek.com/about/legal/api-terms.html)
- **Mojeek prices: Startup £2 and Business £3 per 1,000 requests before tax. Business returns up to 40 results per request.** (read on the official page). Saved plan page: 10 requests a second and 400,000 a day on Business. [Source](https://www.mojeek.com/services/search/web-search-api/)
- **How many good chain rule videos Mojeek, or any other web search API, would find is not known.** (could not confirm). Every one needs an account and key, which the research rules excluded. Marginalia's public test key answered 429 (limit reached) three times. [Source](https://api.mojeek.com/search)
- **Brave Search API is out for storing links: its terms bar storing, caching or building a database of results beyond brief technical storage, and bar using results to evaluate or improve AI. Price: $5 per 1,000, with $5 of free credit a month.** (read on the official page). I fetched the terms (updated 1 September 2026) and the pricing page. The earlier researcher had not read them. [Source](https://api-dashboard.search.brave.com/documentation/resources/terms-of-service)
- **Google Search grounding in the Gemini API cannot be used as a finder. Its terms bar caching results, collecting links by program and using links to build an index.** (read on the official page). Saved Gemini API terms, effective 23 March 2026. This matters because Gemini is already in step 2. [Source](https://ai.google.dev/gemini-api/terms)
- **Kagi is out for storing links: only the brief caching needed to run the app is allowed. Price: $12 per 1,000.** (read on the official page). API terms effective 22 September 2026, in the saved copy. [Source](https://kagi.com/api/pricing)
- **Exa's published terms bar copying or distributing information obtained from the service unless Exa agrees in writing. Price: $4 to $7 per 1,000, with $10 of free credit a month.** (read on the official page). Section 4.2(a) of the terms PDF, and the pricing page. [Source](https://exa.ai/assets/Exa_Labs_Terms_of_Service.pdf)
- **Parallel's results from one query are for one end customer and may not be stored for others, and building databases from them is barred. That rules out a shared library. Price: $1 to $5 per 1,000.** (read on the official page). Sections 2(b) and 2(c) of the customer terms, effective 10 November 2026. [Source](https://parallel.ai/customer-terms)
- **Microsoft Web IQ bars storing results or building a database of them. Links may be kept only alongside the AI summaries they support.** (read on the official page). Section 3.2.15 and Exhibit A of the saved terms. [Source](https://www.microsoft.com/en-us/webiq/webiq-legal)
- **Linkup limits web content to text and data mining, kept only as long as that needs. It does not say whether bare links may be kept. Price: $5 per 1,000 standard searches.** (read on the official page). Article 4.1 of the saved terms, and the pricing page. New accounts with a work email get $20 of credit. [Source](https://www.linkup.so/terms-of-use)
- **Tavily has the easiest free tier (1,000 credits a month, no card, then $0.008 a credit) and allows use inside customer apps. Its terms do not say whether results may be stored, and its use policy bars indexing them by automated means unless Tavily permits it.** (read on the official page). Terms updated 4 May 2026 and acceptable use policy updated 21 October 2026. [Source](https://www.tavily.com/acceptable-use-policy)
- **You.com assigns its own rights in results to the customer, and I found no clause against storing them. It does bar extracting output by program outside its API. Price: $5 per 1,000.** (read on the official page). Sections 3.5 and 6.1 of the December 2025 master agreement. Free credit: $10, plus $90 after verification, valid 60 days. [Source](https://you.com/pricing)
- **Perplexity's Search API terms contain no storage rule and say the customer does not own the results.** (read on the official page). The notes read the search addendum, updated 22 September 2025, through a page-reading tool. No price was recorded. [Source](https://www.perplexity.ai/hub/legal/perplexity-api-terms-of-service-search)
- **Staan offers 2,000 free searches a month, then €2 per 1,000, with an English-for-India index but no Hindi. Its storage rules could not be read.** (read on the official page). Pricing page and FAQ. The FAQ says the terms are shown only at registration. [Source](https://staan.ai/pricing)
- **Two more to avoid: Serper resells web-scraped search data and is not affiliated with Google. Firecrawl's terms bar commercial use unless it expressly authorises it.** (read on the official page). Serper terms, and Firecrawl terms 5.d.1, both read in saved copies. [Source](https://serper.dev/terms)
- **One Wikidata call returns the names of up to 50 concepts. For the 50 test concepts it found all 50: 43 with a Hindi name and 38 with more than one English name.** (we called it and saw the answer). My call on 22 December using only the standard library. An 8-concept version took 0.8 seconds and returned 6 KB. [Source](https://www.wikidata.org/w/api.php)
- **Wikidata's structured data is public domain (CC0), so names can be stored and used commercially without credit.** (read on the official page). I fetched the licensing page on 22 December. Text outside the data pages is CC BY-SA. [Source](https://www.wikidata.org/wiki/Wikidata:Licensing)
- **Wikidata's suggestions need a person to check them. Some are codes (GO:0045333) or far too short (log, DP, SR). Our title check matches the start of words, so log would accept a title about login pages.** (we called it and saw the answer). Seen in the 50-concept answer, then tested locally against words.py.
- **Our title check misses a second common Hindi spelling of chain rule: a title with श्रृंखला नियम fails when the concept file lists only शृंखला नियम. Listing both spellings and the English name fixes it.** (we called it and saw the answer). I ran words.mentions_any locally on both spellings. That the second spelling is common is from memory.
- **Two of the GitHub lists are openly licensed for commercial reuse: rossant/awesome-math is CC0, and EbookFoundation/free-programming-books is CC BY 4.0 (credit needed).** (we called it and saw the answer). My two GitHub licence calls on 22 December. [Source](https://api.github.com/repos/rossant/awesome-math/license)
- **Wikimedia allows 10 requests a minute to unidentified scripts and 200 a minute to scripts whose User-Agent gives contact details. It wants calls made one at a time.** (read on the official page). Rate limit page edited 8 November 2026 and the robot policy, read in the notes. [Source](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits)
- **On this Windows PC, Python 3.11 fails to connect to api.github.com with a certificate error. One extra setting fixes it without turning checks off. Wikidata works with the default settings.** (we called it and saw the answer). Failure in notes steps 076 and 079, fix confirmed in 081 and 085. My 50-concept Wikidata call used the defaults. [Source](https://api.github.com)

## Advice

- Do not build a fourth finder from the written web now. The allowed sources are too thin, and the one dense source (MIT Learn) is noncommercial.
- Code first, part A: let founders list hand-picked playlists in the subject file, and have the existing "courses" finder read those before the ones it searches for. By the project's own quota rules this costs no search calls, only 1 of the 10,000 daily units per 50 videos. Start with Professor Leonard's playlists from the CC0 awesome-math list (IDs in the data section).
- Code first, part B: a small script a founder runs by hand while writing a concept file. It makes one Wikidata call and prints suggested English and Hindi names. A person picks from them and saves the choice in the file, so the live product never depends on Wikidata.
- When filling in Hindi names, add both spellings and the English name. The Hindi list's own maths playlists all have English titles. Put the name people really search for first, because the trusted finder searches with the first name only.
- Keep MIT Learn switched off. A founder should write to mitlearn-support@mit.edu with two questions: may a commercial product use the search API to find videos, and may a paid course play OCW videos in YouTube's own player?
- Until MIT answers, keep MIT OpenCourseWare off the trusted teacher list and hold back OCW videos that the other finders bring in. The project plan (section 10) already treats non-commercial material as all rights reserved for written notes, so the video finders should follow the same rule.
- Consider Professor Leonard, PatrickJMT, 3Blue1Brown and Mathispower4u for the trusted list, after a founder has watched each one. This gets Mathispower4u's many chain rule videos without crawling the site.
- Do not pay for a web search API yet. Price is not the obstacle: six searches per concept on Mojeek Business is about £0.02. The obstacle is yield. If about 1 page in 8 has a video, as measured on LibreTexts and GitHub, 40 results mean opening 40 pages under many sites' terms to find about 5 with a video. That is my estimate, not a measurement.
- If a search API is needed later, try Mojeek first. Before paying, ask in writing whether a stored table of chosen links counts as a search index.
- Do not use Brave, Kagi, Exa, Parallel, Microsoft Web IQ or Google Search grounding to collect links. Keep grounding switched off in the Gemini calls of step 2.

## Open questions

- Will MIT allow a commercial product to use the MIT Learn search API, and does playing an OCW video in YouTube's embedded player inside a paid course count as commercial use? Only MIT or a lawyer can settle this.
- Does Mojeek treat a stored table of concept-to-link choices as a search index, which its terms bar? Does it index YouTube video pages at all, and how good are its chain rule results? This needs an account and key.
- May results from Tavily, You.com, Perplexity, Linkup or Staan be stored? Their published terms are silent, unclear or shown only at registration, so each needs a written answer.
- Do the suggested playlists still exist, hold 300 videos or fewer, and have lesson titles that name the concept? No YouTube key exists yet, so none was checked.
- Which Hindi calculus playlists are good? The Hindi GitHub list has six maths playlists (three discrete maths, one statistics, two maths for programming or machine learning) and none for calculus, so the founders need to supply these.
- What is Mathispower4u's exact YouTube handle, and does it state a licence? Neither was confirmed.
- What are LibreTexts' site-wide rules on automated reading? Its terms page returned 404.

## Details, tables and working requests

#### 1. Code first, part B: name suggestions from Wikidata (request tested 22 Dec 2026)

Exact request, no key needed, up to 50 English Wikipedia titles joined with "|":

```
GET https://www.wikidata.org/w/api.php?action=wbgetentities&format=json&formatversion=2&sites=enwiki&titles=Chain%20rule%7CBayes%27%20theorem&props=labels%7Caliases%7Csitelinks&languages=en%7Chi&sitefilter=enwiki%7Chiwiki
```

What was tested: the same parameters were sent with plain urllib (50 concepts, HTTP 200). `suggested_names` was run on a saved answer. The call through the project's own `web.get_json` was NOT tested. It needs "www.wikidata.org" added to `ALLOWED_SITES` in web.py.

```python
import web

def ask_wikidata(titles, languages=("en", "hi")):
    others = [f"{one}wiki" for one in languages if one != "en"]
    return web.get_json("https://www.wikidata.org/w/api.php", {
        "action": "wbgetentities", "format": "json", "formatversion": "2",
        "sites": "enwiki", "titles": "|".join(titles),   # at most 50
        "props": "labels|aliases|sitelinks", "languages": "|".join(languages),
        "sitefilter": "|".join(["enwiki"] + others),
    })

def suggested_names(answer, languages=("en", "hi")):
    """{"Chain rule": {"en": [...], "hi": [...]}}. Suggestions only: a person must check them."""
    found = {}
    for item in answer["entities"].values():
        pages = item.get("sitelinks", {})
        if "enwiki" not in pages:
            continue  # Wikipedia has no page with that title
        found[pages["enwiki"]["title"]] = names = {}
        for language in languages:
            words = [pages[f"{language}wiki"]["title"]] if f"{language}wiki" in pages else []
            words += [item["labels"][language]["value"]] if language in item.get("labels", {}) else []
            words += [alias["value"] for alias in item.get("aliases", {}).get(language, [])]
            once = {}
            for word in words:
                once.setdefault(word.casefold(), word)
            names[language] = list(once.values())
    return found
```

Manners: one call at a time, by hand, and save the chosen names in the concept file. Wikimedia asks for a User-Agent with a contact address, so the founders should add their own.

Sample of real answers:

| Concept | English | Hindi |
|---|---|---|
| Chain rule | Chain rule (no others) | शृंखला नियम |
| Derivative | Derivative, differentiation, instantaneous rate of change, dy/dx ... | अवकलज, अवकलन |
| Product rule | Product rule, Leibniz rule, product law, Leibniz law | गुणन नियम |
| Quotient rule | Quotient rule | भागफल नियम |
| Integration by parts | Integration by parts, partial integration | खंडशः समाकलन |
| Bayes' theorem | Bayes' theorem, Bayes' rule, Bayes' law ... | बेय का सिद्धांत |
| Newton's laws of motion | laws of motion, Newton's laws ... | न्यूटन के गति नियम, न्यूटन के गतिनियम, न्यूटन के गति के नियम |

No Hindi name (7 of 50): implicit differentiation, gradient, matrix multiplication, linear regression, conditional probability, backpropagation, gradient descent.

Suggested names for the chain rule file: `"hi": ["chain rule", "शृंखला नियम", "श्रृंखला नियम"]`. The founders should decide the order, because the trusted finder searches with the first one.

#### 2. Code first, part A: hand-picked playlists for the "courses" finder (sketch, NOT run)

concept.py, class Subject: add
```python
    playlists: dict        # language -> ids of courses we picked by hand
```
The file reader then requires the field, so every subject file needs at least `"playlists": {}`.

finders.py, first line of `courses()`:
```python
    found = [subject.playlists.get(language, [])]
    found += [youtube.search_playlists(words, language) for words in subject.courses.get(language, [])]
```

Seeds listed under Professor Leonard (@ProfessorLeonard) in github.com/rossant/awesome-math, CC0. Not checked on YouTube:

| Playlist | ID |
|---|---|
| Calculus 1 | PLF797E961509B4EB5 |
| Calculus 2 | PLDesaqWTN6EQ2J4vgsN1HyBeRADEh4Cw- |
| Calculus 3 (multivariable) | PLDesaqWTN6ESk16YRmzuJ8f6-rnuy0Ry7 |
| To The Point Math (short reviews) | PLDesaqWTN6ETc1ZwHWijCBcZ2gOvS2tTN |
| Precalculus | PLDesaqWTN6ESsmwELdrzhcGiRhk5DjwLP |
| Differential Equations | PLDesaqWTN6ESPaHy2QUKVaXNZuQNxkYQ_ |

Other handles in the same list: @3blue1brown, @patrickjmt. (@mitocw is there too: hold it until MIT answers.)

Hindi maths seeds from EbookFoundation/free-programming-books, CC BY 4.0, credit needed. None is calculus:

| Playlist | ID |
|---|---|
| Discrete Mathematics, Gajendra Purohit | PLU6SqdYcYsfJ27O0dvuMwafS3X8CecqUg |
| Statistics And Probability, Gajendra Purohit | PLU6SqdYcYsfLRq3tu-g_hvkHDcorrtcBK |
| Discrete Mathematics, Gate Smashers | PLxCzCOWd7aiH2wwES9vPWsEL6ipTaUSl3 |
| Maths for Machine Learning, CampusX | PLKnIA16_RmvbYFaaeLY28cWeqV-3vADST |

#### 3. Measured hit rates

| Source | Test | Result | Verdict |
|---|---|---|---|
| English Wikipedia | 50 concept pages with a YouTube link | 7 (14%); chain rule 0 | too thin |
| English Wikipedia | 50 pages found by searching chain rule | 2, neither teaches it | too thin |
| Wikibooks / Wikiversity | same search | 0 of 50 / 1 of 50 | too thin |
| Hindi Wikipedia | 6 titles / 23 search pages | 0 / 0 | nothing |
| Wikidata | videos with chain rule as main subject | 0 of 81,720 | nothing |
| GitHub, 8 big lists | lists naming a chain rule video | 0 | good for playlists only |
| GitHub README search | video within 300 characters of the phrase | 2 of 16 | too thin |
| Textbook sites | one chain rule page per site | 2 of 7 | too thin |
| LibreTexts | random chain rule pages | 3 of 24 | thin, slow, non-commercial |
| Mathispower4u index | links with chain rule in the text | 94 of 782 | dense, but one teacher |
| MIT Learn | top 10 titles naming chain rule | 9 of 10 | dense, but non-commercial |

#### 4. MIT Learn search (works, but leave it off until MIT agrees)

```
GET https://api.learn.mit.edu/api/v1/learning_resources_search/?q=chain%20rule&resource_type=video&limit=20
Accept: application/json
```
No key. The answer has `count` and `results[]`. Useful fields: `readable_id` (the YouTube ID for OCW videos), `title`, `url`, `video.duration` (like PT7M41S), `license_cc`, `offered_by.code`, `platform.code`, `content_files[0]` (course number, year), `full_description`, `topics`. Useful parameters: `q`, `resource_type`, `offered_by`, `topic`, `limit`, `offset`, `search_mode`. Ignore `views`: we do not use popularity. Catalogue: 6,958 videos, 6,542 from OCW.

Chain rule hits:

| Rank | YouTube ID | Title | Length | Kind |
|---|---|---|---|---|
| 1 | aeQA5d3gZTI | Chain Rule | 7:41 | single-variable |
| 2 | JSs_dqq2uWo | Lecture 4: The Chain Rule | 38:34 | multivariable |
| 3 | U91touR6_UY | Session 43: The Chain Rule with Constraints | 15:16 | multivariable |
| 4 | lEOjMAmkI-U | Second Fundamental Theorem and Chain Rule | 5:04 | single-variable, an application |
| 5 | 4sTKcvYMNxk | Lecture 4: Chain Rule | 46:03 | single-variable |
| 6 | w_JWcGLiifU | Lecture 3: Composite Functions and the Chain Rule | 39:16 | single-variable |
| 7 | 2bF6H_xu0ao | Session 34: Total Differentials and the Chain Rule | 11:34 | multivariable |
| 8 | yQrKXo89nHA | Chains f(g(x)) and the Chain Rule | 35:21 | single-variable |
| 9 | UP--RL-YKhE | Lecture 15: Derivatives; Laws for Differentiation | 1:19:41 | real analysis, title does not name it |
| 10 | 7eZVshlT33Q | Session 34 Clip: Chain Rule with More Variables | 50:09 | multivariable |

Other concepts, titles naming the idea in the top 8: eigenvalues 7, Newton's laws 7, photosynthesis 3, Bayes' theorem 0, binary search 0.

#### 5. Web search APIs

| API | Keep links? | Commercial use? | Price per 1,000 |
|---|---|---|---|
| Mojeek Business | Yes, indefinitely | Yes, no credit needed; not as part of a search index | £3 |
| Mojeek Startup | 1 hour only | Yes | £2 |
| Brave | No | Yes, inside your app | $5 ($5 free a month) |
| Kagi | No | Yes, inside your app | $12 |
| Exa | Not without written permission | Within its documentation | $4 to $7 ($10 free a month) |
| Parallel | Not for other customers; no databases | Limited | $1 to $5 |
| Microsoft Web IQ | No, except beside AI summaries | Limited to use with an AI model | not read |
| Gemini + Google Search | No; collecting links is barred | Only to show the answer to the person who asked | not checked |
| Linkup | Unclear | Limited to text and data mining | $5 |
| Tavily | Not stated; ask | Yes, inside your app | $8 at one credit a search (1,000 credits free a month) |
| You.com | No ban found; ask | Yes | $5 |
| Perplexity | Not stated; ask | Inside your app | not recorded |
| Staan | Terms shown only at registration | not confirmed | €2 (2,000 free a month) |
| Firecrawl | not stated | Barred unless authorised | plans: 500 searches a month free, then from $16 a month billed yearly |
| Serper | - | - | avoid: resells scraped search data |
| Marginalia | commercial key has no use restriction | Yes, with a paid key | price not seen; not measured |

Mojeek request form from its docs (NOT tested, needs a key; `t` up to 40 on Business):
```
https://api.mojeek.com/search?q=QUERY&api_key=KEY&lb=EN&lbb=100&rb=IN&rbb=10&fmt=json&t=40
```
Errors come inside the body, so always check that `status` is OK.

#### 6. If Python ever calls api.github.com from this PC

```python
import ssl
safe = ssl.create_default_context()
safe.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN   # certificate checks stay on
urllib.request.urlopen(request, timeout=20, context=safe)
```

#### 7. Files and requests

I made 9 of the 10 allowed gap-filling requests: Mojeek terms, Brave robots, terms and pricing, two GitHub licences, two Wikidata calls and Wikidata's licence page. Nothing was written to the Lysley folder. The tested scripts are:
- (temporary folder)/research/web/py/report_names.py
- (temporary folder)/research/web/py/report_snippet.py

All 50 name suggestions are in (temporary folder)/research/web/api/gap_names50.json
