# Lysley

Lysley is a learning platform in development. The goal is to turn what someone wants to learn into a course built around their level, needs, and pace. It finds useful explanations across lessons, organizes the parts that teach each learning goal, and adapts the course as learners practice.

This repository contains an early Python search prototype, several static website explorations, product and research documents, and an initial Supabase waitlist schema. It does not contain the complete learning platform.

## Project status

The most developed software is in [`search/`](search/): a Python prototype for breaking a learning request into goals, finding recommended teachers and candidate YouTube videos, filtering results, and storing its findings. It also includes an AI judge and an exam for evaluating that judge. The code has been exercised with test doubles; live integrations require API credentials and have not been fully validated against real services.

The landing page in [`site-draft/`](site-draft/) is a standalone HTML draft. The waitlist integration is not configured until its Supabase credentials and project are supplied. `site-pixel/` is another website iteration; `scene-plan/` documents a visual direction. The rest of the product described in the plans, including personalized course assembly and learner progress features, is not implemented here.

## Repository map

| Path | Contents |
| --- | --- |
| [`search/`](search/) | Python search prototype, service integrations, local data handling, and tests |
| [`search/DESIGN.md`](search/DESIGN.md) | Current design for the search and course preparation pipeline |
| [`search/README.md`](search/README.md) | Detailed instructions for search setup, API keys, commands, and modules |
| [`site-draft/`](site-draft/) | Standalone landing page draft and its assets |
| [`site-pixel/`](site-pixel/) | Separate static site exploration |
| [`scene-plan/`](scene-plan/) | Visual storyboard and scene direction |
| [`scene-blockout/`](scene-blockout/) | Blender scene work and render frames |
| [`supabase/`](supabase/) | Waitlist database schema and setup guide |
| [`docs/`](docs/) | Product pipeline plan, research, and prepared correspondence |
| `AI_Continuation_Document-*.md` | Project handoff notes; check dates and prefer current design files when they differ |

## Search prototype quick start

Requirements: Python 3.11 or newer. The search code uses the Python standard library and SQLite; there is no root-level package manager or build step.

From the repository root, create a local environment file from the example:

```powershell
Copy-Item search/.env.example search/.env
```

Add the credentials you need to `search/.env`. Keep this file private; it is ignored by Git. YouTube search needs `YOUTUBE_API_KEY`. Other parts of the prototype use Cloudflare Workers AI and Tavily. Video watching uses a Gemini key and has additional policy and service constraints described in the search documentation.

Run the candidate search:

```powershell
python search/candidates.py "chain rule"
```

Run the judge exam:

```powershell
python search/exam.py
```

For language options, data retention, service setup, and the rest of the commands, see [`search/README.md`](search/README.md). The project’s test suite can be run with:

```powershell
python -m unittest discover search
```

## View the landing page draft

Open `site-draft/index.html` in a browser or serve the `site-draft/` directory with any static file server. The page references assets within that directory. Waitlist submission requires the Supabase setup described in [`supabase/SETUP.md`](supabase/SETUP.md); without that configuration, it will not save signups.

## Product and design notes

The current search architecture and its constraints are documented in [`search/DESIGN.md`](search/DESIGN.md). The wider product plan is in [`docs/pipeline-plan.html`](docs/pipeline-plan.html), and supporting research is in [`docs/research/`](docs/research/). These documents describe intended work as well as implemented work, so use the project status above and the code itself to tell what is currently available.

## Security

Never commit API keys, passwords, or other credentials. Store local keys in `search/.env` and keep service secrets out of client-side website code. The `.env.example` file contains variable names only.
