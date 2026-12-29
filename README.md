<p align="center"><img src="lysley-wordmark.png" alt="Lysley" width="320"></p>

**Tell Lysley what you want to learn. It finds the best minutes of many YouTube lessons, puts them in the right order, and writes questions in your language that show if you have understood.**

Made for the Sarvam Year-End Hackathon 2026, track "Learn a New Skill". The learner app can generate and play courses, and [Where it stands](#where-it-stands) records the live course checks.

## The problem

Good lessons exist for nearly everything. But the best explanation of each step is in a different video, and nobody tells you which one comes first. Learners spend their time searching instead of learning.

## What Lysley does

1. It turns your wish into goals, each as big as a chapter of a lesson, in the order to learn them.
2. It searches YouTube for lessons in your language and in English, and reads the chapters that their teachers wrote.
3. It picks the chapters that teach each goal. Two AIs have to agree on every one.
4. It writes the steps to remember and up to two questions for each goal, in your language: English, Hindi, Bengali, Gujarati, Kannada, Malayalam, Marathi, Odia, Punjabi, Tamil or Telugu.

## Built on Sarvam

All the AI in this project runs at Sarvam.

| Product | What it does here |
| --- | --- |
| **Sarvam 105B** | plans the course, writes the steps, thinks of the searches, picks the parts, answers every question as a test, and translates everything into the learner's language |
| **Sarvam Prism** | chooses lessons and has to agree with every part |
| **Token Factory** (GLM 5.3 Flash, an open model by Z.ai) | corrects mistakes in what Sarvam 105B wrote, and writes the questions. It also steps in when Sarvam 105B is busy |

[search/DESIGN.md](search/DESIGN.md) explains why each one has its job, and what we do to follow YouTube's rules.

## Try it

Run `python -B search/serve.py` and open [the learning homepage](http://localhost:8787/). **About Lysley** opens the landing page, where **Let the learning begin** takes you to the learning homepage. To show the same launch button on the separately hosted landing page, set the `lysley-app-url` meta tag in `site-draft/index.html` to the deployed app URL.

You need Python 3.11 or newer, a key from [indus.sarvam.ai](https://indus.sarvam.ai) and a free key for YouTube. There is nothing to install. [search/README.md](search/README.md) shows how to make the YouTube key.

```powershell
Copy-Item search/.env.example search/.env
```

Paste your keys into `search/.env`. Then:

```powershell
python search/course.py "how to use a sewing machine" --language hi
```

Add `SARVAM_API_KEY_BACKUP` or `YOUTUBE_API_KEY_BACKUP` on its own line to configure a second credential. The app switches when the primary key is expired or otherwise rejected as invalid. Quota, rate, and spending limits still apply.

[search/README.md](search/README.md) says how to limit what it costs, and what each file does.

## Host the hackathon demo

Deploy the root `Dockerfile` as a single service with HTTPS and a persistent volume mounted at `/data`. The Python service serves the learning app at `/`, the hackathon landing page at `/landing/`, and the generation API on the same domain. Use `/health` for the provider's health check. The existing production landing page has its own deployment.

Set `LYSLEY_PUBLIC_ORIGIN` to the HTTPS address, or use the service's generated `RAILWAY_PUBLIC_DOMAIN` on Railway. Set `SARVAM_API_KEY`, `YOUTUBE_API_KEY`, and `SARVAM_BUDGET` on the service. Visitors can generate without an account. Two courses can build at once and up to 12 more requests can wait in order. A browser cookie lets visitors check their own progress. The provider may set `PORT`, which defaults to `8787` locally. Use one replica for the in-process queue and SQLite library. After a restart, visitors can resubmit to reuse saved work.

The volume stores `courses`, `library.db`, and `memory.db`. To bring a saved course online, copy its course JSON into `/data/courses/` while it is still within its `good_until` date. Quiz progress remains browser-local in this deployment.

For the hosted app, add any backup credentials as private Railway service variables with the same names.

## Where it stands

The course maker works. With the real Sarvam and the real YouTube, it has made these courses:

| Course | Language | Goals | With steps and questions | With a clip | Time | Cost |
| --- | --- | --- | --- | --- | --- | --- |
| Threading a sewing machine | Hindi | 10 | 10 | 9 | 3 minutes | 7 rupees |
| For loops in Python | Bengali | 16 | 16 | 10 | 3 minutes | 11 rupees |

It isn't perfect. We read all ten cards about sewing, and one still had a mistake that no AI had noticed.

Saved courses are available in the learner app at [localhost:8787](http://localhost:8787/).

| Folder | Contents |
| --- | --- |
| [`search/`](search/) | the course maker and its tests |
| [`site-draft/`](site-draft/) | a draft of the landing page |
| [`site-pixel/`](site-pixel/), [`scene-plan/`](scene-plan/), [`scene-blockout/`](scene-blockout/) | earlier design work for the landing page |
| [`supabase/`](supabase/) | the database for a waiting list |
