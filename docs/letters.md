# Letters to send

Written by Claude on 22 December 2026. Replace everything in [square brackets]. Send letter 1 from the address that
will own the Tavily account, and the form of letter 3 from the Google account that owns the YouTube key. Keep every
answer: save it as a PDF, because it is our permission.

| Letter | When | Without a yes |
|---|---|---|
| 1. Tavily | Now, before you make the key | The AI can't search the web for new subjects |
| 2. A teacher | At any time | We leave the files alone. Showing a public video in YouTube's player is a separate thing |
| 3. YouTube | When the website, the privacy policy and a small demo are online | We may not show learners what the AI found in YouTube's videos. Then steps 2 and 3 only work with lessons from elsewhere |
| 4. Teachers whose website sets limits | Before launch | Khan Academy, MIT OpenCourseWare and NPTEL stay out. For the others you decide |

There is no letter to Google about learners under 18. Others have asked the same thing in Google's own forum in
December 2026, and Google's staff said neither yes nor no. Until that changes, we act as if the answer is no: pupils
get an app without Gemini.

## 1. To Tavily

To: support@tavily.com

> **Subject: May we keep a list of recommended teachers that we find with your search?**
>
> Hello,
>
> we are three founders in India and build a learning app. We would like to use your Search API, first on the free
> plan.
>
> Our program searches the web for pages on which learners and teachers say whose video lessons helped them. An AI
> model reads these pages. Then it searches four times more for each of the ten names that people recommend most: twice
> on the whole web, once on Reddit, and once on Hacker News and Stack Exchange together. For these three places we only
> use the short text that you send, and never open them ourselves. An AI model decides if a thread praises the teacher
> or warns about them. We keep the address of the thread, that verdict and the day, and never the text.
>
> From the other pages we keep the teacher's name and the address of the channel, the address of the page, whether a
> learner, a teacher or somebody else recommends the teacher there, and a reason in our own words. We also keep the
> addresses of all these pages. Before the AI reads one, we check the robots.txt file of its website. We don't keep the
> text of any page, we don't resell your results, and we send you no information about our learners.
>
> Your help pages seem to allow this. But your Acceptable Use Policy forbids automated harvesting unless you expressly
> permit it, and it has a rule about using results for decisions about people in education. So we would like to ask:
>
> 1. May we keep all this without a time limit, and use it in an app that people pay for?
> 2. May the app also be used by people under 18, if a parent agrees?
> 3. The list only decides whose public videos our program looks at first. Is that fine under your rules?
> 4. Reddit, Hacker News and Stack Exchange don't want programs to collect from them. Is it fine if we use your short
>    texts about their threads in the way described above?
>
> Thank you very much!
>
> [Your name], for [name of the company or the app]

## 2. To a teacher

Send it to the business address on the channel's "About" page, or through the contact form on the teacher's own
website. Don't send it to Khan Academy, MIT OpenCourseWare, NPTEL, 3Blue1Brown, Magnet Brains or Competishun: letter 4
is for them.

Two things to look at first:

- Leave out the sentence "On the web, people recommend your lessons" if `python search/memory.py` doesn't show this
  teacher for the subject.
- What happens to questions and notes that we have already made from the files, if the teacher says stop? The letter
  has one sentence for each answer. Choose one, because it is a promise.

> **Subject: May our learning app work with your lessons?**
>
> Dear [name],
>
> we are three founders in India and build a learning app. It puts courses together from the clearest explanations we
> can find, a few minutes from each teacher. On the web, people recommend your lessons on [subject].
>
> May we work with the files or the transcripts of the lessons you choose? This is what would happen:
>
> - An AI looks for the minutes that explain one thing best. It writes down what you say and show there. We use these
>   notes to choose the minutes, and to write our own practice questions and notes. People pay for those.
> - Neither we nor the company whose AI we use trains an AI with your files, and we never show them to anybody.
> - Learners watch your videos in YouTube's own player, and watching is free. Your name stands under every clip.
> - We can tell you which of your minutes help learners most.
> - You can stop at any time. Then we delete the files and what the AI wrote down about them, and take the clips out.
>   [The questions and notes we have written by then stay in the app.] [We also delete the questions and notes that we
>   made from them.]
>
> If you agree, a short reply is enough: "The lessons on [subject] are mine, and you may use them in this way." If you
> have questions or conditions, we would love to hear them.
>
> This letter is only about your files. Every app may show your public videos in YouTube's own player, as long as you
> allow embedding there, and ours may do that too.
>
> Thank you for your lessons!
>
> [Your name], for [name of the company or the app]

If a teacher doesn't want to be in the app at all, you decide what to do. The name of a channel on the list
`ASK_FIRST` in [search/filters.py](../search/filters.py) keeps its videos out.

## 3. To YouTube

This one isn't an email but a form:
[YouTube API Services, audit and quota extension form](https://support.google.com/youtube/contact/yt_api_form). Some
developers report that YouTube cut their free searches after they sent it. So send it only once, when all of this is
ready:

- the website, with YouTube's logo and a link to the privacy policy on the home page, a small demo, and a test account
  in which everything can be tried,
- terms of use that link to YouTube's terms, say that they count for our users too, and pass on the rules of
  Cloudflare and Tavily,
- a privacy policy that everybody agrees to before the app opens. It names the YouTube API Services and links to
  Google's privacy policy. It says what we save, why, who gets it and how to have it deleted, and that YouTube's
  player can show ads and set cookies,
- pictures of the home page, the privacy policy, the terms, the player and the page that shows our choice. They have
  to be at least 1280 x 720, with the browser's address bar,
- two drawings: how our program works, and what a learner does step by step.

YouTube wants the terms and the privacy policy from every app that uses its API. So we need them before the first
learner comes, even if we never sent this form.

There is no box for questions like ours. So choose the first reason in section 1, leave the quota at the default, and
put the text and the questions below into the field about your organization's work with YouTube. It takes 5,000
characters. The app earns money as "Freemium". As endpoints, choose the four that our program uses: search.list,
videos.list, playlistItems.list and channels.list. In section 5, tick "Websites & Mobile Apps" and also "Analytics &
Reporting", and fill in the part about derived metrics. A derived metric is a score or a ranking that an app makes
itself out of what YouTube tells it. That is where YouTube wants to be asked about question 2.

> Our app builds personal courses for learners. For each small learning goal, it shows a few minutes of a public
> YouTube video in the official embedded player, with the player's own controls, ads and links. Watching is free. We
> sell practice questions, notes and help, never access to the videos.
>
> We use the YouTube Data API to search for videos, playlists and channels, to see which videos are in a playlist, and
> to look up facts about a video, such as its title, channel, length and language, and whether it still exists and may
> be embedded. We delete this data or look it up again within 30 days. We never ask for views, likes or comments.
>
> We would like an AI to find out which minutes of a video explain a goal, and to write down what is said and shown
> there. A second AI, the open model Gemma run by Cloudflare, would read these notes, leave out clips with wrong or
> missing steps, compare clips of different teachers and choose the one we show first. Which clip helps best, we also
> learn from our learners' answers to our own questions. The app says that the choice is ours and not YouTube's.
>
> We ticked "Analytics & Reporting" only because this choice may count as a derived metric. We don't follow YouTube's
> view counts, subscribers or trends. In our own app we count how often it has shown a clip, how often learners ask
> for another explanation, and how many of their answers are right. We have three questions:
>
> 1. Section III.I of the Developer Policies says that no technology other than the YouTube API Services may access
>    audiovisual content. Google's Gemini API accepts links to public YouTube videos. May our server use this Gemini
>    feature to find out which minutes of a public video explain a certain topic? So far we have only used it for our own
>    trials.
> 2. May we store what the AI finds out about a video: which minutes explain which topic, the words spoken and the
>    things shown in these minutes, and whether the explanation is complete and correct? We would use this to choose
>    clips, and for our own practice questions and notes, which people pay for. If section III.E.2 or III.E.4.h stands
>    in the way: can you allow it, for example under the additional policies for derived metrics?
> 3. For how long may we store it?

## 4. To teachers whose website sets limits

This one is for Khan Academy, MIT OpenCourseWare and NPTEL, who don't want their videos in something people pay for.
Our program leaves them out until they agree. It is also for 3Blue1Brown, Magnet Brains and Competishun, whose
websites limit what others may do with the lessons, but don't say if that counts for YouTube's own player. Send it
through the contact page of their website.

> **Subject: May our learning app show your videos in YouTube's player?**
>
> Dear [name],
>
> we are three founders in India and build a learning app. It puts courses together from the clearest explanations we
> can find, a few minutes from each teacher. We would love to have your lessons on [subject] in it.
>
> Learners would watch your videos in YouTube's own player, for free, and your name would stand under every clip. We
> don't copy, change or sell any video. If YouTube allows it, an AI watches them, chooses the minutes we show, and
> helps us write practice questions and notes about them. People pay for those. So our app earns money, although
> nobody pays for your videos.
>
> Your website says: "[the sentence that sets the limit]". So we would like to ask:
>
> 1. May we use your videos in this way?
> 2. Is there anything we should do for it, such as naming you in a certain way?
>
> A short reply is enough. Thank you for your lessons!
>
> [Your name], for [name of the company or the app]
