# Search: the AI finds good teachers, their videos and the right minutes

You type what you want to learn, in your own words. The AI works out which concepts that takes, and finds out on the
web which teachers people recommend. Then the program looks on YouTube: inside the channels of these teachers
(TRUSTED), inside whole recorded courses (COURSES) and with an ordinary search (SEARCH). It throws out the videos we
can't use and saves three queues. That is step 1. In step 2, the AI watches the videos in these queues and notes which
minutes teach what.

Nobody has to write a list. What the AI finds out goes into its memory, the file `memory.db`, and stays there. The
memory isn't empty: Claude filled it in our trial runs in December 2026, with 616 recommendations from 127 websites.
So it already knows teachers for calculus (English and Hindi), machine learning (English) and biology (Hindi).

[DESIGN.md](DESIGN.md) explains the whole search and why it works this way.

You need Python 3.11 or newer (`python --version` shows which one you have) and the keys of four companies: YouTube,
Cloudflare, Gemini and Tavily. All of them are free and work without a bank card. For the first run, the YouTube key
is enough.

## 1. Make a YouTube key

An API key is a long password that tells YouTube which app is asking. One of us who is 18 or older does all this on
one computer, because the accounts are theirs and the AI's memory lives there.

1. Sign in at [console.cloud.google.com](https://console.cloud.google.com) with a Google account.
2. [Create a project](https://console.cloud.google.com/projectcreate) and call it Lysley. "No organization" is fine,
   and you don't need to add a bank card. When it is ready, choose it in the project picker at the top of the page.
   YouTube allows one project per app. Making more to get more free searches breaks its rules.
3. Open the [API library](https://console.cloud.google.com/apis/library), search for **YouTube Data API v3**, open it
   and click **Enable**.
4. Open [Credentials](https://console.cloud.google.com/apis/credentials). Click **Create credentials**, then **API
   key**.
5. Under **API restrictions**, choose **Restrict key** and tick only **YouTube Data API v3**. If the key is ever
   stolen, it can do nothing else.
6. Leave the rest as it is: no application restrictions, and "Authenticate API calls through a service account" not
   ticked. Create the key and copy it.

## 2. Put the key in a .env file

Open the Lysley folder in the Explorer, right-click an empty spot and choose **Open in Terminal**. The line there must
start with `PS` and end with `Lysley>`. All commands on this page belong in this window. If one of them says "can't
open file", "Cannot find path" or "Start directory is not importable", the terminal is in another folder.

This command makes your own copy of the example file, unless you already have one:

```powershell
if (-not (Test-Path search/.env)) { Copy-Item search/.env.example search/.env }
```

Open the copy, paste the key right after `YOUTUBE_API_KEY=`, and save:

```powershell
notepad search/.env
```

Never paste a key into a chat, an email or the code. If one ever gets out, delete it on the page where you made it,
and make a new one.

## 3. Run it

```powershell
python search/candidates.py "chain rule"
```

Keep the quotation marks. If the terminal only shows `>>`, press Ctrl + C and type the command again with them.

For lessons in Hindi:

```powershell
python search/candidates.py "chain rule" --language hi
```

It prints what a learner can do at the end, the teachers that people recommend and why, and the first five videos of
each queue. It also says how many videos we can't use and why, with a few titles for each reason.

Running it again costs nothing, because the answers are saved for ten days.

If YouTube says the API is not switched on right after you enabled it, wait a few minutes and try again.

## 4. Make the other keys

The thinking for the chain rule is done already: Claude did it in our trial runs. For everything else, our free AI has
to think, and that takes an account at Cloudflare. For a new subject it also has to search the web, and that takes one
at Tavily. Calculus and machine learning in English and calculus in Hindi aren't new, so there you can start without
Tavily.

**Cloudflare** runs our AI. It is called Gemma 4, and Google gives it away for anybody to run. It thinks for us and
reads the web pages.

1. Make one account for the three of us at
   [dash.cloudflare.com](https://dash.cloudflare.com/sign-up/workers-and-pages).
2. Open the page [Workers AI](https://dash.cloudflare.com/?to=/:account/ai/workers-ai) and click **Use REST API**.
3. Click **Create a Workers AI API Token**. Leave everything as it is, click **Create API Token**, then **Copy API
   Token**. It goes after `CLOUDFLARE_API_TOKEN=` in `search/.env`. A token is the same thing as a key.
4. On the same page, copy the **Account ID**. It goes after `CLOUDFLARE_ACCOUNT_ID=`.

Cloudflare measures the AI's work in units and gives us 10,000 a day. **Stay on the free plan.** Then you can't get a
bill: when the units are used up, Cloudflare simply says no. There are new ones at 5:30 in the morning in India, or at
the latest a day after we used them.

Then try something new from calculus:

```powershell
python search/candidates.py "product rule"
```

**Tavily** is a search engine for programs.

1. Send Tavily the short email in [docs/letters.md](../docs/letters.md) and wait for the answer. Its help pages say
   that we may keep what we find, but two of its rules could also mean that we may not.
2. Make one account for the three of us at [app.tavily.com](https://app.tavily.com). Copy the key. It goes after
   `TAVILY_API_KEY=` in `search/.env`.
3. In the settings there, switch off that Tavily may use our searches to improve its product.
   [This page](https://help.tavily.com/articles/4205958832-understanding-the-allow-use-of-query-data-setting) shows
   where.

Then try a new subject:

```powershell
python search/candidates.py "osmosis"
```

The first time for a new subject takes a while, because the AI searches the web up to 52 times and reads what comes back.
That can use up all the free units of a day. Then run the same command again the next day: it remembers what it has
read, and goes on from there. Don't try again on the same day, because every try costs web searches.

The program also looks up what people on Reddit, Hacker News and Stack Exchange say about the best teachers: praise, a
warning, or neither, with the links. This works through Tavily, so these places need no key and no account. It looks
again after 30 days. If somebody complains about a thread, take it out:

```powershell
python search/opinions.py --remove https://www.reddit.com/r/calculus/comments/abc123/
```

And if a whole place complains, switch it off. That takes out all its threads, and no new ones come in. The names are
`reddit`, `hackernews`, `stackexchange`, and `all` for all three. `--on` switches a place on again:

```powershell
python search/opinions.py --off reddit
```

You can also ask for a whole course:

```powershell
python search/candidates.py "calculus"
```

That takes many concepts, and you only see a few short lines for each. To see one of them in full, type its name the
way the program wrote it.

YouTube's free searches are enough for five or six concepts a day. Run the same command again the next day, and it
goes on where it stopped. A concept that doesn't work goes to the end of the line, so it can't hold up the others. For
YouTube, a new day starts at 1:30 pm in India, or 12:30 pm from mid-March to early November. But the queues disappear
after ten days, because YouTube's data is only borrowed. The AI can watch the videos of one or two concepts a day. So
ask for a whole course only to try it out, and let step 2 make the queues itself: it does that right before it watches.

**Only type wishes of our own.** Cloudflare says that it doesn't keep what we send and doesn't train AI with it. But
what a learner writes may only go in here once our privacy policy says so.

## 5. Let the AI take its exam

In step 3, an AI will judge the clips: it throws out bad ones and picks the best one. Before it may do that, it has to
show that it can. For this you only need the Cloudflare keys, not YouTube and not Tavily:

```powershell
python search/exam.py
```

The program has 40 good explanations of the chain rule. Claude wrote them in December 2026. It damages copies of them:
it takes out a step, changes a number, swaps a word, or adds chatter. Then it asks the AI about them, without saying
what it did. For every kind of damage you see how many answers were right. There are two marks, one for checking a
single clip and one for choosing between two. The cheapest AI starts, and if it fails, the next one gets a turn.

By our estimate, an AI that answers at once needs about a day of free units, and one that thinks first four or five
days. When the units are used up, run the same command again the next day: the memory keeps every answer. Use a day on
which you don't need the AI for new subjects.

For Hindi:

```powershell
python search/exam.py --language hi
```

Later also for other subjects, such as `--subject "Biology"`. The program must know at least one concept of the subject
from a wish that you typed before. Then our free AI first writes the explanations itself, and that takes units too.

"Nobody passed" isn't a disaster. Then all clips are shown in turn, and the answers of the learners decide.

## 6. Let the AI watch

This needs the keys of YouTube, Cloudflare and Gemini. Somebody who is 18 or older makes the Gemini key at
[aistudio.google.com/apikey](https://aistudio.google.com/apikey). It goes after `GEMINI_API_KEY=` in `search/.env`. The
YouTube key doesn't work here, because it can only do YouTube.

```powershell
python search/watch.py "chain rule"
```

First the AI writes a card for each goal: the steps of a good explanation, a solved task, the level, the words that
give away each step, and two test questions. For this it only needs the Cloudflare keys. We guess that the cards for a
concept with twenty goals take most of a day's free units. If they run out, run the same command again the next day.

Then Gemini watches one video after the other. For each goal it notes the minutes that teach it, and what is said and
shown there. Another Gemini model checks every clip. At the end you see the clips of each goal, with links that start at
the right second.

Eight hours of video a day are free. When they are used up, the program says so. Run the same command again the next
day, and it goes on where it stopped, even in the middle of a long video. Only one window can watch at a time. A second
one tells you to wait.

Never put anything about a learner into this step. On the free plan, Google learns from what we send.

**For now this is for our own trials.** Google offers this function to everybody, but YouTube's rules for apps don't
fit it well. So before learners see the clips, YouTube should say yes: letter 3 in
[docs/letters.md](../docs/letters.md). If it says no, set `MAY_WATCH` in `search/eyes.py` to `False`. Then Gemini opens
no video any more.

## What to keep, and what to delete

- **Keep `search/memory.db`.** It is the AI's memory, and it grows. Copy it to a second place now and then.
- **`search/data` is only borrowed.** It holds what YouTube told us, and YouTube lets us keep that for 30 days at
  most. The program deletes old data whenever it runs. So run it at least once a week, or delete this folder when you
  take a break.

To see all the teachers the AI remembers, and why:

```powershell
python search/memory.py
```

## The tests

They check everything with fake copies of YouTube, Cloudflare, Tavily, Gemini and the web, so they cost nothing and need
no key:

```powershell
python -m unittest discover search
```

## The files, in a good order to read them

| File | What it does |
|---|---|
| `candidates.py` | The command you run. Start here: it shows the whole step from top to bottom |
| `understand.py` | The AI works out what a wish takes, and which words lead to its lessons |
| `scout.py` | The AI finds out which teachers people recommend |
| `finders.py` | The three ways of finding videos |
| `filters.py` | The yes/no checks that throw videos out |
| `memory.py` | What the AI remembers for good |
| `exam.py` | The second command: the exam for the AI that will judge clips |
| `watch.py` | The third command: the AI watches the videos. It picks the next video and keeps count |
| `notes.py` | What the AI notes about a video, and the second look by another model |
| `cards.py` | What a good explanation of a goal has to say, with a solved task, its level and test questions |
| `damage.py` | Good explanations, and how our code damages them for the exam |
| `judge.py` | The judge: it checks one clip, or compares two. Also the simpler check that only looks for words |
| `brain.py` | The only file that talks to the AI, at Cloudflare |
| `opinions.py` | What people say about our teachers on Reddit, Hacker News and Stack Exchange. Also takes threads out again |
| `websearch.py` | The only file that talks to Tavily. It also asks every website if an AI may read it |
| `youtube.py` | The only file that talks to YouTube |
| `eyes.py` | The only file that talks to Gemini. The switch `MAY_WATCH` is in here |
| `store.py` | What YouTube told us and what the AI watched, and the rule about deleting it |
| `quota.py` | Counts YouTube's daily allowance and the hours that Gemini watches |
| `words.py` | Compares and cleans text |
| `settings.py` | Reads the keys from `.env` |
| `web.py` | Goes online, carefully |
| `tests/` | Checks all of the above |
