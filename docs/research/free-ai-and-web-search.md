# Which AI and which web search can we use for free, and why these?

Researched by Claude on 22 December 2026 for the design of the search. Rules and limits change, so check again before
you build on something old.

## In short

Gemma 4 26B does the thinking and reads the web pages, and GLM-4.7-flash takes over when it is gone or busy. Google
made Gemma and [gives it away](https://ai.google.dev/gemma/apache_2), and another company, Cloudflare, runs both for
us [for free](https://developers.cloudflare.com/workers-ai/platform/pricing/). No other free AI we looked at reads
enough in a day and can also be used for pupils (our reading). Tavily searches the web, because its help pages let us
[keep what it finds](https://help.tavily.com/articles/1612400809-storing-caching-retaining-output). By our estimate,
its [1,000 free searches a month](https://docs.tavily.com/documentation/api-credits.md) are enough for 15 to 30 new
subjects a month, each in one language. Gemini, Google's own AI service, can't do the thinking:
[its rules](https://aistudio.google.com/docs/terms) forbid it in apps that under-18s are likely to use, and on the
free plan we must not send it personal data. It gets one job only, watching the YouTube lessons for the app that
adults use, and YouTube has to say yes first. We haven't tried any of this with a real account yet, and a free plan
can shrink or end at any time, so every part is easy to replace.

## What we found

How sure is each thing? If we add nothing, the company says it itself on the page we link to. "Reported" means that
somebody else says it. "Estimate" means that we worked it out ourselves, and "our reading" is how we understand a
rule. We aren't lawyers. Where we tried something ourselves, we say so.

| Job | Who does it | What is free | State |
|---|---|---|---|
| Think, and read web pages | Gemma 4 26B at Cloudflare | [10,000 units a day](https://developers.cloudflare.com/workers-ai/platform/pricing/) | Built, not tried with a real account |
| Take over from Gemma | GLM-4.7-flash at Cloudflare | The same 10,000 units | Built, not tried with a real account |
| Search the web | Tavily | [1,000 searches a month](https://docs.tavily.com/documentation/api-credits.md) | Built. First Tavily has to answer our e-mail |
| Watch lessons, not for pupils | Gemini at Google | [8 hours of video a day](https://aistudio.google.com/docs/video-understanding) | Not built. First YouTube has to say yes |

### Gemma 4 26B at Cloudflare

- Gemma is an open model: any company can run it. We found no rule about age in
  [its licence](https://ai.google.dev/gemma/apache_2).
- Cloudflare gives us 10,000 units a day for all its AIs together. It calls them neurons. When they are used up, it
  refuses. On the free plan [no bill can come](https://developers.cloudflare.com/workers-ai/platform/pricing/), and we
  need no [bank card](https://www.cloudflare.com/plans/).
- AIs count text in tokens, short pieces of words. A million tokens cost
  [9,091 units to read and 27,273 to write](https://developers.cloudflare.com/workers-ai/platform/pricing/). A bigger
  AI there, gpt-oss-120b, costs 3.5 times as much to read.
- Estimate: a new subject in one language means 700,000 to 900,000 tokens of web pages. That costs most of a day's
  units, or a little more. One new concept, such as the chain rule, costs roughly 500 to 1,000 units.
- Cloudflare
  [trains no AI with what we send and normally keeps nothing](https://developers.cloudflare.com/workers-ai/platform/data-usage/).
  Questions and answers [stay ours](https://www.cloudflare.com/service-specific-terms-developer-platform/).
- We found no ban on apps for under-18s or on earning money, neither in
  [today's rules](https://www.cloudflare.com/service-specific-terms-other-terms/) nor in
  [those from 15 January 2027](https://www.cloudflare.com/terms-update/). Pages with people's names on them can go in
  if the law allows it (our reading).
- New units come [at midnight UTC](https://developers.cloudflare.com/workers-ai/platform/pricing/), 5:30 in the
  morning in India. But [a correction](https://github.com/cloudflare/cloudflare-docs/pull/36628) by somebody at
  Cloudflare, still open, speaks of the last 24 hours. And developers
  [report](https://github.com/cloudflare/developer-platform/issues/220) that they were refused after midnight.
- Gemma can think first or answer at once. Our program needs answers in a fixed form, and for that, at once seems
  better (reported). With photos of meals it kept to the form
  [40 of 40](https://github.com/phuongddx/cal-ai-coach-app/pull/107) and
  [120 of 120](https://github.com/phuongddx/cal-ai-coach-app/pull/145) times. One answer took 2.7 seconds at once and
  15 with thinking. Another developer let it think with little room for the answer, and
  [got nothing back](https://github.com/BrysonW24/lyra-stock-intelligence/pull/1453), every time. Cloudflare
  [can't guarantee](https://developers.cloudflare.com/workers-ai/features/json-mode/) the form.
- Google says that Gemma knows [over 35 languages](https://ai.google.dev/gemma/docs/core/model_card_4), but doesn't
  name Hindi. GLM's maker
  [names only English and Chinese](https://huggingface.co/zai-org/GLM-4.7-Flash/raw/main/README.md).
- On 20 November 2026 Cloudflare
  [switched off sixteen language models](https://developers.cloudflare.com/changelog/post/2026-11-05-planned-model-deprecations/),
  about two weeks after it said so. Gemma 4 26B is one that it recommends instead, but one day it can go too. So we
  have a spare: GLM-4.7-flash, for
  [5,500 units to read and 36,400 to write](https://developers.cloudflare.com/workers-ai/platform/pricing/) a million
  tokens. When the day's units are used up, the spare stops too.

### Why Gemini doesn't do the thinking

- [Google's rules](https://aistudio.google.com/docs/terms), valid since 23 March 2026, forbid Gemini in apps that are
  made for under-18s or that they are likely to use. What the thinking finds is for both our apps: first the one for
  adults, later the one for pupils. So it has to work without Gemini from the start. The rule looks at whom an app is
  for, not at who has joined (our reading).
- Paying doesn't help: [Google Cloud](https://cloud.google.com/terms/service-terms) has the same rule. Neither does a
  parent's consent: there is [no exception](https://aistudio.google.com/docs/terms) for it.
- On the free plan, Google uses what we send to improve its products, and people may read it. So
  [personal data is forbidden](https://aistudio.google.com/docs/terms) there. Our web pages are full of names: of
  teachers, and of people who recommend them.
- Gemini can search the web too, but [its results must not be stored](https://aistudio.google.com/docs/terms).
- Google also runs Gemma itself, with [the same rules](https://aistudio.google.com/docs/terms) as Gemini. That is why
  ours runs at Cloudflare.
- Only watching needs Gemini: no other AI we know of opens YouTube links. This is
  [a preview](https://aistudio.google.com/docs/video-understanding), so its limits can change.

### Other AIs we looked at

| AI | What is free | Why we didn't take it |
|---|---|---|
| Groq | [100 questions and 200,000 tokens a day](https://console.groq.com/docs/rate-limits) for each model | A subject takes about four days per model (estimate) |
| Vaaya | [200,000 tokens a day](https://vaaya.ai/free-llm-api) | Too little as well. A young company, and we found no independent test |
| OpenRouter | [50 questions a day](https://openrouter.ai/docs/api/reference/limits) | Its big free AI runs at a company that [forbids passing answers on](https://cogito.decart.ai/legal/terms.pdf) unless it agrees |
| Sarvam, from India | [100 rupees, once](https://docs.sarvam.ai/api/getting-started/pricing.md) | Used up after about ten subjects (estimate). Good for checking Gemma's Hindi |
| Z.ai, the maker of GLM | [GLM-4.7-flash](https://docs.z.ai/guides/overview/pricing.md) | Its rules [name education](https://docs.z.ai/legal-agreement/terms-of-use.md) among the uses that aren't allowed |
| [SambaNova](https://cloud.sambanova.ai/plans), [Cerebras](https://www.cerebras.ai/pricing), [Mistral](https://docs.mistral.ai/admin/billing-usage/usage-limits), [Claude](https://platform.claude.com/docs/en/about-claude/pricing) | Nothing for programs without a way to pay | We pay for nothing yet |
| A small AI on our own laptop | Everything | [Gemma 4 26B](https://ollama.com/library/gemma4) is too big for it, and [smaller ones](https://ai.google.dev/gemma/docs/core/model_card_4) know less |

### Tavily

- Tavily is a search engine for programs. One search brings
  [up to 20 pages with their text](https://docs.tavily.com/documentation/api-reference/endpoint/search.md).
- [1,000 simple searches a month](https://docs.tavily.com/documentation/api-credits.md) are free, without a bank card.
  Then it stops until the 1st. Our program searches up to 52 times for a new subject in one language. If the AI's
  units run out on the way, it makes many of these searches again the next day. So this is enough for at most
  19 new subjects a month, and for fewer when the program looks up old ones again (estimate).
- We chose it for its rules. Its help pages say that we may
  [keep results and our own notes](https://help.tavily.com/articles/1612400809-storing-caching-retaining-output) for
  good, and [earn money](https://help.tavily.com/articles/5880393096-permitted-use-customer-applications) with them,
  also on the free plan. Most others forbid one or the other.
- The weak point: a help page is not a contract. The [contract](https://www.tavily.com/terms) of 4 May 2026 doesn't
  mention storing. Its [use policy](https://www.tavily.com/acceptable-use-policy) of 21 October 2026 forbids
  collecting by program, unless Tavily allows it. We read the help pages as that permission, but we want it in an
  e-mail before we store anything.
- We send names of subjects and teachers, nothing about learners. Tavily may
  [learn from that](https://www.tavily.com/terms), until we
  [switch it off](https://help.tavily.com/articles/4205958832-understanding-the-allow-use-of-query-data-setting).
- Most pages come from
  [its own collection](https://help.tavily.com/articles/4262628172-data-sources-crawling-technical-behavior), some
  from others, [such as Google](https://www.tavily.com/privacy). We have to
  [follow their rules](https://www.tavily.com/terms) too.
- Tavily has an AI that writes answers. We leave it off, because
  [stricter rules](https://help.tavily.com/articles/5154685404-restricted-uses-ai-functionality) apply to it.
- It isn't the best at finding (reported): [in a test](https://aimultiple.com/agentic-search) in English, it got about
  70% right, the best service 87%.
- In February 2026, another company, Nebius,
  [said that it is buying Tavily](https://nebius.com/newsroom/nebius-announces-agreement-to-acquire-tavily-to-add-agentic-search-to-its-ai-cloud-platform).
  So the rules can change.

### Other web searches we looked at

| Search | What is free | Why we didn't take it |
|---|---|---|
| You.com | [100 a day](https://you.com/pricing/web-search-apis), without an account | [Forbids](https://you.com/aup) storing large parts, and making profiles of people |
| Exa | [10 dollars a month](https://docs.exa.ai/reference/pricing.md) | [Forbids](https://exa.ai/assets/Exa_Labs_Terms_of_Service.pdf) copying results or building on them |
| Linkup | [20 dollars a month](https://docs.linkup.so/pages/documentation/platform/pricing.md), with a work e-mail | Page texts and answers [must not be kept](https://www.linkup.so/terms-of-use) for good |
| Firecrawl | [500 searches a month](https://www.firecrawl.dev/pricing) | [Not for apps that earn money](https://www.firecrawl.dev/terms-of-service), unless it agrees |
| TinyFish | [500 searches an hour](https://www.tinyfish.ai/pricing) | [No storing](https://www.tinyfish.ai/terms), unless it agrees in writing |
| Keenable | [100,000 searches a month](https://keenable.ai/pricing) | Results [must not be copied](https://keenable.ai/terms) |
| String | [1 dollar once, 5 with a work e-mail](https://usestring.ai/pricing), then from 19 dollars a month | It sends no page text with the results, so each page costs extra. Everything from it must be deleted when we [leave](https://usestring.ai/terms) |
| Diffbot | [10,000 searches or pages a month](https://www.diffbot.com/pricing) | [Only English](https://www.diffbot.com/docs/web-search/), and nothing about storing. Our best spare for English |

## What this means for us

1. One of us who is 18 or older opens one account at Cloudflare, on its free plan, and one at Tavily. Three of each
   would give more, but [Cloudflare](https://www.cloudflare.com/terms/) forbids tricks around its limits (our
   reading), and [Tavily](https://www.tavily.com/terms) allows one per customer.
2. Before the first search, we write to support@tavily.com. We ask if we may keep our list of teachers for good, use
   it in a paid app, also for under-18s with a parent's consent, and let it decide whose lessons our program looks at
   first. We save the answer, and a copy of the help pages with the date.
3. Our program checks every answer. If one is empty or doesn't fit, it asks again without thinking, and then the
   spare. It notes which pages it has read. When the units are used up it stops, and the same command goes on the next
   day.
4. The names of the models stand in one place in our code, and each company has its own file. So changing one is easy.
5. If we need more later: Cloudflare takes
   [at least 5 dollars a month](https://developers.cloudflare.com/workers/platform/pricing/) and
   [1.1 cents](https://developers.cloudflare.com/workers-ai/platform/pricing/) for 1,000 units, and Tavily takes
   [0.8 cents](https://docs.tavily.com/documentation/api-credits.md) a search. One more subject then costs about
   50 US cents (estimate). Before we pay, we can apply as a start-up: Tavily promises
   [10,000 free searches](https://www.tavily.com/startups) even to those that it turns down.
6. We check limits and rules every few months. In December 2026, Groq suddenly went from
   [1,000 questions a day](https://web.archive.org/web/20261212152920/https://console.groq.com/docs/rate-limits) to
   100.

## Still open

- How good is the real Gemma with our forms and Hindi? How many units does a subject take? To try it, we need an
  account, and only we can agree to [Cloudflare's terms](https://www.cloudflare.com/terms/), not Claude. In our trials
  a small Claude model stood in for Gemma. Cloudflare's
  [public playground](https://playground.ai.cloudflare.com/?model=@cf/google/gemma-4-26b-a4b-it) needs no account, but
  using it means agreeing too, so we didn't use it.
- When do new units really come? If the program still gets a no at 5:30, we try again a full day after the last use.
- What does Tavily answer, and how well does it find pages in Hindi?
  [Its settings](https://docs.tavily.com/documentation/api-reference/endpoint/search.md) name India, but not Hindi. No
  page says if people in India can sign up, or in plain words that the text of the pages costs nothing extra. We tried
  its [mode without an account](https://docs.tavily.com/documentation/keyless.md), and it refused every time. Then we
  stopped, because using it counts as agreeing to its terms.
- What does YouTube say? We ask with [its form](https://support.google.com/youtube/contact/yt_api_form), as soon as we
  have a website to show.
- Does Google accept Gemini in an app only for adults? In [its forum](https://discuss.ai.google.dev/t/207205), the
  staff say that they can't give legal advice.
