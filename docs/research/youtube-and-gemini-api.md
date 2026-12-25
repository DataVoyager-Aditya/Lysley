# Facts about the YouTube and Gemini APIs

Researched by Claude on 22 December 2026 for the design of the search. Terms and limits change: check again before building on something old.

**Written for the first design.** Since then the AI finds teachers and picks clips by itself. So leave out the advice
about lists and ratings made by hand. [The design](../../search/DESIGN.md) says how it works now.

## Corrected after a second check

A second agent tried to prove this report wrong, on the same day. These points replace what the text below says:

- **Whether Gemini may open YouTube links in our app is an open question, not a detail.** YouTube's policies (III.I) allow only its own API services for getting at its videos, and don't name Gemini. Read literally, that stands in the way. Two developers asked Google the same on its Gemini forum in October and November 2026 and got no permission. Ask through [YouTube's compliance form](https://support.google.com/youtube/contact/yt_api_form) before launch.
- **No other model can take over for YouTube videos.** Downloading them is not allowed either (III.E.1). If the answer is no, a person has to watch them.
- **Google Cloud is no way round the rule about under-18s.** Its terms contain the same one.
- **Skip the tests with only the transcript or only the sound of a YouTube link.** YouTube's policies (III.I) forbid separating the sound or the picture of its videos. Always read both together.
- **The number of questions may run out before the eight hours do.** At 20 a day and one video per question, five reads per concept make four concepts a day, and ten reads make two. Several videos fit into one question (up to 10).
- **The 30 days also count for the finished library.** Every clip we chose has to be looked up again within 30 days. That costs 1 unit per 50 videos, and the same call checks whether it is marked as made for kids.

## In short

One videos.list call costs 1 unit and returns 50 videos with length, captions flag, licence, embedding, region limits, language and kids status. Search is scarce: 100 calls a day in its own bucket. Everything else shares 10,000 units, and listing a 1,000-video channel with details costs 41, so let hand-picked channels and web recommendations feed the pool and use search for gaps.

Three traps affect the code. A used-up search bucket reportedly returns HTTP 429 rateLimitExceeded, not the documented 403. A channel with no public uploads returns 404. "caption": "false" can still mean automatic captions exist.

Both services reset at midnight Pacific: 13:30 IST in winter, 12:30 in summer. Tested helper code is in data.

For Gemini, use the newer Interactions endpoint; the older one reportedly feeds in the whole soundtrack of clipped YouTube links. Reported free limits are 20 requests a day on main Flash models, 500 on Flash-Lite. Google does not say whether its 8-hour YouTube cap counts clips or full videos, or whether the transcript layer works on YouTube links. Small test calls should settle the first; the second is off the table (see the corrections above).

Gemini's terms bar apps likely to be used by under-18s. Decide on that first.

## What we found

- **YouTube's daily quota is three separate buckets: 100 search.list calls, 100 videos.insert calls, and 10,000 units for everything else. videos.list, channels.list and playlistItems.list cost 1 unit each.** (read on the official page). Quota Calculator page: search.list has its own bucket at 1 per call, and every extra result page is another call. captions.list costs 50. [Source](https://developers.google.com/youtube/data/determine_quota_cost)
- **Failed calls cost quota too: at least one unit each.** (read on the official page). The page says all API requests, including invalid ones, cost at least one point. Count the call before sending it. [Source](https://developers.google.com/youtube/data/determine_quota_cost)
- **There are also per-minute limits: 100 search calls a minute and 1,800,000 general queries a minute.** (from someone else's page). Two developers copied these rows from their Google Cloud Quotas screen (Nov 2026 and Aug 2026). [Source](https://github.com/Choi1999/YOUTOPIA/pull/47)
- **videos.list takes up to 50 IDs per call, and private, deleted or wrong IDs are silently left out of items instead of causing an error.** (read on the official page). id parameter: up to 50 IDs per request; invalid or inaccessible IDs are omitted from items. Compare IDs sent with IDs returned. [Source](https://developers.google.com/youtube/data/reference/rest/v3/videos/list)
- **contentDetails.duration is ISO 8601 text such as PT15M51S, PT1H2M3S or P1DT2H3M4S. Live broadcasts return P0D, and upcoming or active live premieres have no duration field.** (read on the official page). videos resource, contentDetails.duration. [Source](https://developers.google.com/youtube/data/reference/rest/v3/videos)
- **contentDetails.caption is the text "true" or "false", not a JSON boolean.** (read on the official page). Typed as string in the videos resource and in the live discovery document (revision 20261221). The docs do not say whether automatic captions count. [Source](https://developers.google.com/youtube/data/reference/rest/v3/videos)
- **caption "false" does not mean a video has no captions: automatic captions are not counted.** (from someone else's page). One project compared real videos.list and captions.list responses on 2026-11-14: videos with "false" had only automatic tracks. Stack Overflow question 70774309 (2022) reports the same. [Source](https://github.com/MKoichiro/youtube-mcp-server/pull/56)
- **status holds license (youtube or creativeCommon), embeddable (boolean), privacyStatus (public, unlisted, private), uploadStatus (uploaded, processed, failed, rejected, deleted) and madeForKids (boolean, visible to anyone). selfDeclaredMadeForKids is only shown to the owner.** (read on the official page). videos resource, status part. embeddable true can still be blocked by policy or Content ID. [Source](https://developers.google.com/youtube/data/reference/rest/v3/videos)
- **contentDetails.regionRestriction holds either allowed or blocked, never both. If allowed exists and India is not in it, the video is blocked in India. An empty allowed list means blocked everywhere; an empty blocked list means viewable everywhere.** (read on the official page). videos resource. No object at all meaning no restriction is my inference; the page does not state it. [Source](https://developers.google.com/youtube/data/reference/rest/v3/videos)
- **An age-restricted video has contentDetails.contentRating.ytRating = "ytAgeRestricted". A missing or empty contentRating means it is not flagged as age-restricted.** (read on the official page). Value listed in the videos resource; the meaning of absence comes from the revision history entry of 2013. [Source](https://developers.google.com/youtube/data/revision_history)
- **snippet.liveBroadcastContent is none, live or upcoming. A finished stream shows none, but it still has a liveStreamingDetails object.** (read on the official page). videos resource: completed is not returned for videos; liveStreamingDetails exists only for upcoming, live or completed broadcasts. [Source](https://developers.google.com/youtube/data/reference/rest/v3/videos)
- **snippet.defaultAudioLanguage (spoken language) and snippet.defaultLanguage (title and description language) are optional, and the docs do not say what a missing value means.** (read on the official page). videos resource, snippet part. Treat missing as unknown, not as not English. [Source](https://developers.google.com/youtube/data/reference/rest/v3/videos)
- **status.containsSyntheticMedia cannot be used as a filter: the current reference says videos.list does not return it.** (read on the official page). The videos resource says it is echoed only in write responses. The revision history entry of 30 Oct 2024 says it is returned when set, so Google's own pages disagree. [Source](https://developers.google.com/youtube/data/reference/rest/v3/videos)
- **A missing hasPaidProductPlacement means unknown, not no: since 16 Nov 2026 it no longer defaults to false.** (read on the official page). Revision history entry for paidProductPlacementDetails.hasPaidProductPlacement. [Source](https://developers.google.com/youtube/data/revision_history)
- **To list a channel: channels.list with forHandle gives contentDetails.relatedPlaylists.uploads, then playlistItems.list pages through that playlist 50 at a time.** (read on the official page). forHandle accepts the name with or without @, exactly one filter per call. Up to 50 channel IDs fit in one call with id=. [Source](https://developers.google.com/youtube/data/reference/rest/v3/channels/list)
- **A channel with N uploads costs 1 + N/50 units to list (rounded up), plus N/50 more for full details: 41 units for 1,000 uploads, 201 for 5,000.** (read on the official page). Calculated from the documented 1 unit per call and 50 items per page. Skip the first unit once the uploads playlist ID is saved. [Source](https://developers.google.com/youtube/data/determine_quota_cost)
- **The uploads playlist stops at 20,000 videos.** (from someone else's page). Two developers hit it in 2020 (channels with 57,849 and 23,708 videos); one answer cites YouTube staff saying it is by design. Not in the official docs and not re-checked recently. [Source](https://stackoverflow.com/questions/64878654/is-there-a-maximum-number-of-videos-in-an-uploads-playlist-to-iterate-through)
- **A channel with no public uploads still gives an uploads playlist ID, but listing it returns 404 playlistNotFound.** (from someone else's page). Checked against the live API by one project on 2026-12-19 (6 of 203 channels); several other projects report the same. Treat it as an empty list. [Source](https://github.com/tkotosz/personal-hub-sync/pull/10)
- **Looking up a channel that does not exist returns HTTP 200 with pageInfo.totalResults 0 and no items key at all.** (from someone else's page). Full bodies shown in 2024 and re-checked in Nov 2026, for channel IDs. Use response.get("items", []). An unknown handle probably behaves the same; that is in the test list. [Source](https://github.com/DIYgod/RSSHub/issues/14805)
- **A handle can move to a different channel, so store the channel ID and not the @handle.** (from someone else's page). A well-known creator changed handle in Oct 2026 and the old handle now belongs to an unrelated empty channel. [Source](https://github.com/Goodheart-Labs/cn-return-bot/pull/798)
- **A channel's uploads playlist can contain videos owned by another channel.** (from someone else's page). Seen on an artist channel in Dec 2026. Check snippet.channelId from videos.list before crediting a hand-picked channel. [Source](https://github.com/tkotosz/personal-hub-sync/pull/10)
- **These search filters need type=video or the call fails with 400: eventType, videoCaption, videoCategoryId, videoDefinition, videoDimension, videoDuration, videoEmbeddable, videoLicense, videoSyndicated, videoType, videoPaidProductPlacement, location.** (read on the official page). Archived official search.list page (last updated 2026-09-14) plus the current errors page. The current search page is much shorter. [Source](https://web.archive.org/web/20261013091603/https://developers.google.com/youtube/v3/docs/search/list)
- **videoDuration: short is under 4 minutes, medium is 4 to 20 minutes, long is over 20 minutes. One value per call.** (read on the official page). Archived official search.list page. [Source](https://web.archive.org/web/20261013091603/https://developers.google.com/youtube/v3/docs/search/list)
- **relevanceLanguage is a preference and not a filter: very relevant results in other languages still appear. regionCode limits results to videos viewable in that country; it does not mean popular there.** (read on the official page). Archived official search.list page. regionCode defaults to US, and an unsupported code may silently become another region. [Source](https://web.archive.org/web/20261013091603/https://developers.google.com/youtube/v3/docs/search/list)
- **A search page holds at most 50 results and can hold fewer even when more exist. totalResults is only an estimate, so follow nextPageToken.** (read on the official page). maxResults 0 to 50, default 5, in the live discovery document; paging notes on the archived page. [Source](https://web.archive.org/web/20261013091603/https://developers.google.com/youtube/v3/docs/search/list)
- **Google documents a cap of 500 videos when searching inside one channel. For ordinary queries, about 500 is reported by researchers only.** (read on the official page). The 500 note covers channelId plus type=video. The general figure (10 pages of 50) comes from arXiv 2506.04422 and 2506.11727. [Source](https://web.archive.org/web/20261013091603/https://developers.google.com/youtube/v3/docs/search/list)
- **The same search returns different videos at different times, and older videos become harder to find.** (from someone else's page). An audit repeated one query ten times and the pool grew from 456 to 773 videos; findability fell sharply 20 to 60 days after publishing. It advises several wordings per topic. [Source](https://arxiv.org/html/2506.11727v2)
- **A wrong API key gives HTTP 400, and its old-style reason is badRequest, the same as for a bad parameter. Only error.details[].reason (API_KEY_INVALID) tells them apart.** (we called it and saw the answer). Called videos, search and playlistItems with the fake key NOT_A_REAL_KEY on 22 Dec 2026. Calling with no key gives 403 with reason ACCESS_DENIED. [Source](https://youtube.googleapis.com/youtube/v3/videos)
- **The key can go in the X-Goog-Api-Key header instead of the web address, and Google recommends that.** (we called it and saw the answer). A fake key in the header gave API_KEY_INVALID and not the no-key error, so the header is read. The best-practices page warns against putting keys in URLs. [Source](https://docs.cloud.google.com/docs/authentication/api-keys-best-practices)
- **The documented YouTube error codes are quotaExceeded 403, rateLimitExceeded 403, badRequest 400, forbidden 403, notFound 404, backendError 503, invalidPageToken 400, playlistNotFound 404 and playlistItemsNotAccessible 403.** (read on the official page). YouTube Data API errors page, updated 2026-12-11. [Source](https://developers.google.com/youtube/data/reference/rest/v3/errors)
- **In practice a used-up search bucket returns HTTP 429 with reason rateLimitExceeded and a message naming Search Queries per day. Other calls on the same key keep working.** (from someone else's page). Full error text in one 2026-09-30 issue; four other projects report the same between Aug and Dec 2026. One project reports reason quotaExceeded, so decide by the message text. [Source](https://github.com/HeroesReplay/HeroesReplay/issues/108)
- **A used-up general bucket returns HTTP 403 with reason quotaExceeded and domain youtube.quota.** (from someone else's page). Seen in public issues dated 2026-12-16 and 2026-12-03, and it matches the documented code. [Source](https://github.com/kongkeat938/ai-content-lab/issues/484)
- **If the API is not switched on for the project, the answer is 403 with SERVICE_DISABLED (older name accessNotConfigured).** (from someone else's page). SERVICE_DISABLED was seen for youtube.googleapis.com in production logs in Nov 2026 and is defined in Google's public error list. The full older body is in data. [Source](https://github.com/agencia24por7/platform/pull/14)
- **If a valid key is not allowed to use YouTube, the answer is 403 PERMISSION_DENIED with a message saying requests to this API method are blocked (reason API_KEY_SERVICE_BLOCKED).** (from someone else's page). Exact production message for search in an Aug 2026 pull request; the reason code is defined in Google's error_reason.proto. [Source](https://github.com/empresaexemplo9-gif/nexo-social/pull/23)
- **A mistyped API path returns an HTML 404 page and not JSON, so error reading must survive a JSON failure.** (we called it and saw the answer). Called /youtube/v3/nosuchmethod. [Source](https://youtube.googleapis.com/youtube/v3/nosuchmethod)
- **videoTrainability.get works with no key and no quota, so it is a free test that the network code works.** (we called it and saw the answer). HTTP 200 with permitted None for a real ID and also for a nonsense ID. It says nothing about quality or existence. [Source](https://youtube.googleapis.com/youtube/v3/videoTrainability?id=7lCDEYXw3mM)
- **Daily quotas reset at midnight Pacific Time.** (read on the official page). Stated on the YouTube quota page and, for all Google Cloud per-day quotas, on the Cloud quotas overview page. [Source](https://docs.cloud.google.com/docs/quotas/overview)
- **Python's zoneinfo cannot find America/Los_Angeles on this Windows machine, so the reset time must be calculated by rule.** (we called it and saw the answer). Python 3.11.0 raised ZoneInfoNotFoundError. [Source](https://docs.python.org/3.11/library/zoneinfo.html)
- **US clocks go forward at 02:00 on the second Sunday of March and back at 02:00 on the first Sunday of November. No US change is planned.** (read on the official page). NIST page. The IANA time zone news up to release 2026f (27 Oct 2026) lists changes for parts of Canada and Cuba but none for the US. [Source](https://www.nist.gov/pml/time-and-frequency-division/popular-links/daylight-saving-time-dst)
- **The standard-library reset function in data is correct for 2026 to 2030.** (we called it and saw the answer). Compared 87,648 half-hour moments with Windows' own Pacific time table: 0 mismatches in offset or reset time. [Source](https://data.iana.org/time-zones/tzdb/NEWS)
- **One developer saw the Gemini daily quota reset 40 to 70 minutes late on 2 Nov 2026, the first reset after the clocks changed, with a retry hint of about 24 hours.** (from someone else's page). Refused from 08:02 until at least 08:40 UTC, working again by 09:11 UTC. No reply from Google. Do not blindly obey a 24-hour wait right after a reset. [Source](https://discuss.ai.google.dev/t/free-tier-daily-quota-not-reset-at-midnight-pacific-on-2-nov-2026-429-limit-500-after-one-request-gemini-3-5-flash-lite/197849)
- **The Google Cloud console now makes you add at least one API restriction when you create a key, and an API must be enabled before you can pick it.** (read on the official page). Manage API keys page. Full beginner steps are in data. [Source](https://docs.cloud.google.com/docs/authentication/api-keys)
- **YouTube and Gemini need separate keys: keys made in AI Studio only work for the Gemini API.** (read on the official page). Since 28 May 2026 AI Studio creates authorization keys, restricted to the Gemini API by default. One project hit the blocked-key error by reusing its Gemini key for YouTube. [Source](https://aistudio.google.com/docs/api-key)
- **YouTube API data fetched with a plain key may be stored for at most 30 days before it is refreshed or deleted, and one app must use one project (no extra projects to gain quota).** (read on the official page). YouTube developer policies. Separate development and production projects are given as acceptable. [Source](https://developers.google.com/youtube/terms/developer-policies)
- **Gemini models with a free tier now include gemini-helium, gemini-4-hydrogen, 3.8 Flash, 3.6 Flash, 3.5 Flash-Lite, 3.1 Flash-Lite, 3 Flash Preview, Decision 1 and 2 and Embedding 1 and 2. Carbon, Neon and 3.1 Pro have none.** (read on the official page). Pricing page, free tier column. [Source](https://aistudio.google.com/docs/pricing)
- **Google does not publish requests per day for the main free models; they are shown only inside AI Studio. It does publish some others, such as Decision 1 and 2 at 200 a minute and 10,000 a day.** (read on the official page). Rate limits page. Limits are per project and not per key. [Source](https://aistudio.google.com/docs/rate-limits)
- **Reported free limits are 5 requests a minute and 20 a day for 4 Hydrogen, 3.8, 3.6 and 3 Flash, and 15 a minute and 500 a day for 3.5 and 3.1 Flash-Lite, all with 250,000 input tokens a minute.** (from someone else's page). Table copied from an AI Studio screen on 2026-12-08. Separate reports agree on 20 for Hydrogen and 3.8 Flash and 500 for 3.5 Flash-Lite. [Source](https://github.com/mnfst/awesome-free-llm-apis/issues/298)
- **I found no figure for gemini-helium's free requests per day.** (could not confirm). The model is new this month and missing from the 8 December table. Read it in AI Studio; no call is needed. [Source](https://aistudio.google.com/docs/rate-limits)
- **The free tier allows at most 8 hours of YouTube video per day, public videos only, and up to 10 videos in one request.** (read on the official page). Video understanding guide, YouTube section. The feature is a preview, free for now, and its limits are likely to change. [Source](https://aistudio.google.com/docs/video-understanding#youtube)
- **Whether the 8-hour counter uses the clip length or the full video length is not stated anywhere I could find.** (could not confirm). Checked the guide, rate limits, changelog, API reference and forum. Another developer lists the same open question on 2026-12-13. [Source](https://github.com/becked/per-ankh/issues/478)
- **Google says tokens are billed only for the clipped part and the chosen layers.** (read on the official page). Customize video processing section. It speaks of tokens only and does not mention the daily hours. [Source](https://aistudio.google.com/docs/video-understanding#customize-video-processing)
- **On the newer Interactions endpoint, clipping a YouTube link works and is billed for the clip only.** (from someone else's page). A 20-minute part of a 4 h 14 min video used 37,921 tokens at 0.1 frames a second; clip-only arithmetic gives 37,920. A second team saw the same pattern in Dec 2026. [Source](https://github.com/publick-org/publick-engine/pull/180)
- **On the older generateContent endpoint, clipping a YouTube link has cut only the pictures since 19 Aug 2026; the whole soundtrack is still sent and billed.** (from someone else's page). A 10-second window on a 7,650-second video cost 191,914 tokens. It also changed the model's verdicts, because it heard the full video. The thread closed with no answer from Google, so it may or may not be fixed. [Source](https://discuss.ai.google.dev/t/videometadata-clipping-on-youtube-urls-no-longer-clips-audio-frames-still-clipped-20x-token-inflation-on-long-videos/178970)
- **Whether the transcript layer works with YouTube links is not documented, and I found no report of anyone trying it.** (could not confirm). content_layers with transcript was added on 18 Nov 2026. Every layer example uses an uploaded file. The API reference lists the field for any video and shows a YouTube link as its only example, without layers. [Source](https://aistudio.google.com/docs/video-understanding#video-content-layers)
- **Reports conflict on asking for only the audio layer of a YouTube link: one team got invented text, another got a good transcript.** (from someone else's page). Invented text on 3.1 Flash-Lite (2026-12-10). Agreement of 0.79 to 0.96 with a kept transcript in another project (2026-12-15, https://github.com/publick-org/publick-engine/pull/657). Any single-layer result must be checked against real captions. [Source](https://github.com/getcommunityone/open-navigator/issues/3042)
- **With the default layers (pictures and sound), reading speech from a YouTube link is accurate.** (from someone else's page). 3.8 Flash on a five-minute NASA video: 1.24% word errors against official captions, and all segment times within 1.4 seconds. Times were dropped unless a JSON schema demanded them. [Source](https://github.com/google-gemini/gemini-api-cli/issues/176)
- **Lowering the frame rate cuts the cost from about 91 to 29 tokens a second with equal or better text.** (from someone else's page). Measured at 1 and 0.05 frames a second on a 124-minute meeting. [Source](https://github.com/getcommunityone/open-navigator/issues/3042)
- **For a clipped request, Gemini gives times counted from the start of the whole video and not from the clip.** (from someone else's page). Two teams report it, one of them even when the prompt asked for clip time. Detect it in code and do not add the offset blindly. [Source](https://github.com/publick-org/publick-engine/pull/180)
- **The Interactions endpoint has two error shapes: text codes such as quota_exceeded and rate_limit_exceeded, and for key problems the older numeric shape wrapped in a list.** (we called it and saw the answer). A fake key returned a JSON list containing one error with code 400 and API_KEY_INVALID. The text codes come from the API errors page, which separates daily (quota_exceeded) from per-minute limits. [Source](https://aistudio.google.com/docs/api-errors)
- **The free tier is often overloaded and answers 503.** (from someone else's page). On 2026-12-22 a developer got 0 of 4 answers from Helium and 7 of 7 from 3 Flash Preview. Forum users report repeated 503s on Hydrogen and 3.8 Flash in December. [Source](https://github.com/shihabshahrier/freelm/pull/16)
- **Checking on a background job may use up the daily request limit.** (from someone else's page). One user saw a single job use 12 of 20 daily requests through polling. Google staff replied on 2026-12-14 that polls should not count and that they are investigating. [Source](https://discuss.ai.google.dev/t/interactions-api-polling-get-interactions-id-counts-against-model-generation-rpm-rpd-limits/212080)
- **A Gemini project created outside AI Studio must be verified with a phone before it can use the free tier.** (read on the official page). Otherwise calls return 403 FREE_TIER_VERIFICATION_REQUIRED. Uses a QR code on an Android phone or iPhone; billing is the alternative. [Source](https://aistudio.google.com/docs/verification)
- **Gemini's terms forbid using the API in an app directed at, or likely to be used by, people under 18.** (read on the official page). Gemini API Additional Terms, effective 23 March 2026. A study app that starts with calculus is likely to attract school students. [Source](https://aistudio.google.com/docs/terms)
- **On the free tier, Google may use inputs and outputs to improve its products and people may read them. Users in the EEA, Switzerland and the UK must be served from the paid tier.** (read on the official page). Same terms page. Send no learner data on the free tier. [Source](https://aistudio.google.com/docs/terms)

## Advice

- Decide the under-18 question before building the reading step on Gemini. If school students are part of the audience, the current terms rule it out, whatever the technical results are.
- Build the candidate pool mainly from hand-picked channels and web recommendations, and cap search at about 8 calls per concept. That allows roughly 12 concepts a day on 100 search calls, while channel listing draws on the separate 10,000 units.
- Never request the statistics part, and never use order=viewCount or order=rating. Then likes and views cannot leak into the system by accident.
- Do not filter on captions. Neither videoCaption=closedCaption nor caption == "false" is a fair reason to drop a video, because automatic captions are reportedly not counted.
- Reject a video outright only on clear values: not public, not embeddable, uploadStatus other than processed, live or upcoming, blocked in India, or ytAgeRestricted. Treat every missing field as unknown and let it through.
- Save the channel ID and uploads playlist ID, not just the @handle. After the first full listing, fetch only the first page to find new videos.
- Send both API keys in the request header, and never log a full URL or a raw exception. One project leaked its key into logs that way (https://github.com/dzivkovi/video-intel/pull/317).
- Keep two counters on disk, search calls and general units, filed under the Pacific date. Add to them before sending, because failed calls count too.
- Use read_error from data for every failure. When a daily limit is hit, stop only that bucket. After a reset add 10 minutes, and if still refused, try once an hour rather than waiting a full day.
- Store fetched_at with every YouTube record, and refresh or delete it within 30 days.
- Open files with encoding="utf-8" and call sys.stdout.reconfigure(encoding="utf-8") at the start. Printing an emoji crashed Python on this machine's default console, and video titles contain emoji and Hindi.
- Call Gemini only through the Interactions endpoint, and always send processing with type static, start_offset, end_offset and a low fps such as 0.1. Defaults differ between models, and the older endpoint reportedly plays the model the whole soundtrack.
- After every clipped read, compare usage.total_input_tokens with clip_seconds x (fps x 66 + 25). If it is more than 1.5 times that, the clip was not honoured: discard the verdict and stop.
- Ask for JSON with a schema that requires start and end times, set thinking_level to low, and check that the first time falls inside the clip. One team got empty answers at the default thinking level.
- Keep reads short and wait for the answer directly instead of using background jobs. Retry a 400 on a YouTube link up to twice, because one developer saw 3 to 6% of identical valid requests fail that way (https://discuss.ai.google.dev/t/125883), and back off on 503.
- Plan around the request limit first. At a reported 20 requests a day, reading five videos separately covers four concepts a day on a main Flash model. Use Flash-Lite for volume and the stronger models for the final few.
- Until the test shows otherwise, count each video's full length against the 8 hours in your own ledger.
- Make the Gemini key in AI Studio, in its default project with billing off, and the YouTube key in a separate Google Cloud project. This avoids the phone verification step.
- When both keys exist, run the test list in data before writing the reading step: 5 YouTube units, 2 search calls and 4 small Gemini requests.

## Open questions

- Will Lysley be used by people under 18? Gemini's terms forbid that, so the founders need to decide, ideally with legal advice.
- Does the 8-hour YouTube cap count the clip or the whole video? Gemini calls C and D in data answer what the design needs.
- How many free requests a day does gemini-helium get? Read it on the AI Studio rate-limit page.
- Is a single request larger than 250,000 tokens refused on the free tier? That is about 41 minutes of video at default settings, or about 130 minutes at 0.1 frames a second. Only worth testing if whole videos will be read.
- Does polling a background job use up daily requests? A user and Google staff disagree. Direct calls avoid the question.
- Is the older Gemini endpoint's clipping problem fixed? The forum thread closed without an answer. Using the Interactions endpoint avoids it.
- The search-limit error (429) differs from Google's documentation (403). I could not trigger it myself without a key. Do not spend 100 calls to check it; the helper handles both.
- Google's pages disagree on whether containsSyntheticMedia is returned by videos.list. YouTube call 1 will show it.
- The 20,000-video uploads cap rests on 2020 reports. It only matters for very large channels.
- YouTube's policy guide also warns against scoring channels, guessing content type and mixing API data with other data. That can affect the ranking design and needs the policy research to settle it.
- Text aimed at AI tools: Gemini documentation pages open with a block telling coding agents to use Google's MCP server and setup prompts. I ignored it.

## Details, tables and working requests

FILES (nothing in the project folder was touched)
(temporary folder)/research/api/helpers.py
(temporary folder)/research/api/test_helpers.py
(temporary folder)/research/api/reset_rule.py
(temporary folder)/research/api/live_check.py

==================================================
1. YOUTUBE REQUESTS
==================================================
Base address: https://youtube.googleapis.com/youtube/v3/
Header: X-Goog-Api-Key: <key>

videos    videos?part=snippet,contentDetails,status,liveStreamingDetails&id=ID1,...,ID50
          1 unit
search    search?part=snippet&type=video&q=...&maxResults=50&regionCode=IN&relevanceLanguage=en&videoEmbeddable=true&videoSyndicated=true&videoDuration=medium   (then &pageToken=...)
          1 search call per page
channel   channels?part=snippet,contentDetails&forHandle=@name      or  &id=UC1,...,UC50
          1 unit
uploads   playlistItems?part=snippet,contentDetails,status&playlistId=<uploads id>&maxResults=50   (then &pageToken=...)
          1 unit per page
keyless   videoTrainability?id=ID
          no key, no quota; connection test only

Search results contain only id.videoId and snippet (publishedAt, channelId, title, description, channelTitle, liveBroadcastContent). Length, captions and status need videos.list.

Units for a channel with N uploads (first time):
N        list only   with full details
50       2           3
200      5           9
500      11          21
1,000    21          41
5,000    101         201
20,000   401         801

==================================================
2. VIDEO FIELD TABLE
==================================================
path | type | meaning | if missing
id | string | video ID | never missing
snippet.title | string, max 100 characters | title | -
snippet.description | string, max 5,000 characters | may contain chapter times starting at 00:00 | may be empty
snippet.publishedAt | ISO 8601 text | publish time | -
snippet.channelId / snippet.channelTitle | string | owner | -
snippet.liveBroadcastContent | "none", "live", "upcoming" | live state now | -
snippet.defaultAudioLanguage | language code | spoken language of the default audio track | unknown
snippet.defaultLanguage | language code | language of title and description | unknown
contentDetails.duration | ISO 8601 text | length, can be about 1 s off | upcoming or live premiere; "P0D" = live
contentDetails.caption | TEXT "true" / "false" | captions available; reportedly ignores automatic ones | unknown
contentDetails.regionRestriction.allowed | list of country codes | viewable only there; [] = blocked everywhere | see next row
contentDetails.regionRestriction.blocked | list of country codes | blocked there; [] = viewable everywhere | no regionRestriction object = no limit (inferred)
contentDetails.contentRating.ytRating | "ytAgeRestricted" | age-restricted | not flagged
status.uploadStatus | uploaded, processed, failed, rejected, deleted | keep only processed | -
status.privacyStatus | public, unlisted, private | - | -
status.license | youtube, creativeCommon | - | -
status.embeddable | boolean | may be played on other sites; policy or Content ID can still block it | unknown
status.madeForKids | boolean | child-directed; tracking must be off for these embeds | unknown
status.containsSyntheticMedia | boolean | documented as not returned by videos.list | ignore this field
liveStreamingDetails | object | is or was a live broadcast | normal upload
paidProductPlacementDetails.hasPaidProductPlacement | boolean | paid promotion (needs its own part) | unknown

Playlist item fields: contentDetails.videoId, contentDetails.videoPublishedAt (missing for private or deleted videos), status.privacyStatus, snippet.videoOwnerChannelId. Titles "Private video" and "Deleted video" are placeholders.

==================================================
3. SAMPLE ERROR BODIES
==================================================
[live] wrong key, HTTP 400
{"error":{"code":400,"message":"API key not valid. Please pass a valid API key.","errors":[{"message":"API key not valid. Please pass a valid API key.","domain":"global","reason":"badRequest"}],"status":"INVALID_ARGUMENT","details":[{"@type":"type.googleapis.com/google.rpc.ErrorInfo","reason":"API_KEY_INVALID","domain":"googleapis.com","metadata":{"service":"youtube.googleapis.com"}},{"@type":"type.googleapis.com/google.rpc.LocalizedMessage","locale":"en-US","message":"API key not valid. Please pass a valid API key."}]}}

[live] no key, HTTP 403
{"error":{"code":403,"message":"Permission denied on the service.","errors":[{"message":"Permission denied on the service.","domain":"global","reason":"forbidden"}],"status":"PERMISSION_DENIED","details":[{"@type":"type.googleapis.com/google.rpc.ErrorInfo","reason":"ACCESS_DENIED","domain":"googleapis.com","metadata":{"service":"youtube.googleapis.com"}}]}}

[live] required parameter missing, HTTP 400 (no status, no details)
{"error":{"code":400,"message":"No filter selected. Expected one of: id","errors":[{"message":"No filter selected. Expected one of: id","domain":"youtube.parameter","reason":"missingRequiredParameter","location":"parameters.","locationType":"other"}]}}

[live] wrong path: HTTP 404 with an HTML page, not JSON

[reported] search bucket used up, HTTP 429
error.errors[0]: domain "global", reason "rateLimitExceeded"
message: Quota exceeded for quota metric 'Search Queries' and limit 'Search Queries per day' of service 'youtube.googleapis.com' for consumer 'project_number:<NUMBER>'.
The per-minute version says 'Search Queries per minute'.

[reported] general 10,000 units used up, HTTP 403
error.errors[0]: domain "youtube.quota", reason "quotaExceeded"
message: The request cannot be completed because you have exceeded your <a href="/youtube/data/getting-started#quota">quota</a>.

[reported, 2020 body; the 2026 reason is SERVICE_DISABLED] API not enabled, HTTP 403
{"error":{"errors":[{"domain":"usageLimits","reason":"accessNotConfigured","message":"Access Not Configured. YouTube Data API has not been used in project <NUMBER> before or it is disabled. ...","extendedHelp":"https://console.developers.google.com/apis/api/youtube.googleapis.com/overview?project=<NUMBER>"}],"code":403,"message":"..."}}

[reported] key not allowed to use YouTube, HTTP 403, status PERMISSION_DENIED
message: Requests to this API youtube method youtube.api.v3.V3DataSearchService.List are blocked.
details reason: API_KEY_SERVICE_BLOCKED

[reported] playlist not found, or channel with no public uploads, HTTP 404
{"error":{"code":404,"message":"The playlist identified with the request's <code>playlistId</code> parameter cannot be found.","errors":[{"message":"...","domain":"youtube.playlistItem","reason":"playlistNotFound","location":"playlistId","locationType":"parameter"}]}}

[reported] channel does not exist, HTTP 200 and NO items key
{"kind":"youtube#channelListResponse","etag":"...","pageInfo":{"totalResults":0,"resultsPerPage":5}}

[docs] video does not exist: HTTP 200, the ID is simply not in items

[live] Gemini Interactions, wrong key, HTTP 400: same content, but wrapped in a list
[{"error":{"code":400,"message":"API key not valid. Please pass a valid API key.","status":"INVALID_ARGUMENT","details":[{"@type":"type.googleapis.com/google.rpc.ErrorInfo","reason":"API_KEY_INVALID","domain":"googleapis.com","metadata":{"service":"generativelanguage.googleapis.com"}}]}}]

[docs] Gemini Interactions, all other errors: code is text
{"error":{"code":"quota_exceeded","message":"..."}}
quota_exceeded = daily limit. rate_limit_exceeded, too_many_requests = wait a minute. service_unavailable (503) = busy. invalid_request (400). permission_denied (403).

==================================================
4. TESTED CODE (Python 3.11, standard library only)
==================================================
30 checks passed on the shapes above. read_error was also run against the real servers with no key and with a fake key. The reset rule matched Windows' own table on 87,648 moments from 2026 to 2030.

import json
import re
from datetime import date, datetime, timedelta, timezone

UTC = timezone.utc
_DUR = re.compile(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$")


def duration_seconds(text):
    """'PT15M51S' -> 951. None means unknown: missing, live (P0D) or an odd format."""
    m = _DUR.match(text or "")
    if not m or not any(m.groups()):
        return None
    d, h, mi, s = (int(g or 0) for g in m.groups())
    return (d * 86400 + h * 3600 + mi * 60 + s) or None


def read_error(status, body):
    """Turn any YouTube or Gemini failure into (action, reason, message)."""
    try:
        data = json.loads(body)
    except ValueError:
        data = {}                                   # Google's 404 page is HTML
    if isinstance(data, list):                      # Gemini Interactions wraps key errors in a list
        data = data[0] if data else {}
    err = data.get("error") if isinstance(data, dict) else None
    err = err if isinstance(err, dict) else {}
    message = str(err.get("message", ""))
    codes = {str(err.get("code", "")), str(err.get("status", ""))}
    codes |= {str(e.get("reason", "")) for e in err.get("errors") or [] if isinstance(e, dict)}
    codes |= {str(d.get("reason", "")) for d in err.get("details") or [] if isinstance(d, dict)}
    codes -= {""}
    low = message.lower()

    def has(*names):
        return next((n for n in names if n in codes), None)

    r = has("API_KEY_INVALID", "authentication", "ACCESS_DENIED")   # ACCESS_DENIED: no key sent
    if r:
        return "stop_fix_key", r, message
    r = has("API_KEY_SERVICE_BLOCKED", "API_KEY_IP_ADDRESS_BLOCKED", "API_KEY_HTTP_REFERRER_BLOCKED")
    if r or "are blocked" in low:
        return "stop_fix_key_restrictions", r or "API_KEY_SERVICE_BLOCKED", message
    r = has("SERVICE_DISABLED", "accessNotConfigured")
    if r:
        return "stop_enable_api", r, message
    r = has("FREE_TIER_VERIFICATION_REQUIRED")
    if r or "must be verified" in low:
        return "stop_verify_project", r or "FREE_TIER_VERIFICATION_REQUIRED", message
    r = has("quota_exceeded", "quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded",
            "rate_limit_exceeded", "too_many_requests", "RATE_LIMIT_EXCEEDED", "RESOURCE_EXHAUSTED")
    if status == 429 or r:
        if "per minute" in low or r in ("rate_limit_exceeded", "too_many_requests"):
            return "wait_a_minute", r, message
        if "per day" in low or r in ("quota_exceeded", "quotaExceeded", "dailyLimitExceeded"):
            return "stop_until_reset", r, message
        return "wait_a_minute", r, message
    r = has("playlistNotFound")
    if r:
        return "treat_as_empty", r, message
    if status in (500, 502, 503, 504, 408):
        return "retry_later", has("backendError", "service_unavailable") or str(status), message
    return "skip_and_log", next(iter(sorted(codes)), str(status)), message


def nth_sunday(year, month, n):
    first = date(year, month, 1)
    return first + timedelta(days=(6 - first.weekday()) % 7 + 7 * (n - 1))


def pacific_offset(moment_utc):
    """Hours from UTC in US Pacific time: -7 in summer, -8 in winter."""
    y = moment_utc.year
    start = datetime(y, 3, nth_sunday(y, 3, 2).day, 10, tzinfo=UTC)   # 02:00 PST
    end = datetime(y, 11, nth_sunday(y, 11, 1).day, 9, tzinfo=UTC)    # 02:00 PDT
    return -7 if start <= moment_utc < end else -8


def pacific_day(moment_utc):
    """The calendar date in California, which is the quota day."""
    return (moment_utc + timedelta(hours=pacific_offset(moment_utc))).date()


def next_reset(moment_utc):
    """The next midnight Pacific after this instant, in UTC."""
    tomorrow = pacific_day(moment_utc) + timedelta(days=1)
    for hour in (7, 8):
        guess = datetime(tomorrow.year, tomorrow.month, tomorrow.day, hour, tzinfo=UTC)
        if pacific_offset(guess) == -hour:
            return guess
    raise ValueError("no midnight found")

Pass in datetime.now(timezone.utc). Resets around the 2027 clock changes: 14 Mar 13:30 IST, 15 Mar 12:30 IST, 7 Nov 12:30 IST, 8 Nov 13:30 IST.

==================================================
5. MAKING THE YOUTUBE KEY (official Google pages)
==================================================
1. Sign in at https://console.cloud.google.com with a Google account.
2. Open Manage resources and click Create project. The name must be 4 to 30 characters. "No organization" is fine. YouTube's own pages list no billing step.
3. Open APIs & Services > Library, find "YouTube Data API v3" and click Enable. Do this first, or you cannot choose it in step 5.
4. Open APIs & Services > Credentials and choose Create credentials > API key.
5. Under API restrictions choose Restrict key, and tick only YouTube Data API v3. The console now requires at least one restriction.
6. Leave "Authenticate API calls through a service account" unticked.
7. Leave application restrictions empty while working from home laptops, because home internet addresses change and localhost cannot be listed. On a server with a fixed address, add an IP address restriction.
8. Click Create. Put the key in the local .env file as YOUTUBE_API_KEY. Never put it in chat, code or a shared repository.
9. If the first call says the API is disabled, wait a few minutes and try again.
Gemini key: make it separately at https://aistudio.google.com/apikey.

==================================================
6. GEMINI: REQUEST FOR ONE CLIP
==================================================
POST https://generativelanguage.googleapis.com/v1beta/interactions
x-goog-api-key: <key>
Content-Type: application/json

{"model":"gemini-3.5-flash-lite",
 "store":false,
 "generation_config":{"thinking_level":"low"},
 "input":[
  {"type":"text","text":"Write down exactly what is said, with times. Do not invent words."},
  {"type":"video","uri":"https://www.youtube.com/watch?v=rRJ7Jhun12I",
   "processing":{"type":"static","start_offset":"60s","end_offset":"120s","fps":0.1}}],
 "response_format":{"type":"text","mime_type":"application/json","schema":{"type":"object","properties":{"segments":{"type":"array","items":{"type":"object","properties":{"start":{"type":"string"},"end":{"type":"string"},"text":{"type":"string"}},"required":["start","end","text"]}}},"required":["segments"]}}}

I built this from the documented parts; it has not been run, because there is no key yet.

Reading the answer: status must be "completed" ("incomplete" means it was cut off). The text is in steps[] where type is "model_output", then content[].text. Tokens are in usage.total_input_tokens and usage.input_tokens_by_modality.

Reported free limits, copied from AI Studio on 8 Dec 2026
model               per minute   tokens/min   per day
4 Hydrogen          5            250K         20
3.8 / 3.6 / 3 Flash 5            250K         20
3.5 Flash-Lite      15           250K         500
3.1 Flash-Lite      15           250K         500
2.5 Flash-Lite      10           250K         20
Decision 1          200          50K          10K
Embedding 1 and 2   100          30K          1K
Carbon, Neon        0            0            0
Helium              not listed

==================================================
7. SMALLEST SET OF TESTS
==================================================
YOUTUBE: 5 units + 2 search calls
1. videos.list with a video that has uploaded captions, one with only automatic captions, one normal video and one nonsense ID. Check caption, missing fields and the dropped ID.
2. channels.list with a real handle.
3. channels.list with a nonsense handle. Expect 200 and no items key.
4. playlistItems.list on the real uploads playlist.
5. playlistItems.list on a nonsense playlist. Expect 404 playlistNotFound.
6. search.list with type=video, videoDuration=medium, regionCode=IN, relevanceLanguage=en, maxResults=50.
7. The same search without type=video. Expect 400.
Then open the Quotas page in Google Cloud and check how the failed calls were counted.

GEMINI: 4 requests
First, no call: read the AI Studio rate-limit page for each model, and look for any row about YouTube hours.
A. (Not allowed after all: YouTube's policies forbid separating sound and picture. Use call B, and compare its words with these captions.)
   NASA video rRJ7Jhun12I (4 min 55 s), 60 s to 120 s. The official captions:
   https://svs.gsfc.nasa.gov/vis/a010000/a014800/a014843/WebbTitanClimate.en_US.srt
   (79 captions, 16 of them in that minute; open with encoding utf-8-sig)
B. The request in section 6: same minute, default layers, fps 0.1. Expect about 1,900 video tokens plus the prompt. Shows: are the words real, how many tokens, which time base.
C. A public video longer than 8 hours (check its duration with videos.list), 60-second clip, fps 0.1.
   A daily-limit error means the full length counts.
   If it is refused for another reason, use a video just under 3 hours three times instead.
D. Repeat C once. If it succeeds again, clips from long videos are usable, however the counter works.
E. Repeat B on gemini-helium to see whether the stronger model answers on the free tier.
