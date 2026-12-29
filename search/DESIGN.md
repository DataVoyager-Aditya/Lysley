# How the course maker works, and why

## The idea

There are good explanations of nearly everything, but they are scattered. One lesson explains threading well and rushes the bobbin. Another one does the opposite.

So we don't recommend videos. We take the best minutes out of several lessons and put them in the right order.

## The way from a wish to a course

1. **Understand the wish.** Sarvam 105B turns "I want to sew" into concepts, and each concept into goals. A goal is as big as a chapter in a teacher's video.
2. **Write a card for each goal.** It has the steps of a good explanation, and one task with its solution. Sarvam 105B writes the goals and the cards. GLM 5.3 Flash looks for mistakes in them and corrects them. If one was serious, it looks a second time.
3. **Write questions.** GLM writes four for each goal, each with four answers to choose from. Sarvam 105B has to answer them, without knowing which answer we think is right. Two of those that it gets right go into the course.
4. **Search.** Sarvam 105B thinks of three searches: two for lessons in the learner's language, written the way people in India type them, and one for lessons in English.
5. **Leave out what we can't use.** Our own code does this, without AI: videos that can't be shown in other apps or are blocked in India, live streams, videos for kids or only for adults, other languages, long videos without chapters, and lists of chapters that go on after the end of the video. Also Khan Academy, MIT OpenCourseWare and NPTEL, until we have asked them, because they don't want their videos in something that people pay for.
6. **Choose the likely lessons.** Prism answers one question about each one: does it seem to teach one of our goals?
7. **Pick the parts.** Sarvam 105B reads the titles and chapters and names the first and the last chapter for each goal, for up to three parts. It only gives numbers. The times come from the teacher, so the AI can't invent them. A part takes between 15 seconds and 30 minutes.
8. **Ask again.** Prism sees each part and its goal on its own and says how sure it is that the part shows the goal, alone or as a step of something bigger. From 0.7 on, it counts as a yes. Only a part with two yeses gets into the course.
9. **Look once more.** If some goals have no part yet, Sarvam 105B thinks of up to three better searches for them, and steps 5 to 8 run again.
10. **Translate.** Sarvam 105B puts goals, steps and questions into the learner's language. We write and check everything in English first, once for all languages. If a translation fails, the text stays in English. Titles stay as they are.

If no part is good enough, the goal has no clip. We never fill it with something bad.

### Course checkpoints and video transitions

1. Plan the full sequence of concepts once and build them in order. Save each completed prefix to the same course ID the finished course will use. If generation stops, the app can open the saved lessons. Retrying the same wish and language reuses cached work. The browser worker stops after eight minutes without progress.
2. After choosing clips for a concept, ask Prism whether each next clip seems to pick up where the previous lesson leaves off. This also checks the transition from the previous concept. Compare the titles and teacher-written chapters for missing setup, jumps or repeated segments.
3. First try the alternatives already found for the goal. If none fits, run one targeted follow-up search per concept using the previous and next goals. A replacement still has to pass the normal relevance checks and the transition check.
4. When a suitable handoff is unavailable, keep any independently useful clip and compare what the previous written lesson teaches with what the next lesson needs. If there's a specific missing skill, teach it with a short explanation, concrete steps or an example, and a readiness check. A second model checks the bridge before it is shown. A missing video on its own doesn't create a bridge. If YouTube search quota runs out, finish the written lessons and report that the video search can be retried. If Sarvam stops, the completed concepts stay available.

Prism assesses the published metadata. A person watching the videos still needs to verify the actual teaching handoff.

### Source fallback

- A lesson with no usable clip searches for written material. For a real bridge gap, the module first looks for a dedicated clip with the existing relevance checks. If none fits, it searches for written material. The checked original explanation is the last fallback.
- Prism routes written discovery by the lesson goal. The generator searches publisher-owned subject catalogs, MedlinePlus and Europe PMC for health, and licensed Crossref abstracts for research across disciplines. Wikimedia remains a general fallback. An optional Brave key expands discovery within the selected set of reviewed publishers. The server verifies section headings and Prism ranks candidates for clarity, coverage, and learner fit. Text excerpts and scores stay out of saved courses.
- The course points to a specific named section, with published attribution and a link. When the publisher exposes a section anchor, the link opens there. Original notes and practice remain available beside the source.

### Learner personalization

- The intake uses the learner's goal, experience, learning preferences, available minutes, optional deadline, and completed topics. An optional five-question diagnostic adjusts the starting level.
- The planner starts from a concrete end outcome and a checklist of essential skills in prerequisite order. A second pass reviews the complete module and lesson plan for jumps and missing steps before video search. The generator checks that every essential skill has a lesson, in order, and sends each lesson's checklist to the notes and clip checks. Essentials, Standard, and Deeper allow at most 6, 9, and 16 lessons. A smaller time budget groups related skills together. If a reviewed plan still doesn't fit, the app asks for a narrower goal or deeper course.
- Quiz evidence and preferences persist in the browser. Misses suggest another explanation or the written steps, queue a next-day review, and inform future plans. Written lessons remain available if a clip is unavailable or the learner chooses text.

## Why chapters

YouTube's rules don't allow programs to take a video or its sound. So nothing here has seen or heard the lessons.

But many teachers write into the description where each topic begins, such as "2:15 Threading the needle". In December 2026 we counted: of 600 videos about six subjects, 191 had such a list. A short video about one thing is a part too, also without chapters, if it takes between 4 and 12 minutes.

This has a limit that everybody should know: **we choose by what the teachers write. We can't check if what they say is right.** That is why two AIs have to agree, and why the goals, steps and questions don't come from the videos.

It is also why Saaras and our judge have no work here at the moment. Both need words that somebody said. They are finished and tested with stand-ins.

So a goal must be as big as a chapter. "Raise the presser foot" takes two seconds, and no teacher gives it a chapter of its own. When our goals were that small, half of them had no clip.

## Why two AIs write a course

In our first real course, one sentence was false: that you lower the presser foot of a sewing machine to thread it. You have to raise it. Sarvam 105B had written it, and used it in the steps and in two questions as well. A second AI that only solved the task didn't notice, because the mistake was already in the task.

So now a second AI looks for mistakes. We tried four of them with 35 sentences about five subjects, in which we had hidden 9 mistakes, and asked twice:

| Who looked | Mistakes found, of 18 | Right sentences called wrong |
| --- | --- | --- |
| Gemma 4 | 18 | 0 |
| GLM 5.3 | 18 | 0 |
| **GLM 5.3 Flash** | 17 | 0 |
| Sarvam 105B | 18 | 3 |

GLM 5.3 Flash costs a small part of the first two, so we took it. It isn't perfect, and neither is a course: nobody but a teacher can promise that every sentence is right.

## Why Sarvam 105B translates

We put the same four cards into Hindi in four ways. Sarvam 105B, answering at once, took two seconds, cost 0.05 rupees and had the clearest sentences. When it thought first, it left many words in English. Mayura cost 7.50 rupees and mixed up the eye of a needle with its tip. For the other languages, we put eight difficult lines into each one, and GLM translated them back. In seven of ten, the meaning came back right. For Marathi, Tamil and Telugu, GLM gave us nothing that we could use. Nobody who speaks these languages has read a whole course yet.

## Why Prism asks for the second opinion

An AI that writes can talk itself into an answer. Prism only gives a number for each answer, so we decide where "yes" begins. It reads the text once, however many questions we ask, and its answers are free. We use its number only for yes or no, and keep none of them.

## The judge and its exam

The judge reads an explanation and says if a step is missing or something is false. A cheap judge is only good if it is right. So it has to pass an exam.

Sarvam 105B writes 40 good explanations. Our own code damages copies of them: it takes out one step, changes a number, swaps a word for its opposite, or adds small talk and praise. Our code did the damage, so it knows the right answers. Only for the swapped words it has to trust Sarvam 105B, which suggests them.

A judge must find at least 80 of 100 damaged ones and let through 75 of 100 good ones. It must also not fall for longer texts, praise or repetition. The judges take turns, the cheapest first: Prism, then Sarvam 105B without and with thinking, then GLM 5.3 Flash. The first one that passes gets the job. If nobody passes, it is Sarvam 105B with thinking.

## YouTube's rules

We read [the rules for developers](https://developers.google.com/youtube/terms/developer-policies) in December 2026. This is what follows from them.

The course maker:

- uses only the official API, and never takes a video, its sound or its subtitles
- never asks for likes, views or comments, and gives no video points
- deletes what YouTube told it after 7 days, and a course after 14, each time it runs. YouTube allows 30, so somebody has to run it at least once a week, also without a wish
- keeps titles and channel names as they are. From the names of chapters it takes away times, numbers, links and decoration, and cuts them at 100 letters
- puts nothing from YouTube into the tasks in which the AI writes goals, steps and questions

An app that shows these courses has to:

- play the clips in YouTube's own player, with nothing on top of it, and without asking for anything before a clip can be played
- show that the videos come from YouTube, and that goals, steps and questions are ours
- have a privacy policy that says it uses YouTube's API and what goes to Sarvam, and link to YouTube's terms

One question is open. The rules forbid making "new or derived data" from YouTube's data, and don't say if choosing a chapter counts as that. Only YouTube can answer it.

## What is tested, and what isn't yet

| What | How it was checked |
| --- | --- |
| The code | with stand-ins for Sarvam and YouTube |
| Searching YouTube, and leaving out what we can't use | really, with three concepts in Hindi, Tamil and English |
| Reading chapters | really, with the descriptions of 600 videos |
| Playing one chapter in our own page, with YouTube's player | really, with one video in one browser. It began and stopped at the right second and showed Hindi captions |
| A whole course | really, twice: threading a sewing machine in Hindi, and for loops in Bengali. We read all ten cards about sewing in English, and one had a mistake: it left the end of the thread in front of the needle |
| If the clips teach what they should | only by their titles and chapters. **We haven't watched them yet** |
| The judge, its exam, and Saaras | **not yet** with the real Sarvam |
