# Good teaching video outside YouTube

Researched by Claude on 22 December 2026 for the design of the search. Terms and limits change: check again before building on something old.

**Written for the first design.** Since then the AI finds teachers and picks clips by itself. So leave out the advice
about lists and ratings made by hand. [The design](../../search/DESIGN.md) says how it works now.

## Corrected after a second check

A second agent tried to prove this report wrong, on the same day. These points replace what the text below says:

- **DIKSHA is not open across the board.** Its policy also allows non-commercial licences and YouTube's own licence. By its own count, 141,819 of 164,129 videos (86%) are CC BY or CC BY-SA. What counts is the label on each lesson.
- **Leave out NCERT's own lessons until NCERT answers.** Their records on DIKSHA say CC BY-SA 4.0, but [NCERT's page about DIKSHA](https://ciet.ncert.gov.in/initiative/diksha) says all the resources are for non-commercial use.
- **The three chain rule lessons are fine by their labels**: two were uploaded by Exam Fear itself and one by the Jammu and Kashmir school authority, all CC BY 4.0. Still ask Exam Fear (now LearnoHub) for a one-line yes.
- **Keep our own copy of every DIKSHA lesson we choose**, with the maker, the licence label and the date. DIKSHA may remove a lesson without notice.
- **Hold back Khan Academy everywhere, YouTube included.** Its help page covers embedding in any separate product and makes no exception for YouTube's player.
- **Don't build OERSI second.** Its 19 useful English results are all MIT lectures under a non-commercial licence, so for the chain rule it adds nothing until MIT agrees. Playlists picked by hand come first, because they cost no searches.

## In short

Very little. For "chain rule", the notes show three openly licensed English lessons outside YouTube, all on DIKSHA, the Indian government's school platform. Internet Archive, Wikimedia Commons, media.ccc.de and PeerTube gave none we can safely use. Vimeo needs an account, so it was not measured.

Across calculus, DIKSHA has at least 118 openly licensed lessons by title, 92 of them English only. Nobody has watched them, and about 50 may be copies of YouTube uploads. YouTube stays the main source.

The plan calls Vimeo and Dailymotion the second source. That must change: both need written permission before a paid product may use them.

Line 424 is wrong as worded. Google Videos, Brave and SearXNG search many hosts, but none tells you the licence or whether you may embed. OERSI does give licences, for university material.

Code these first:
1. DIKSHA: no login, a licence on every item, our own player. In a browser test a clip started at 60 seconds and stopped at 63.15. Leave out Khan Academy copies and write to NCERT.
2. Not OERSI after all, see the corrections above: for the chain rule it only finds MIT lectures that sit on YouTube.

## What we found

- **For "chain rule" in English, only 3 openly licensed lessons were found outside YouTube, and all 3 are on DIKSHA.** (we called it and saw the answer). DIKSHA search with open licences and Khan Academy left out gave 8 results, 3 of them real chain rule lessons: Exam Fear Part 16 (10:11), Exam Fear Part 17 (8:29), Jammu and Kashmir (24:30). Internet Archive, Commons and media.ccc.de gave 0 usable, PeerTube only 2 mislabelled Khan copies, OERSI 0 English ones outside YouTube. Vimeo was not measured. [Source](https://diksha.gov.in/api/content/v1/search)
- **DIKSHA holds at least 118 openly licensed calculus video records (111 different titles) that are not Khan Academy copies.** (we called it and saw the answer). Counted by title from three saved searches (derivative, differentiation, calculus). 92 are English only and 117 of 118 are for Class 11 or 12. By topic: 46 applications of derivatives, 39 limits and continuity, 19 derivatives, 3 chain rule, 3 integration, 8 other or not in English. It is a floor: 'integration' and 'limits' were never searched, and 11 'derivative' results were not fetched. [Source](https://diksha.gov.in/api/content/v1/search)
- **Whether any of these DIKSHA lessons is good is unknown. Nobody has watched them.** (could not confirm). The notes judge by title, maker, licence and file only. Exam Fear made 51 of the 118. [Source](https://diksha.gov.in/api/content/v1/search)
- **About 50 of Exam Fear's 51 lessons on DIKSHA are probably copies of its YouTube uploads.** (could not confirm). 50 of the 51 file names have exactly 11 characters, like YouTube ids. One web search did not find the matching video. The Part 16 record also uses a thumbnail file called khan.thumb.jpg, so a person should look at it before it goes live. [Source](https://diksha.gov.in/api/content/v1/read/do_31307111779907993611051)
- **DIKSHA's search answers without a login or key and can filter by licence, file type and maker.** (we called it and saw the answer). HTTP 200 with responseCode OK. The answer shows an allowance of 500,000 calls an hour. 681 were already used, more than the research made in total, so the allowance is probably shared by everyone without a key (my inference). DIKSHA lists 206,825 live videos, of which 141,819 are mp4 or webm files under CC BY or CC BY-SA. [Source](https://diksha.gov.in/api/content/v1/search)
- **I found no DIKSHA documentation of this search for outside developers. The request format is documented by Sunbird Knowlg, the open-source software DIKSHA runs on.** (read on the official page). Sunbird's search guide describes the same request shape. DIKSHA's terms have no clause on its API or on automated access, and its robots.txt address returns the home page. So it works today but nobody promises it will keep working. [Source](https://knowlg.sunbird.org/learn/product-and-developer-guide/assets-search-service/faqs)
- **DIKSHA's content policy asks for a Creative Commons licence, which may be a non-commercial one, and says content may be used by any organisation, platform or app under that licence.** (read on the official page). Policy last updated 07-07-2025. Uploaders cannot later withdraw the content or change its licence. The terms also say DIKSHA should be used for learning and education. I found no ban on commercial use. [Source](https://diksha.gov.in/term-of-use.html)
- **A DIKSHA search result gives the licence but no video length and no transcript.** (we called it and saw the answer). There is no length field, and a filter for videos with transcripts returned 0. Adding up the pieces in the streaming playlist gives the length: 508.9 and 1,469.6 seconds for two of the lessons. [Source](https://diksha.gov.in/api/content/v1/search)
- **A DIKSHA clip plays on our own page with an exact start, and stops within about 0.2 seconds of the chosen end.** (we called it and saw the answer). Tested today with a plain video tag on a local page in Microsoft Edge (hidden window). Asked for 60 to 63 seconds: it jumped to 60.00, stopped itself at 63.15 and was still paused a second later. It loaded in half a second. One file and one browser only, not a phone and not a public website. [Source](https://obj.diksha.gov.in/ntp-content-production/content/assets/do_31307111779907993611051/ypj5cle_yw8.mp4)
- **DIKSHA's streaming version may be loaded by page code on any website. Its mp4 files may only be shown, not read by page code.** (we called it and saw the answer). Playlists and pieces answer with Access-Control-Allow-Origin: *. The mp4 files answer part requests (206) with a foreign Referer and Origin, but allow only diksha.gov.in for script access. So use a video tag without the crossorigin attribute. A streaming player such as hls.js was not tested. [Source](https://diksha.gov.in/api/content/v1/read/do_31341568173910425613466)
- **DIKSHA labels Khan Academy copies CC BY 4.0, but Khan Academy's own help page says its videos are for non-commercial use.** (read on the official page). 12 of the 15 different chain rule videos on DIKSHA are Khan copies, and 1,726 open-labelled files there name Khan Academy. Khan's page (updated 15 July 2026) says CC BY-NC-SA and that a paid offering is not non-commercial. [Source](https://support.khanacademy.org/hc/en-us/articles/202262954-Can-I-use-Khan-Academy-s-videos-name-materials-links-in-my-project)
- **DIKSHA covers the school syllabus only: 157 open videos for photosynthesis, 11 for Newton's second law, 0 for recursion.** (we called it and saw the answer). Same search with open licences and no Khan copies. These are raw counts, not checked title by title. [Source](https://diksha.gov.in/api/content/v1/search)
- **Gemini can read a DIKSHA file, but not simply by its address in most cases.** (read on the official page). Google's page, read today, allows up to 15 MB per file by address, 100 MB inside a request, or an upload of up to 2 GB per file (20 GB per project, kept 48 hours). mp4 and webm are accepted. Of the 118 lessons, 24 are 15 MB or smaller, 85 are larger (biggest 759 MB) and 9 give no size. Not tried with a key. [Source](https://ai.google.dev/gemini-api/docs/file-input-methods)
- **Gemini's terms do not allow the API in an app aimed at, or likely to be used by, people under 18. DIKSHA's calculus lessons are for Class 11 and 12.** (read on the official page). Age section of the Gemini API additional terms, from the saved copy. 117 of the 118 DIKSHA lessons are marked Class 11 or 12. [Source](https://ai.google.dev/gemini-api/terms)
- **OERSI is one open search over about 45 collections of university teaching material, with a licence on each item and no key.** (read on the official page). Its guide documents the search address and asks for a meaningful User-Agent with contact details. No numeric limit is published. A live count showed 52,851 videos, 24,202 of them under a licence we accept. [Source](https://oersi.org/pages/en/docs/integrate/metadata-search/)
- **OERSI's English results for "chain rule" are nearly all MIT lectures that sit on YouTube.** (we called it and saw the answer). 41 videos: 23 English, 16 German, 2 without a language. 19 of the 23 English ones are MIT on YouTube (CC BY-NC-SA), and 9 of those name the chain rule in the title. The other 4 are 2 research talks and 2 deep learning lectures. English, open and outside YouTube: 0. [Source](https://oersi.org/api/search/oer_data/_search)
- **OERSI also finds 4 openly licensed German lessons for the chain rule search, 2 of which name the chain rule.** (we called it and saw the answer). Example: 'Ableiten mit der Kettenregel' by Sven Küster, 2:50, CC BY-SA 4.0, on TIB. [Source](https://doi.org/10.5446/73301)
- **TIB's embedded player takes a start and an end in the address and pauses at the end.** (read on the official page). Read in the player page's own script (#t=start,end). It was not played in a browser. Some TIB videos refuse embedding (status 451). [Source](https://av.tib.eu/player/57342)
- **TIB counts anyone working for profit as a commercial customer, and wants commercial use registered that way.** (read on the official page). Special Conditions, section 2.3. TIB's general terms were not read, so ask before a paid product embeds the player. [Source](https://av.tib.eu/terms)
- **TIB does not want its own search pages read by programs. The open ways in are its CC0 metadata file or OERSI.** (we called it and saw the answer). robots.txt disallows /search, and its data-exchange address showed a bot check. The metadata file is offered at av.tib.eu/opendata (about 654 MB zipped). [Source](https://av.tib.eu/robots.txt)
- **Vimeo's search needs a token, so its chain rule count is not measured.** (we called it and saw the answer). A search without a token returned 401 (error 8003). The documentation lists filters for CC BY, CC BY-SA and CC0, and 25 calls a minute on the Free plan. [Source](https://api.vimeo.com/videos?query=chain%20rule&per_page=1)
- **Vimeo's developer terms forbid charging end users for an app that uses its API or embedded player, unless Vimeo agrees in writing.** (read on the official page). Developer Addendum, section 3.5, updated 9 March 2026. The addendum names the embeddable player as covered. [Source](https://vimeo.com/legal/service-terms/api)
- **Vimeo's player has a start in its address but no end. Code has to pause it.** (read on the official page). Start with #t=1m2s. Stop with a cue point or the timeupdate event plus pause(). [Source](https://developer.vimeo.com/player/sdk/reference)
- **Dailymotion's terms forbid commercial use and automated access without prior written approval, and bar use for AI development.** (read on the official page). Terms of 30 June 2026, sections 2.6, 6.1(ix), 6.8 and 6.9. The player is named in 6.8. [Source](https://legal.dailymotion.com/en/terms-of-use/)
- **Dailymotion gave 4 calculus videos in the first 100 results for "chain rule".** (we called it and saw the answer). The old API answered without a key. Its documented filters include none for licence. The new API needs a private key, and no public search was seen in it. [Source](https://api.dailymotion.com/videos?search=chain+rule&limit=100&page=1)
- **Internet Archive has 24 videos for "chain rule", all calculus, and none we may use.** (we called it and saw the answer). 6 are BY-ND, 5 BY-NC-ND, 2 BY-NC-SA and 11 state no licence. Most are Khan copies. With an open-licence filter the count is 0. [Source](https://archive.org/advancedsearch.php)
- **Internet Archive's embed takes a start but no end, and Archive does not guarantee anyone's rights.** (read on the official page). The help page documents ?start= only. The mp4 files answer part requests, so our own player would work for an item with a safe licence. [Source](https://help.archive.org/help/movies-and-videos-tips-troubleshooting/)
- **Wikimedia Commons has 0 videos for "chain rule" and 30 for "calculus", with only 1 or 2 English lessons among them.** (we called it and saw the answer). By title: 1 English calculus lesson (27:41, CC BY 3.0), 1 English dynamical systems lesson, about 16 German lessons and 4 Swedish. [Source](https://commons.wikimedia.org/w/api.php)
- **Wikimedia allows 10 requests a minute without a proper User-Agent and 200 with one, at most 3 at once.** (read on the official page). Rate limits page, new in 2026. Commons says linking to its files directly is possible but not recommended. [Source](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits)
- **Sepia Search covers 1,625 PeerTube sites without a login, but its only 2 exact "chain rule" hits are Khan copies wrongly labelled CC BY.** (we called it and saw the answer). In the first 100 of 243 'calculus' results, 14 were English with an open label. None was a calculus lesson we could safely use: 5 Khan copies, 3 on dental calculus, 4 re-uploads of other teachers, 2 on other subjects. [Source](https://sepiasearch.org/api/v1/search/videos)
- **PeerTube's player takes both a start and a stop in its address.** (read on the official page). ?start=30s&stop=60s&api=1, plus seek and pause from code. 50 calls per 10 seconds per site. [Source](https://docs.joinpeertube.org/api/embed-player)
- **media.ccc.de has nothing for us on calculus.** (we called it and saw the answer). 207 loose hits for 'chain rule', 0 of the first 25 about calculus. There is no licence field, and 18 of 25 state no licence. It holds hacker conference talks. [Source](https://api.media.ccc.de/public/events/search?q=chain%20rule)
- **NPTEL has no search API and its pages say CC BY-NC-SA, so its lectures can only come in through YouTube's own player.** (read on the official page). The course page 'Basic Calculus - 1' lists 73 items, 2 of them on rules of differentiation and none named chain rule. Lesson pages carry the YouTube id. [Source](https://nptel.ac.in/courses/111106146)
- **SWAYAM: I could confirm nothing about search, licence or embedding.** (could not confirm). Its terms address returned 404. [Source](https://swayam.gov.in/terms)
- **MIT Learn has a search that answers without a login, but its terms allow only personal, non-commercial use.** (read on the official page). 32 chain rule videos came back live. The terms also bar scraping and AI development. OERSI points to the same kind of MIT videos through an open API, so use that. [Source](https://learn.mit.edu/terms)
- **The plan's line 424 is wrong as worded. Several services search many video hosts at once.** (read on the official page). Brave's video search API returns videos from across the web. Google Videos can be queried through SerpApi. SearXNG is free software that queries Google, Bing, Brave, Vimeo, Dailymotion, PeerTube, Commons, Odysee, Rumble and others. None of them covers every host. [Source](https://api-dashboard.search.brave.com/documentation/services/video-search)
- **These cross-host searches do not return a licence or say whether a video may be embedded.** (read on the official page). Brave's documented answer has address, title, length, views, creator and publisher, with no licence or embed field. The SerpApi Google Videos documentation shows none either. [Source](https://api-dashboard.search.brave.com/api-reference/videos/video_search/get)
- **Brave forbids keeping its search results beyond short-term use, and forbids using them to build, judge or train AI services.** (read on the official page). Terms updated 1 September 2026. The price is $5 per 1,000 searches with $5 of free credit a month. [Source](https://api-dashboard.search.brave.com/documentation/resources/terms-of-service)
- **SearXNG reads YouTube without the official API, which breaks our own rule.** (read on the official page). Its engine list names the YouTube module youtube_noapi. That engine would have to stay off. [Source](https://docs.searxng.org/user/configured_engines.html)
- **YouTube allows its videos beside videos from other hosts, if each item's source is clear and others' results are not passed off as YouTube's.** (read on the official page). Developer Policies, from the saved copy. One general credit for a mixed page is not enough: each YouTube item needs its own YouTube mark. [Source](https://developers.google.com/youtube/terms/developer-policies)
- **Other libraries checked gave no usable calculus lesson.** (we called it and saw the answer). Zenodo, figshare and NASA returned 0. DataCite returned 12, none a calculus lesson. OER Commons (403) and Openverse (bot check) refused, so they were left alone. Spoken Tutorial is CC BY-SA but teaches software. Odysee, Rumble, BitChute, Bilibili, TikTok and Facebook were not tested. [Source](https://oersi.org/api/search/oer_data/_search)

## Advice

- Keep YouTube as the main source and don't promise "the best video from anywhere" for calculus. For the chain rule, every open library we could search added 3 English lessons in total.
- Before coding, have the founders watch those 3 DIKSHA lessons, 43 minutes in total. That shows quickly whether DIKSHA can win a place in a calculus course. If they are weak, DIKSHA still earns its place in the MVP for other school subjects, such as the 157 photosynthesis results.
- First host to code: DIKSHA, played in our own HTML video player. Write to NCERT before launch, because the search works but is not documented for outsiders.
- OERSI only once MIT has agreed. It is a search, not a host. Check the licence of everything it finds, YouTube videos included, because our YouTube checks don't look at licences. Play its TIB finds in TIB's player once TIB has agreed.
- Add DIKSHA as a fourth finder called "open". No new rule is needed: every fifth read already goes to the least-read finder, so it gets up to two of the ten reads per concept.
- Use one licence check for every host except YouTube. Accept CC BY, CC BY-SA, CC0 and public domain. Refuse NC, ND, empty and unknown. The tested function licence_ok is in data.
- Refuse Khan Academy videos everywhere, YouTube included, until Khan confirms in writing. Don't trust licence labels typed by uploaders on PeerTube or Internet Archive.
- Before spending a read, compare maker and length with the YouTube finds, so the same lesson is not read twice.
- Let Gemini read DIKSHA files by address up to 15 MB and by upload above that, then delete the upload. Work out the length from the streaming playlist first, because DIKSHA does not give one.
- Under every clip show the title, maker, licence with a link, and source. Every YouTube clip also needs its own YouTube mark.
- Keep the Vimeo and Dailymotion slots in the MVP, but switched off until each gives written permission. Send both requests now.
- Don't fill the database from Brave, SerpApi or SearXNG. Brave forbids keeping the results, and none of the three tells you the licence.
- If you want a third host, take Wikimedia Commons. It uses the same player and has the most reliable licences, but only 1 or 2 English calculus lessons.
- Change plan lines 206, 382, 383, 396, 399, 424, 507, 568 and 586. Suggested wording is in data. I did not touch the plan.

## Open questions

- Are the DIKSHA lessons any good? They were counted by title only.
- Will NCERT agree in writing that a paid app may use the search and stream from its servers, or should we keep our own copies? The 109 lessons with a known size add up to 9.4 GB.
- Founders' decision: Gemini's terms bar apps likely to be used by under-18s, and DIKSHA's calculus is for Class 11 and 12. Is the product 18+, or does school content need another model?
- Are Exam Fear's DIKSHA files the same as its YouTube videos? Probably, but not confirmed.
- Does DIKSHA play as well on a phone, in Safari and on the real website? Only Edge on one computer was tested, and the streaming version was not played.
- Will Gemini accept a DIKSHA address directly for files up to 15 MB? This needs a key to test.
- How many usable chain rule videos does Vimeo have? This needs an account and a token, so a founder has to do it.
- Will TIB let a paid product embed its player, and must we register as a commercial customer? Its general terms were not read, and its start and end control was not played.
- Which licence covers OERSI's own metadata? I found no statement.
- What is the public page address for a single DIKSHA lesson, for the credit link? It is not in the notes, so check one by hand.
- How many more calculus lessons does DIKSHA have under 'integration' and 'limits'? Neither word was searched.
- Internet Archive's terms page and SWAYAM's terms could not be read. Odysee, Rumble, BitChute, Bilibili, TikTok and Facebook were not tested.

## Details, tables and working requests

#### 1. Hosts side by side ("chain rule")

| Host | Search without login | Limits | Licence per video | Start and end | Captions | Paid product? | Hits, and how many are usable |
|---|---|---|---|---|---|---|---|
| DIKSHA | Yes | 500,000 calls an hour shown, probably shared | Yes | Both, in our own player (tested) | None found | Licence allows it. Ask NCERT about the search and streaming | 29 results, 24 calculus. 19 name the chain rule = 15 different videos, 12 are Khan copies. **3 usable** |
| OERSI (a search, not a host) | Yes | None published. Real User-Agent required | Yes | Depends on the host | Empty on these hits | API is meant for reuse. Each video follows its own host's rules | 41 videos, 23 English, 19 of those MIT on YouTube. **0 usable English outside YouTube**, 4 open German |
| TIB AV-Portal | Not its own search (robots.txt). Use OERSI or its CC0 file | - | Yes | Both, #t=start,end (read in its code, not played) | Automatic subtitles plus English translation | Commercial users must register. Ask first | 12 via OERSI: 10 German, 2 English research talks |
| PeerTube via Sepia Search | Yes | 50 calls per 10 s per site | Yes, but typed by the uploader | Both, ?start=&stop= | On 35 of the first 100 "calculus" results | Labels can't be trusted | 2 exact hits, both mislabelled Khan copies. **0 usable** |
| Internet Archive | Yes | No number. Slow down on a 429 | Only if the uploader gave one | Embed: start only. Own player: both | Some items | Archive guarantees no rights | 24, all calculus. **0 usable** |
| Wikimedia Commons | Yes | 10 a minute, 200 with a proper User-Agent, 3 at once | Yes, the most reliable | Own player: both. Its embed ignores them | Mostly none | Yes, with credit | 0. "calculus" gives 30, 1 or 2 English lessons |
| media.ccc.de | Yes | Not found | No | Own player | 18 of 25 | Licence mostly not stated | 207 loose hits, 0 of the first 25 are calculus |
| Vimeo | No (401) | 25 a minute on Free | Yes (docs) | Start in address, end by code | Yes, needs a token | Only with written permission | Not measured |
| Dailymotion | Old API yes, new one needs a key | Not found for search | No licence filter | Start in settings, end by code | Listed in the old API | Only with written permission | 4 of the first 100 are calculus |
| NPTEL | No search API | - | Page footer: CC BY-NC-SA | Through YouTube | Transcript PDFs | Only through YouTube's player | None named chain rule in the one course read |
| SWAYAM | Could not confirm | - | - | - | - | - | - |

#### 2. Ranking after YouTube
1. **DIKSHA**, conditions: no Khan copies, letter to NCERT, credit under each clip.
2. **OERSI** as a finder once MIT agrees, with TIB as its first extra player once TIB agrees.

Wikimedia Commons is the backup.

#### 3. Finder code (Python 3.11, standard library only)
What was tested:
- The DIKSHA request body ran live and gave 8 results, 3 of them real lessons.
- The OERSI body ran live on OERSI's older address and gave 23 results, 19 on YouTube. The documented address used below was checked today with a smaller query and gave the same total of 47 resources.
- Everything except fetch() was tested today on saved live answers. DIKSHA kept 3 of 29, OERSI kept 9 of 23 (all MIT on YouTube), and the Jammu and Kashmir length came out as 1,469.6 seconds.
- The file as a whole has not been run against the live services.

Copy on this computer: (temporary folder)/research/hosts/py/open_finder.py (a temp folder, so copy it out).

```python
"""Finder "open": openly licensed lessons outside YouTube. Python 3.11, standard library only."""
import json, re, time, urllib.parse, urllib.request

UA = "YourApp/1.0 (https://your-site.example; contact@your-site.example)"   # OERSI asks for a real name and contact

def fetch(url, body=None):
    """GET, or POST when there is a body. Waits one second first, to be polite."""
    time.sleep(1)
    head, data = {"User-Agent": UA, "Accept": "application/json, */*"}, None
    if body is not None:
        head["Content-Type"], data = "application/json", json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=head), timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def licence_ok(text):
    """Yes only for CC BY, CC BY-SA, CC0 and public domain. NC, ND, empty and unknown are all no."""
    t = (text or "").lower()
    if re.search(r"(?<![a-z])n[cd](?![a-z])", t):
        return False
    return bool(re.search(r"cc[ -]?by|licenses/by|cc0|public ?domain", t))

def diksha(phrase):
    body = {"request": {"query": phrase, "limit": 100, "offset": 0,
        "filters": {"status": ["Live"], "mimeType": ["video/mp4", "video/webm"],
                    "license": ["CC BY 4.0", "CC BY-SA 4.0"], "author": {"!=": ["Khan Academy"]}},
        "fields": ["identifier", "name", "description", "license", "author", "organisation", "medium",
                   "gradeLevel", "subject", "board", "artifactUrl", "streamingUrl", "size"]}}
    result = json.loads(fetch("https://diksha.gov.in/api/content/v1/search", body))["result"]
    return [{"host": "diksha", "id": x["identifier"], "title": x.get("name") or "",
             "maker": x.get("author") or " ".join(x.get("organisation") or []), "licence": x.get("license"),
             "languages": x.get("medium") or [], "seconds": None, "bytes": x.get("size") or None,
             "file": x.get("artifactUrl"), "stream": x.get("streamingUrl"), "embed": None}
            for x in result.get("content") or []]

def stream_seconds(master):
    """DIKSHA gives no length: open the first playlist inside the master and add up its pieces."""
    first = next(line for line in fetch(master).splitlines() if line and not line.startswith("#"))
    parts = re.findall(r"#EXTINF:([\d.]+)", fetch(urllib.parse.urljoin(master, first)))
    return round(sum(map(float, parts)), 1)

def iso_seconds(text):
    """PT01H10M54S -> 4254. Anything else -> None."""
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)(?:\.\d+)?S)?", text or "")
    return sum(int(n or 0) * k for n, k in zip(m.groups(), (3600, 60, 1))) or None if m else None

def oersi(phrase, languages=("en", "hi")):
    body = {"size": 100, "track_total_hits": True,
        "_source": ["id", "name", "description", "license.id", "inLanguage", "duration", "encoding",
                    "creator.name", "mainEntityOfPage.provider.name"],
        "query": {"bool": {
            "must": [{"multi_match": {"query": phrase, "type": "phrase", "fields": ["name^3", "description", "keywords"]}}],
            "filter": [{"term": {"learningResourceType.id": "https://w3id.org/kim/hcrt/video"}},
                       {"terms": {"inLanguage": list(languages)}}]}}}
    out = []
    for x in (h["_source"] for h in json.loads(fetch("https://oersi.org/api/search/oer_data/_search", body))["hits"]["hits"]):
        embed = next((e["embedUrl"] for e in x.get("encoding") or [] if e.get("embedUrl")), "")
        yt = re.search(r"(?:embed/|watch\?v=|youtu\.be/)([\w-]{11})", embed + " " + x["id"])
        host = "youtube" if yt else "tib" if "av.tib.eu" in embed else "other"
        out.append({"host": host, "id": yt[1] if yt else x["id"], "title": x.get("name") or "",
                    "maker": ", ".join(c.get("name", "") for c in x.get("creator") or []),
                    "licence": (x.get("license") or {}).get("id"), "languages": x.get("inLanguage") or [],
                    "seconds": iso_seconds(x.get("duration")), "bytes": None, "file": None, "stream": None, "embed": embed or None})
    return out

def why_not(v, phrase):
    """The yes/no checks. None = keep it. Otherwise the reason, for the log."""
    if v["host"] == "other":
        return "no player for this host"
    if v["host"] != "youtube":                       # YouTube finds go on to the normal YouTube checks instead
        if not licence_ok(v["licence"]):
            return "licence"
        if "khan" in v["maker"].lower():
            return "Khan Academy copy, licence in dispute"
    if not all(w in v["title"].lower() for w in phrase.lower().split()):
        return "title does not name the concept"
    if v["seconds"] is not None and not 120 <= v["seconds"] <= 3 * 3600:
        return "too short or too long"
    return None
```

How to use it (this short part was not run):
```python
kept = [v for v in diksha("chain rule") if why_not(v, "chain rule") is None]
for v in kept:
    v["seconds"] = stream_seconds(v["stream"])       # 2 small requests per lesson
kept = [v for v in kept if why_not(v, "chain rule") is None]
```

For OERSI, add this to "filter" to get open licences only:
```python
{"bool": {"should": [{"prefix": {"license.id": "https://creativecommons.org/licenses/by/"}},
                     {"prefix": {"license.id": "https://creativecommons.org/licenses/by-sa/"}},
                     {"prefix": {"license.id": "https://creativecommons.org/publicdomain/"}}], "minimum_should_match": 1}}
```

#### 4. Player for DIKSHA and other plain files
Same logic as the page that passed in Edge today. The test page was muted and waited 1.5 seconds before jumping.
```html
<video id="v" controls playsinline preload="metadata" width="640"></video>
<script>
function playClip(video, clip, onEnd) {
  let done = false;
  video.src = clip.file;                       // no crossorigin attribute: DIKSHA would refuse it
  video.addEventListener("loadedmetadata", () => { video.currentTime = clip.start; video.play(); }, {once: true});
  video.addEventListener("timeupdate", () => {
    if (!done && video.currentTime >= clip.end) { done = true; video.pause(); onEnd(); }
  });
}
// Call it from a click. Browsers refuse to start sound without one.
</script>
```
The clip stops up to about 0.2 seconds late (63.15 for 63, and 8.18 for 8 with a local file).
TIB iframe address: https://av.tib.eu/player/73301#t=30,90

#### 5. DIKSHA lessons to watch first
Files are at https://obj.diksha.gov.in/ntp-content-production/content/assets/{id}/{file name}. Always take the address from artifactUrl, because 15 of the 118 files sit on another DIKSHA server.

| id | Title | Maker | Licence | Length | Size |
|---|---|---|---|---|---|
| do_31307111779907993611051 | Continuity and Differentiability Part 16 (Chain Rule of Derivative) | Exam Fear | CC BY 4.0 | 10:11 | 17 MB |
| do_31307111784860876811391 | Continuity and Differentiability Part 17 (Example Chain Rule Derivative) | Exam Fear | CC BY 4.0 | 8:29 | 29 MB |
| do_31341568173910425613466 | Differentiation Chain Rule | Jammu And Kashmir | CC BY 4.0 | 24:30 | 759 MB |

- The 759 MB file keeps its index at the end, so play its streaming version.
- NCERT's own lessons: Limits and Derivatives I to VI (I = do_31310852713771008014204) and Application of Derivatives Ep 2 to 4 (Ep 2 = do_3131007385951846401667), all CC BY-SA 4.0. Most give no size.
- One full record: GET https://diksha.gov.in/api/content/v1/read/{id}
- Records also carry play counts. Ignore them: they measure popularity, not quality.

#### 6. How Gemini can read a file that is not on YouTube
| Way | Limit | DIKSHA calculus lessons that fit |
|---|---|---|
| Give the address | 15 MB per file | 24 |
| Send inside the request | 100 MB per request | 58 more by file size, but encoding makes the request bigger |
| Upload first | 2 GB per file, 20 GB per project, kept 48 hours | all 109 with a known size |

9 of the 118 give no size. Ask the file server for bytes 0-1 and read the total from the Content-Range header.

#### 7. Requests for the backup hosts (both ran live)
Commons:
```
https://commons.wikimedia.org/w/api.php?action=query&format=json&formatversion=2&generator=search&gsrsearch=calculus filetype:video&gsrnamespace=6&gsrlimit=50&gsrinfo=totalhits&prop=videoinfo&viprop=url|size|mime|mediatype|extmetadata&viextmetadatafilter=LicenseShortName|LicenseUrl|License|UsageTerms|Artist|ImageDescription|AttributionRequired|Restrictions&maxlag=5
```
Sepia Search (licence 1 = BY, 2 = BY-SA, 7 = public domain):
```
https://sepiasearch.org/api/v1/search/videos?search=calculus&count=100&start=0&licenceOneOf=1&licenceOneOf=2&licenceOneOf=7&languageOneOf=en
```

#### 8. Letters for the founders to send
| To | Ask |
|---|---|
| NCERT, DIKSHA team (address on its terms page) | May a paid app use the public search and stream the files, or should we host copies? Is the CC BY label on Khan Academy videos right? |
| TIB AV-Portal | May a paid product embed the player for CC BY and CC BY-SA videos? Must we register as a commercial customer? |
| Vimeo | Written permission to charge users (Developer Addendum 3.5) |
| Dailymotion | Written approval for commercial use (Terms 6.8) and automated access (2.6) |
| Khan Academy | May a paid product show the copies on DIKSHA? |

#### 9. Plan lines to change (not applied)
| Line | Says now | Suggested |
|---|---|---|
| 206 | Player APIs of YouTube, Vimeo and other hosts | YouTube's player API, plus a plain HTML video player for open hosts |
| 382 | Vimeo and Dailymotion are the second source after YouTube | Built in the MVP but switched off until each gives written permission |
| 383 | PeerTube, Commons and Internet Archive are the best extra source | DIKSHA and OERSI first, Commons third. PeerTube and Archive only when a person has checked the licence, because uploaders' labels were wrong |
| 396 | youtube, vimeo, file | youtube, diksha (html5Adapter), tib, file, and vimeo (off) |
| 399 | Example clip on Vimeo | { host: "diksha", videoId: "do_31307111779907993611051", start: 60, end: 240 } |
| 424 | Nobody offers search across all video hosts | No search covers every host. Google Videos, Brave and SearXNG cover many, but give no licence, and Brave forbids keeping results. Searches with licences exist only for open libraries (OERSI, Sepia Search). Citations stay a good way to find great video elsewhere |
| 507 | Clips from YouTube, Vimeo and open video libraries | Clips from YouTube and open video libraries, DIKSHA first |
| 568 | YouTube, Vimeo SDK, PeerTube embed, plain HTML video | YouTube, plain HTML video, TIB player. Vimeo SDK after permission. PeerTube only for hand-checked items |
| 586 | Hand-made course from YouTube and Vimeo | Hand-made course from YouTube and DIKSHA |

#### 10. What I checked myself today
Seven small requests plus one short browser playback: the OERSI address, three DIKSHA file checks, one web search, and Google's robots.txt and file input page. The browser fetched the parts of the DIKSHA file it needed by itself. Everything else comes from the saved notes. No account, no key, and nothing was written to the project folder.
