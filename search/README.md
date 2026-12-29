# The course maker

Give it a wish, and it makes a course: goals in the right order, and for each goal the part of a YouTube lesson that teaches it, the steps to remember and up to two questions. Goals, steps and questions are in the learner's language.

It needs Python 3.11 or newer, and nothing else. All the AI in it runs at Sarvam. The lessons come from YouTube.

It has made courses with the real Sarvam and the real YouTube. [DESIGN.md](DESIGN.md) says what we checked, and what we haven't.

## Set it up

You need a Sarvam key. Add YouTube for video lessons and optionally Brave Search for a wider range of written sources.

1. **Sarvam.** Get a key at [indus.sarvam.ai](https://indus.sarvam.ai).
2. **YouTube.** This one is free.
   1. Sign in at [console.cloud.google.com](https://console.cloud.google.com) and [create a project](https://console.cloud.google.com/projectcreate). YouTube wants exactly one project for each app, so don't use one that belongs to another app.
   2. Open the [API library](https://console.cloud.google.com/apis/library), search for **YouTube Data API v3**, and click **Enable**.
   3. Open [Credentials](https://console.cloud.google.com/apis/credentials), click **Create credentials**, then **API key**. Under **API restrictions**, tick only **YouTube Data API v3**.
3. Make your own settings file:

   ```powershell
   Copy-Item search/.env.example search/.env
   ```

   On a Mac or Linux: `cp search/.env.example search/.env`

4. Open `search/.env` and paste the keys after `SARVAM_API_KEY=` and `YOUTUBE_API_KEY=`. Git ignores this file, and the program never prints a key.

## Make a course

```powershell
python search/course.py "how to use a sewing machine" --language hi
```

The course is a JSON file in `search/data/courses`. The languages are `en`, `hi`, `bn`, `gu`, `kn`, `ml`, `mr`, `od`, `pa`, `ta` and `te`.

If you stop it, run the same command again. It goes on where it stopped, and only pays again for the step that was cut short.

The app saves the course after each module. It defaults to at most nine lessons. Essentials allows up to six, and Deeper allows up to sixteen. Choose your time, level, and preferred video length in the app. A longer-video preference searches again when only short clips teach a lesson and uses shorter clips when needed. Study days use the selected video and bridge runtimes, with an allowance for review or practice. From the CLI, pass preferences as JSON with `--profile`, for example `--profile '{"scope":"essentials","minutes":20,"pace":"long"}'`.

**What it costs.** Every run says at the end what it cost, and what all runs together have spent on each Sarvam product. In December 2026, one concept with 10 goals cost 7 rupees, and one with 16 goals cost 11. Each took about three minutes. A wish about a whole subject has many concepts. When all runs together reach 500 rupees, everything stops. You can change this number in `search/.env`.

**Video selection.** The app budgets up to 100 searches per Pacific day. Each personalized module can use two initial queries, up to two targeted searches for missing skills, a transition search and a bridge search. Cached results can supply additional candidates when quota runs out. The same language, duration and relevance checks apply. Choose reading and written steps to skip YouTube search entirely.

**Written sources.** Every module searches for readings for its lessons and bridges during generation. The finder uses reviewed sections, subject catalogs, Wikimedia, and open research. Set `BRAVE_SEARCH_API_KEY` in `search/.env` to expand discovery within the vetted sites. Sarvam compares specific sections and can review supporting excerpts across queries. The course saves the chosen section, its publisher, a reading objective and the original link. A strong video leads by default. A required paper or clearly better reading can appear above the clip. If no source fits, the learner can use the lesson notes. Older lessons with missing sources and interrupted searches retry automatically on open.

**How long a course lasts.** 14 days. YouTube wants its data to stay fresh, so the next run after that deletes the file. The same command makes the course again. Goals, steps, questions and translations are still there, but it has to search and pick the parts again.

YouTube's data has to go after 30 days at most, also when nobody makes a course. So run this command at least once a week. It deletes everything old and costs nothing:

```powershell
python search/course.py
```

## Run the tests

```powershell
python -B -W error -m unittest discover search
```

They need no key and no internet. They work with stand-ins for Sarvam and YouTube, which check every question against what the real ones say they accept.

## Which file does what

| File | What it does | Sarvam product |
| --- | --- | --- |
| `course.py` | the command: from a wish to a course | |
| `understand.py` | the concepts in a wish, the goals of each concept, what to search for | Sarvam 105B |
| `cards.py` | the steps of each goal, one solved task, and the questions | Sarvam 105B, GLM 5.3 Flash |
| `facts.py` | finds and corrects mistakes in goals and steps | GLM 5.3 Flash |
| `youtube.py`, `quota.py` | ask YouTube, and count the searches | |
| `lessons.py` | leaves out what we can't use, reads the chapters, and chooses the likely lessons | Prism |
| `clips.py` | picks the parts that teach a goal, and asks for a second opinion | Sarvam 105B, Prism |
| `tongues.py` | puts goals, steps and questions into the learner's language | Sarvam 105B |
| `sarvam.py`, `brain.py`, `prism.py` | the door to Sarvam. If Sarvam 105B is busy, GLM 5.3 Flash does its work | |
| `purse.py` | counts the rupees | |
| `memory.py`, `store.py` | what we know already | |
| `together.py` | does several things at once | |
| `web.py`, `settings.py`, `words.py`, `languages.py` | helpers | |

GLM 5.3 Flash is an open model by Z.ai. Sarvam runs it in its Token Factory.

These parts are finished and tested with stand-ins, but the course maker doesn't use them at the moment. [DESIGN.md](DESIGN.md) says why.

| File | What it does | Sarvam product |
| --- | --- | --- |
| `ears.py` | writes down every word of a recording with its time | Saaras |
| `judge.py` | checks if an explanation has every step and is true | Prism, Sarvam 105B |
| `exam.py`, `damage.py` | find out which judge is good enough | Prism, Sarvam 105B, GLM 5.3 Flash |

To start the exam, make a course about its subject first. It asks the AIs hundreds of questions, and they count towards the same limit:

```powershell
python search/exam.py --subject Sewing
```
