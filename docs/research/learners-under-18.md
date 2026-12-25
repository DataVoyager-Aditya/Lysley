# Can everybody use the app from day one if we ask the age and a parent gives consent?

Researched by Claude on 22 December 2026 for the design of the search. Rules and limits change, so check again before
you build on something old.

## In short

Not from day one, but the idea is good and most of it stays. India's data law asks for a parent's consent as well, so
that part was right. A login is not enough, though: from 13 May 2027 we must check that the parent is an adult. And
two things stay forbidden even if the parent agrees. One is Gemini, Google's AI that will watch videos for us, in an
app that people under 18 are likely to use. The other is tracking anybody under 18. So we open two doors: first one
for adults, with the whole product, and later one for pupils (we suggest from 13 up), with a parent's checked consent
and without Gemini. This is our reading and we aren't lawyers, so a lawyer should look at it before pupils come in.

## What we found

Behind each point stands how we know it: tried (we tested it), official (an official page says so), reported (somebody
else says so) or our reading (how we understand a rule, or our own estimate). India's data law is the Digital Personal
Data Protection Act of 2023 with Rules of 2025. The ministry's site blocked our program, so we read copies elsewhere.

### What a parent's consent solves

- Our first duty in India. Before we save anything about somebody under 18, a parent has to agree
  ([Act, section 9](https://prsindia.org/files/bills_acts/bills_parliament/2023/Digital_Personal_Data_Protection_Act,_2023.pdf),
  official). We also have to check that this person is an adult who can be identified, and a login doesn't show that
  ([Rules, rule 10](https://dpdpa.com/DPDP_Rules_2025_English_only.pdf), official). DigiLocker, the government-backed
  app for documents, is one way to check. Nobody has to prove that they are the parent. Saying so should be enough
  (our reading).
- The contract and the money. The parent is our customer and pays (our reading). But paying doesn't prove that
  somebody is an adult: in India, banks may give children from 10 an account and a card
  ([Reserve Bank](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12835), official).
- YouTube's own condition. [Its terms](https://www.youtube.com/t/terms?gl=IN&hl=en) ask for an age of 13, and minors
  need a parent's permission (official).

### What it doesn't solve

1. Google's rule for Gemini. Gemini must not be part of an app that is made for people under 18, or that they are
   likely to use ([Gemini's terms](https://aistudio.google.com/docs/terms), official). A parent's consent changes
   nothing. Paying doesn't either: Google Cloud has the same rule and may cut us off at once
   ([section 20 d and f](https://cloud.google.com/terms/service-terms), official). The rule asks who is likely to use
   the app, not who has signed up. So asking the age only helps if the app is really made for adults (our reading).
   Developers asked Google's staff about
   [a tool for adults that prepares questions for a pupils' app](https://discuss.ai.google.dev/t/212226) and about
   [an app only for adults](https://discuss.ai.google.dev/t/207205). Neither got a yes or a no (official forum, 11
   December and 30 November 2026).
2. India's ban on tracking. Below 18 we must not track people, watch how they behave, or show them ads chosen for
   them. No parent can allow it, and the fine goes up to 200 crore rupees
   ([Act, section 9 and fines](https://prsindia.org/files/bills_acts/bills_parliament/2023/Digital_Personal_Data_Protection_Act,_2023.pdf),
   official). The law doesn't say what tracking is. We think it covers saving where pupils pause or rewind (our
   reading). Whether it covers saving answers isn't settled. One
   [privacy lawyer](https://www.dpdpa.com/blogs/dpdpa_edtech_platforms_student_data_protection.html) accepts progress
   reports, but not lessons that get harder or easier by themselves (reported). Educational institutions may track for
   their own teaching ([Rules, Fourth Schedule](https://dpdpa.com/DPDP_Rules_2025_English_only.pdf), official). An
   [advocate](https://www.livelaw.in/articles/dpdp-child-data-rules-demand-edtech-platforms-555317) writes that apps
   which sell to learners can't use this (reported), so we plan without it.
3. YouTube's rules for children's apps. In India they probably cover all under-18s (our reading). We must tell Google
   about the app, show no personalised ads, and stop tracking for videos made for kids
   ([developer rules](https://developers.google.com/youtube/terms/developer-policies), official).

### What the other services say about age

- Cloudflare, where thinking and reading run. In its [agreement](https://www.cloudflare.com/terms/),
  [developer terms](https://www.cloudflare.com/service-specific-terms-developer-platform/),
  [AI rules](https://www.cloudflare.com/service-specific-terms-other-terms/) and the
  [new agreement](https://www.cloudflare.com/terms-update/) from 15 January 2027 we found nothing about the age of
  learners (our reading, checked twice). But the AI rules forbid exploiting minors, and want a person to watch over
  important AI decisions about people, in education too (official). An adult must hold the account: Cloudflare's own
  services aren't meant for under-18s ([privacy policy](https://www.cloudflare.com/privacypolicy/), official).
- Gemma, the AI model we use there, is made by Google. But the age rule belongs to Google's own service, and we found
  none in the model's [licence](https://gemma.ai/resources/apache-2/) (our reading). So we use Gemma at Cloudflare,
  never through Google.
- Tavily, where the searches run. The account holder must be at least 18 ([terms](https://www.tavily.com/terms),
  official). We found nothing about learners who never touch Tavily, so we ask in the e-mail that we send anyway.

### The dates

| Date | What happens |
|---|---|
| 23 March 2026 | Gemini's present terms start, [with the age rule](https://aistudio.google.com/docs/terms). So it already counts (official) |
| 20 January 2027 | Last day to comment on India's draft guideline, see below ([News On AIR](https://newsonair.gov.in/centre-releases-draft-guidelines-for-safe-use-of-social-media-and-online-gaming-platforms-by-children/), 19 December, reported) |
| 13 May 2027 | India's data law counts in full: checked parents, no tracking under 18 ([rule 1](https://dpdpa.com/DPDP_Rules_2025_English_only.pdf); [the day](https://ncpcr.gov.in/suggestion/view.php?file=draft-guidelines-social-media-gaming.pdf), official) |

## What this means for us

Ask the age and bring in the parent: both ideas stay. What changes is the order. We open two doors, one after the
other. Door 1 opens when it is built and YouTube has answered. After a no, it starts with whole videos, and with
lessons whose teachers agreed. Door 2 has no date yet.

One of us, 18 or older, holds the accounts at Google, Cloudflare and Tavily. Our terms must bind everybody to
YouTube's, and our privacy page must name YouTube API Services (its tools for programs) and link to Google's
([developer rules](https://developers.google.com/youtube/terms/developer-policies), official). From the first day,
everybody has to agree to that page before the app opens, and if somebody closes the account, we delete their data
within 7 days (the same rules). India's law adds duties on 13 May 2027, for adults too. Everybody gets a clear page,
early users too: what we save, why, whom to ask, how to stop, where to complain. From then on we keep data for at
least one year, even after an account is deleted, then erase it unless another law asks for longer. YouTube's rules
accept that: where a law wants something else, the law goes first. After a leak, we tell those affected at once, and
the Data Protection Board gets details within 72 hours
([Act, section 5](https://prsindia.org/files/bills_acts/bills_parliament/2023/Digital_Personal_Data_Protection_Act,_2023.pdf),
[Rules 3 and 7 to 9](https://dpdpa.com/DPDP_Rules_2025_English_only.pdf), official).

### Door 1: adults, first, with the whole product

1. Ask for month and year of birth first: nothing filled in, no hint that 18 matters
   ([US regulator's tip](https://www.ftc.gov/business-guidance/resources/complying-coppa-frequently-asked-questions),
   official).
2. Count carefully: this year minus the year of birth, and one less until the birth month is over. We tested over a
   million pairs of birthday and date. Nobody under 18 got in, and nobody waited over a month after turning 18
   (tried).
3. Tell everybody under 18 kindly that we aren't open for them yet, and save nothing about them. A lasting mark stays
   in their own browser and stops a second try there. Still, this is a question and not a proof.
4. Make it for adults, in topics and words: college and jobs first. School topics bring in pupils whatever we ask, and
   that is what Google's rule is about (our reading). Calculus is taught at school too, so show it as college maths.
5. Keep Gemini in one part only, the one that watches videos. Then door 2 can use the same program without it.

### Door 2: pupils, later, with a parent and without Gemini

1. Give it its own web address and its own database, with no Gemini in it.
2. Bring in the parent first. The pupil shows a parent a link that works once. The parent signs in, reads one page,
   proves once to be an adult, and agrees. Before that we save nothing about the pupil. Only the parent can pay.
3. Offer that page in English and in every language of the Constitution's Eighth Schedule
   ([Act, section 5](https://prsindia.org/files/bills_acts/bills_parliament/2023/Digital_Personal_Data_Protection_Act,_2023.pdf),
   official). Make stopping as easy as agreeing ([Rules, rule 3](https://dpdpa.com/DPDP_Rules_2025_English_only.pdf),
   official). From 13 May 2027 door 1 needs both too.
4. Track nothing: no pauses, no rewinds, no watching time, no location. A pupil who is lost presses a button. The app
   may offer the next step, but the pupil decides. For each clip we only keep four counts: how often our app showed
   it, how often somebody pressed "another explanation", how many answers came, and how many were right. Never who it
   was, or when. That should be allowed
   ([Act, section 17](https://prsindia.org/files/bills_acts/bills_parliament/2023/Digital_Personal_Data_Protection_Act,_2023.pdf),
   our reading).
5. Send nothing about a pupil to an AI. Notes and practice are written once per lesson and used for everybody.
6. Tell Google on day one that the site is for children, with
   [one setting](https://support.google.com/webmasters/answer/3221080) (official). That also stops personalised ads in
   YouTube's player on our site ([YouTube Help](https://support.google.com/youtube/answer/171780), official). Leave
   out videos made for kids, as our search does.

We suggest 16 and 17 first, then 13 to 15, because the draft guideline below is stricter for the younger ones (no AI
chats, no buying). Under 13 stays closed, because YouTube's terms ask for 13. Opening before 13 May 2027 saves no
work: we found no exception for pupils who joined earlier, so they need a checked parent then too (our reading).

Before door 2 can open, we need the lawyer's answers below and two more things:

- Videos without Gemini. This is the hard part, because Gemini is the only AI we know of that opens YouTube links.
  Door 2 starts with teachers who agree and give us their file or the text of their lesson, so its library will be
  small at first. We don't plan to show pupils the list that Gemini makes for door 1, because Google hasn't allowed
  that.
- A parent check. It costs 2.49 rupees at one seller
  ([price page](https://www.messagecentral.com/product/ekyc-now/pricing/india), reported). It also needs a registered
  business. Registering is free ([Udyam](https://udyamregistration.gov.in/), official), but the seller has to accept a
  small one. Going to DigiLocker directly is free today, but a committee has to approve us, and we need a security
  check every year ([terms](https://cf-media.api-setu.in/resources/DigiLocker-Terms-of-User-Requester-june-2025.pdf),
  official, read once).

## Still open

- For the lawyer: is saving a pupil's answers in one course monitoring? Do we count as an educational institution? Is
  our page for parents complete? The lawyer needs the corrected texts: the Rules were corrected in December 2025
  (G.S.R. 892(E), we couldn't read it), and words in sections 9 and 10 of the Act in October 2026 (S.O. 5458(E),
  reported).
- For the seller and for UIDAI, the Aadhaar authority, in writing: must we register there if the check reads an
  Aadhaar document? UIDAI says that nobody may do this check for another company
  ([its answers](https://uidai.gov.in/en/ovse-faq), official).
- The [draft guideline](https://ncpcr.gov.in/suggestion/view.php?file=draft-guidelines-social-media-gaming.pdf) of
  India's child rights commission (18 December 2026, official). It is a recommendation, not a law, and it isn't clear
  whether it covers learning apps, so we could ask. Under 18 it would switch off autoplay (the next video starts by
  itself) and programs that choose what you see next (recommendation engines). An AI that picks clips could count as
  one (our reading). It also wants more than the user's own word about the age, at door 1 too.
- Google's answer. We found no written yes for anybody, not even for an app only for adults, so door 1 keeps some
  risk. A yes would change this report. So would a court ruling (cases against the law were pending, reported) or a
  lower age than 18, which the government may set for companies it finds safe
  ([Act, section 9](https://prsindia.org/files/bills_acts/bills_parliament/2023/Digital_Personal_Data_Protection_Act,_2023.pdf),
  official). We know of neither.
