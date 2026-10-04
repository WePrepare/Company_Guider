# Self-critique: the platform as a student would use it

*Written 2026-10-04, after walking every main screen as a student would: signed in as the
demo student and as a brand-new student, at laptop width (1440px) and phone width (390px),
in dark and light. Where a claim below says "verified", it was checked against the code or
a live run, not assumed.*

## Progress tracker

Updated as each fix lands. ⬜ open · 🔧 in progress · ✅ done (with where it landed).

| # | Item | Status |
|---|---|---|
| 5.1 | Consent step before the skill graph can move | ✅ `/welcome` asks first and records it through M04's endpoint; a new student is routed there; status and "turn it on" in Settings (shell 5e0e015, M04 acabbb3) |
| 5.2 | "Focused interview" actually focuses | ✅ `POST /v1/interviews` takes `focus_concepts`, which are planned as one segment and become M05's coverage debt; Today, the skill graph and the notes all send a focus (M06 bc80b6d, shell 5e0e015). Live-checked: the plan reads "Focus: Recursion" |
| 5.3 | Speak answers (voice) + code mode | ✅ Mic (browser speech recognition) into an editable box, with a filler-word count; Code mode (monospace, Tab indents, sent fenced) (M06 bc80b6d) |
| 5.4 | Real-feeling account; staff roles hidden | ✅ College-email sign-in: the id is derived from the email, so it is the same on any device. Staff identities are behind `/signin?staff` (shell 5e0e015). Real SSO is still PLATFORM_TODO §1 |
| 4.1 | "How did I do?" per question | ✅ Strong / Partly there / Not yet from the key points covered (core v0.13.0 `answerBand`, M06 bc80b6d). Live check found M13 marking paraphrases as missing; fixed (M13 7d350aa) |
| 4.2 | Screens lead into each other | ✅ JD page → "Practise for this job" (M02 857f715); resume → "check against a job" and "practise defending it" (M01 7d2c7de); notes → practise again and how it was marked; "Practising for" picker on `/mock`. Also found and fixed: the shell never mounted most M01/M02 pages, so those links bounced to Today (shell f1d35ef) |
| 4.3 | "How do I get better" for a weak topic | ✅ Learn panel in the skill-graph drawer: what the topic builds on (with your state on each), what it unlocks, other names, practise it, read up on it (M04 acabbb3) |
| 4.4 | Student "Evaluation" = my scored answers | ✅ "My answers" at `/answers` (band, how it was marked, practise again); the bench moved to the Staff menu (shell 5e0e015) |
| 4.5 | Onboarding: what I'm preparing for, drive countdown | ✅ Welcome questions are saved to M04's new profile; Today counts down to the next drive and puts it first when it is ≤14 days away (M04 acabbb3, shell 5e0e015) |
| 3.1 | Hide the engine room (module codes, ids, jargon) | ✅ No module codes in headings and no ids. Plain words: claims → lines to defend, ontology → skill graph, corpus → student reports, kp_N / entailment / checksum / M12 shown in dev mode only (M01 7d2c7de, M13 adce572, M15 1b5ccbf, M04 acabbb3) |
| 3.2 | Less explaining | ✅ Every entry screen has a one-line subtitle, and the reasoning moved into "How this works" (M01, M02, M04, M06, M15, shell) |
| 3.3 | Reminders to come back | ✅ Reminder time in the profile, plus a daily `.ics` with an alarm; each drive can be added to the calendar with a day-before alarm (shell 5e0e015) |
| 3.4 | Interview progress | ✅ Round stepper and "Question 2 of about 7" (M06 bc80b6d) |
| 3.5 | History page | ✅ `/history`: every interview by month, and which topics moved up or down from first answer to latest (shell 5e0e015) |
| 3.6 | Settings & profile (export / delete my data) | ✅ `/settings`: profile, drives, goal, reminder, consent, download my data, delete (type DELETE) (shell 5e0e015, M04 acabbb3) |
| 2.1 | One header style across screens | ✅ `PageHeader` (core v0.13.0) on the student-facing screens of M01, M02, M04, M06, M13, M15 and the shell |
| 2.2 | Skeleton loading | ✅ Core `Skeleton`/`SkeletonRows`/`SkeletonCards` in M04, M06 and the shell (M01, M02 and M13 already had their own); the plan build shows its real steps in order |
| 2.3 | Staff/dev surfaces hidden from students | ✅ System is staff-only (in the menu and on the route); the dev footer shows only on staff sign-in (shell 5e0e015) |
| 2.4 | Phone navigation | ✅ Bottom tab bar (Today, Interview, Skills, Companies, More) with safe-area padding; checked at 390px (shell 5e0e015) |
| 2.5 | Help & feedback | ✅ `/help`: common questions, shortcuts, and a pre-filled problem report; linked from the account card (shell 5e0e015) |
| 2.6 | Accessibility audit | ✅ axe-core (WCAG 2.1 AA) over 17 student pages, dark and light: every page passes. Contrast fixed at the token level (brand-ink, on-brand, ink-faint, quote mark), plus the progressbar, labels and an aria-disabled rail item (shell 2432545, M01 a003765, M04 8f54fa6). The interview room has a heading, announces each new question in a live region, and every control has a name; the answer box is one Tab away (M06 c30c4c5). Not done: a run with a real screen reader (NVDA/VoiceOver), which needs a person |
| 1.1 | Honest milestones | ✅ Six milestones, each earned from counts (first interview, streaks, first solid topic…), with progress shown toward the next (shell 5e0e015) |
| 1.2 | Share a summary | ✅ "Share a summary" on the notes copies or shares the questions and their bands; nothing is posted (M06 bc80b6d) |
| 1.3 | Practise with a friend / cohort figures | ✅ `GET /v1/interviews/stats` (counts only) feeds Today's "Practising this week" card, with an invite link (M06 bc80b6d, shell 5e0e015) |
| 1.4 | Meet your interviewer | ✅ Drawn faces for interviewers; the panel is shown on the setup screen and in the plan (M06 bc80b6d) |
| 1.5 | Keyboard shortcuts | ✅ N, G then T/S/A/H/C/`,`, and ? for the list (shell 5e0e015) |
| 1.6 | Kinder pause rule | ✅ One pause per 15 planned minutes; the button shows how many are left (M06 bc80b6d) |

## How to read the tiers

| Tier | Meaning |
|---|---|
| **5** | Breaks the product's core promise. A real student would hit it in the first week and stop coming back. |
| **4** | Serious friction in the main journey. The student can get through, but it feels unfinished. |
| **3** | Something any modern platform has; its absence is noticed. |
| **2** | Polish and trust. Small on its own; together it decides whether it feels premium. |
| **1** | Nice to have. Delight, not need. |

## The short verdict

As a demo, it is strong: the Today screen, the interview room, the company pages with their
sources and the live-moving skill graph are things a panel will remember.

As a product I'd use every day for a month before placements: **not yet**. The loop that is
supposed to bring me back (practise → my skill graph moves → it tells me what to practise
next) is broken for every new student by one missing screen (5.1), and the "what to practise
next" step doesn't actually do what it says (5.2). Fix those two and the platform goes from
impressive to useful.

**If I could fix only three things:** a consent step (5.1), focus that really focuses (5.2),
and speaking my answers instead of typing them (5.3).

| Tier | Count |
|---|---|
| 5 | 4 |
| 4 | 5 |
| 3 | 6 |
| 2 | 6 |
| 1 | 6 |

---

## Tier 5 — breaks the core promise

### 5.1 A new student's interviews never reach their skill graph
- **What I'd expect:** I take an interview, and my skill graph, my Today screen and my
  "what is blocking you" all update.
- **What happens:** the notes say *"This session didn't update your skill graph — consent
  isn't recorded yet"*. There is no screen anywhere where I can give that consent
  (**verified**: no student-facing frontend calls M04's `POST /consent`). The demo student
  only works because `Memory/Backend/seed.py` grants consent for them.
- **Why it matters:** for every real student, the growth chart, Today's focus, the bottleneck
  card and the celebration stay empty forever. The habit loop never starts.
- **Fix:** a one-time consent step before the first interview (one sentence on what is
  stored, why, and how to delete it). It calls M04's existing endpoint. Show its status in
  settings (3.6).

### 5.2 "Start a focused interview" isn't focused
- **What I'd expect:** Today says *"Practise Recursion — it sits underneath 20 of your weak
  topics"*. I press the button and get recursion questions.
- **What happens:** the button opens a generic mock interview (`/mock`, no parameters,
  **verified**). Neither M06 nor M05 accepts a "focus on this concept" input today.
- **Why it matters:** this is the platform's smartest recommendation, and following it
  doesn't do what it promised. A student notices the first time.
- **Fix:** `POST /v1/interviews` takes `focus_concepts`; M06 passes them to M05's selection
  (weighting the target concept and its prerequisites). Until then, say "Start an interview"
  rather than "focused".

### 5.3 I can only type my answers
- **What I'd expect:** to speak, because placement interviews are spoken. Coding rounds need
  an editor.
- **What happens:** *"Typed only for now — speaking out loud arrives with the voice
  engine"*. The voice engine (M11) and live coding (M07) are not built.
- **Why it matters:** typing three paragraphs feels like an exam, not an interview, and it
  trains the wrong skill. The communication feedback is judging writing, not speaking.
- **Fix (cheap, interim):** browser speech-to-text (Web Speech API) into the existing answer
  box, behind a mic button, with the transcript editable before sending. Add a monospace code
  box for DSA questions. Neither needs a new backend.

### 5.4 There is no real account
- **What I'd expect:** sign in with Google or my college email, and see my data on any device.
- **What happens:** "Who's practising today?" is a development picker that also offers
  *Administrator* and *Placement officer* to anyone. My data is tied to this browser's
  storage. The footer says "Development sign-in".
- **Why it matters:** fine for a demo. A blocker for any real pilot, and showing staff roles
  to students undermines the privacy story the platform tells everywhere else.
- **Fix:** PLATFORM_TODO §1's provider half (Google / college SSO behind `ai_core.identity`).
  Until then, hide staff roles unless the link carries `?as=`.

---

## Tier 4 — serious friction in the main journey

### 4.1 "How did I do?" has no answer
- **What I'd expect:** after each question, a clear verdict I can act on.
- **What happens:** the notes give careful written feedback and "what a strong answer
  covers", but no overall outcome. *"Scores appear here once they are calibrated against
  human raters."*
- **Why it matters:** the honesty is right, but students need *a* verdict to feel progress.
  Every competitor gives one.
- **Fix:** a word-based band per question, not a number (Strong / Partly there / Not yet),
  derived from which key points the answer covered, which the report already knows. Same
  vocabulary as the skill graph's states.

### 4.2 The screens don't lead into each other
- **What I'd expect:** each step offers the next one.
- **What happens:**
  - the job-description page has no "Practise this JD" button (**verified**: no `/mock?jd=`
    link exists, though M06 reads that parameter);
  - the resume page has no next step;
  - the notes don't offer "practise this topic again" or link to the evidence for a score;
  - the mock-interview page can't pick a target role or company (only a URL parameter can).
- **Fix:** four links and a "Practising for: [JD / company drive / general]" picker on
  `/mock`. Small work, big feeling of a connected product.

### 4.3 I find out what's weak, but not how to get better
- **What I'd expect:** "Recursion is blocking you" followed by what recursion is, a
  five-minute refresher, and practice questions.
- **What happens:** the only action anywhere is "take another interview". The study-plan
  module (M16) isn't built.
- **Fix (interim):** a "Learn" section in the skill-graph drawer: the concept's description
  from M04's ontology, the key points a strong answer covers (M05 already has them), and
  three practice questions.

### 4.4 "Evaluation" in a student's menu is a developer tool
- **What I'd expect:** my scored answers.
- **What happens:** a bench with a fixture dropdown (`two_sum_hashmap · dsa_verbal`), an
  "ensemble" picker (`n1_practice — 1 evaluator`) and "regression cases".
- **Fix:** move this bench to the Staff menu. The student's "Evaluation" becomes a list of
  their own scored answers, each opening M13's evidence page.

### 4.5 It never asks what I'm preparing for
- **What I'd expect:** a short first-run: my target role, companies, drive dates, year and
  branch. Then a countdown ("TCS Digital in 12 days") and a plan.
- **What happens:** nothing asks. Today can't know I have a drive next week.
- **Fix:** a three-question onboarding saved to the session profile, a countdown card on
  Today, and Today's focus weighted toward the nearest drive's topics (M15 already knows
  them).

---

## Tier 3 — what any modern platform has

### 3.1 The engine room shows through
Module codes in headings ("Skill graph · M04", "Mock interview · M06"), raw ids
(`concept:recursion`, `4d0aa1c0` under my name) and engineering words (claims, superseded,
unconfirmed, ontology, "ability estimate −1.55 give or take 0.73"). To a student these read
as errors. **Fix:** one vocabulary pass; ids and estimator numbers behind a "details"
disclosure.

### 3.2 Too much explaining
Most screens open with a paragraph of rationale ("Every bar is a belief with the answers
behind it…"). It's honest, and it's tiring. **Fix:** a one-line subtitle per screen; the
reasoning goes into "How this works" disclosures.

### 3.3 Nothing reminds me to come back
The streak only works if I remember to open the site. **Fix:** an opt-in daily reminder
(email or browser push) at a time I choose, and an "add my drive to calendar" button.

### 3.4 In the interview, I don't know how far along I am
The header says "Question 1" with no total and no sense of the rounds left, so I can't pace
myself. **Fix:** a small stepper (Warm-up · Technical · Closing) from the plan data the
session already has.

### 3.5 No history
Today shows four recent sessions. There's no page with all my interviews and how I've
changed across them (follow-ups held per topic over time). **Fix:** a History page from
M06's session list and M04's trajectory.

### 3.6 No settings or profile
No name, so the greeting is anonymous. The weekly goal lives in one browser. Consent has no
home. M04 already has data export and delete endpoints with no screen behind them
(**verified**). **Fix:** a small settings page: name, goal, consent, export my data, delete
my data.

---

## Tier 2 — polish and trust

### 2.1 Module screens don't share one header style
The Evaluation screen uses a small heading, others use display headlines, and Companies leans
heavily on monospace. The shell's chrome is consistent; the pages inside it aren't. **Fix:**
a shared `PageHeader` in `@ai/core` used by every module.

### 2.2 Loading is text, not shape
"Reading your skill graph…", "Opening the interview…". A cold first interview plan can take
several seconds with little feedback. **Fix:** skeletons that match the layout, and a
progress line while a plan is being built.

### 2.3 Staff and developer surfaces are visible to students
"System" sits in the student menu; the sign-in footer mentions `AI_AUTH_MODE=dev`. **Fix:**
show System only to staff; hide the dev footer outside development.

### 2.4 Phone use is passable, not designed
No horizontal scroll at 390px, but the top navigation is an eight-item sideways strip, and
the interview's answer box with the on-screen keyboard is untested. **Fix:** a bottom tab
bar with four items (Today, Interview, Skills, Companies); test the composer with the
keyboard open.

### 2.5 Nowhere to ask for help or report a problem
Only the ⚑ on a question. **Fix:** a "Help & feedback" item in the account menu.

### 2.6 Accessibility has not been audited
Faint text sits near the AA contrast limit in dark mode, and nothing has been tried with a
screen reader end to end. **Fix:** one axe pass plus a screen-reader run through the
interview.

---

## Tier 1 — nice to have

- **1.1 Honest milestones:** first interview, a 7-day streak, first concept reaching
  "solid". Earned, never bought or inflated.
- **1.2 Share a summary** with a friend or the placement cell, consent-gated (M01 already has
  share grants).
- **1.3 Practise with a friend,** or see cohort figures ("14 students are preparing for TCS
  this week"). Counts only, never names.
- **1.4 Pick your interviewer:** see the personas before starting, with a face rather than
  initials.
- **1.5 More shortcuts:** N for a new interview, G then S for skills. ⌘K already exists.
- **1.6 A kinder pause rule:** one pause of five minutes is strict for a 45-minute session.

---

## What already feels right (keep it)

- **Today** tells me one thing to do, with a reason, and my streak is honest about what
  counts.
- **The interview room** feels like talking to someone: the persona, the bubbles, the
  answer box in reach.
- **"Session complete"** gives real counts and a clear next step.
- **Company pages** show where every fact came from. No competitor does this.
- **The skill graph moving while I watch**, with a small celebration when something goes up.
- **⌘K**, dark mode, and the speed of the shell.

---

# Round 2: the first page, and the order of things

*Walked 2026-10-04 as three people, desktop (1440px) and phone (390px): a visitor who has
never signed in, a brand-new student going from sign-in to their first Today, a student
coming back the next day with one interview done and a drive in 8 days, and a placement
officer. All screenshots are from the running platform.*

The first page decides whether a student stays. Each screen should open with the one thing
that matters most to that person right now, then what supports it. Ordering principles used
below:

- **Urgency, then habit, then feedback, then progress, then social.** A deadline beats a
  setup task, and a setup task beats a chart.
- **Time to value.** The first session should reach the moment the product proves itself
  (an interview, then notes on it) in as few screens as possible. Duolingo puts the first
  lesson before the account form for this reason.
- **Ask in context.** Ask permission at the moment it matters, after saying what it buys
  (the permission-priming pattern iOS apps use). Don't put it on the first screen.
- **Progressive disclosure.** Five empty cards teach a new student that the product is empty.
  Show a card once it has something to say.
- **Menus by frequency.** What you do daily goes first and setup goes last. The first and
  last items are the ones people remember (the serial-position effect).
- **Each role lands on its own work.**

## Progress tracker: round 2

| # | Finding | Status |
|---|---|---|
| F1 | The first screen after sign-in is a consent form | ✅ The first screen is now "What are you preparing for?". Consent is the last step ("Save your progress?"), asked just before the interview it covers (shell 39b0ab0) |
| F2 | Onboarding ends on a dashboard, not in the product | ✅ The last screen offers **Start my first interview**, which builds a 15-minute Practice plan and opens it; Today is the second choice. Checked live (shell 39b0ab0) |
| F3 | A brand-new student's Today is five empty cards | ✅ The first-run Today shows the next step, the setup steps as links, "What your first interview unlocks" (labelled examples) and the week's cohort. The other cards appear after the first interview (shell 39b0ab0) |
| F4 | "Add your resume" outranks a drive 8 days away and a first interview | ✅ New priority: open interview → drive ≤14 days → first interview → resume → weak topic → momentum. Live: a student with TCS NQT in 8 days now sees "Practise for TCS NQT" first (shell 39b0ab0) |
| F5 | An interview left half-done isn't on Today | ✅ "Pick up where you left off" (or "Your interview is planned") comes before everything else (shell 39b0ab0) |
| F6 | Today never says how the last interview went | ✅ "Your last interview" shows band counts, "Read the notes" and "Practise <weakest topic> again". "Being marked" appears only when M06 says an answer is queued (shell 39b0ab0, M06 e26ce1c) |
| F7 | Today's order puts the chart above the deadline and the feedback | ✅ Focus · Streak / Last interview · Next drive / Skill graph · Milestones / cohort footer, in the same order on a phone. The growth line draws only once there are two days (shell 39b0ab0) |
| F8 | The menu starts with setup pages; the main action is fifth | ✅ Today and Mock interview, then Progress (My answers, Skill graph, History), then Prepare (Companies, Job description, Resume) (shell 39b0ab0) |
| F9 | Staff land on a tour of student modules | ✅ Staff land on their queues with counts: reports to review, reported claims, and for admins disputed marks and a stuck outbox (live: 1 dispute, 14 stuck). Their menu leads with Staff, without the student-only pages, and the phone tab bar follows the role (shell 39b0ab0, M13 84b3a8d, M15 fe589da) |
| F10 | The sign-in page asks before it shows | ✅ On a laptop, a labelled example exchange, its band and the topic it moved, plus three numbered outcomes, sit beside the form. On a phone the form comes first, then the preview, then the staff link (shell 39b0ab0) |
| F11 | The first interview defaults to 30 minutes of "Mock" | ✅ `/mock` reads `?minutes=&mode=`, and a student who has never practised defaults to 15 min Practice. Checked live (M06 e26ce1c) |
| F12 | Two or three "start an interview" buttons compete on Today | ✅ The header's "New interview" shows only on desktop, and only once the student has practised (shell 39b0ab0) |

## The findings

**F1. The first screen after sign-in is a consent form.** A new student's first view of the
product is "One thing before you start" and three paragraphs about data. Consent is needed,
but not first: ask what they are preparing for first, which invests them, and ask to save
progress at the end, just before the first interview it applies to.

**F2. Onboarding ends on a dashboard.** After four questions the button says "Take me to
Today", and Today asks them to upload a resume. The momentum is lost one step before the aha
moment. The last screen should offer **Start my first interview** (planned and ready), with
Today as the second choice.

**F3. A brand-new student's Today is five empty cards**: streak 0, skill graph 0, no drive,
no recent interviews, no milestones. On a phone that is 4,400px of "nothing yet". Before the
first interview, Today should show the next step, the setup steps, a short preview of what
the first interview unlocks, and the "students practising this week" count. The other cards
appear once they have something to show.

**F4. Wrong priority in the focus card.** "Add your resume" is checked first, so a student
with TCS NQT in 8 days is told to upload a document. The order should be: an unfinished
interview, then a drive within 14 days, then the first interview, then the resume, then the
weak topic, then "keep your momentum".

**F5. An interview left half-done isn't on Today.** Only the setup screen mentions it.
Coming back to an open interview is the most likely reason to open the app.

**F6. Today never says how the last interview went.** "Recent interviews" lists "Mock · 30
min · Notes". The result is what brings a student back (Strava leads with your last
activity), so the latest interview should show its bands (2 Strong · 1 Partly there) and
link to the notes.

**F7. The order inside Today.** The skill-graph chart (2 columns, plus a broken-looking
one-day "growth" line) sits above the drive countdown and the last result. Better order:
**Focus · Streak**, then **Last interview · Next drive**, then **Skill graph · Milestones**,
then the cohort count as a slim footer. On a phone that is action, habit, feedback,
deadline, progress, rewards, social. The growth line only draws once there are two days to
compare.

**F8. The menu starts with setup.** It reads Prepare: Today, Resume, Job description,
Companies, then Practise: Mock interview, and so on. Today is filed under "Prepare", and the
action students take most is fifth. Better: **Today, Mock interview**; then **Progress**: My
answers, Skill graph, History; then **Prepare**: Companies, Job description, Resume.

**F9. Staff land on a tour of student modules.** A placement officer's first page is "Signed
in as staff… the platform below" and eight module tiles. Their menu also opens with Resume,
My answers and Skill graph, which are a student's own and give them nothing. Staff should
land on their own queues with counts (experience reports to review, reported claims,
disputes, a stuck outbox) and this week's practice numbers. The menu should lead with the
Staff group and hide the student-only pages.

**F10. The sign-in page asks before it shows.** A first-time visitor gets a headline, a
tagline and an email form. On a laptop there is room to show what they get: a glimpse of
the interview, a band, and the skill graph moving. The form goes beside it. On a phone the
form stays high, and the preview comes after it.

**F11. The first interview defaults to 30 minutes of "Mock".** For someone who has never
done one, the gentlest real start is 15 minutes of Practice (hints on, a retry allowed).
Links from the first-run screens should preselect it.

**F12. Competing buttons.** Today's header has "New interview", the focus card has its own
button, and the phone's tab bar has Interview. Show the header button only on desktop, and
only once the student has practised.

---

# Round 3: resume review and live editor (Resume Worded as the reference)

Asked: does the resume page take a PDF, and is there a live editor like Resume Worded
(or the requirements-review tool built earlier)? It took PDFs and DOCX already, with a
"fix what we read" step and the three-pane "as an interviewer sees it" view. It had no
line-by-line fix flow and no document that changes as you edit, and the original-page
view had never worked.

| # | Item | Status |
|---|---|---|
| R1 | A review with checks, issue cards (Apply fix / Fill the blanks / Edit / Ignore) and a live document | ✅ `/resumes/:id/review`, 11 checks, counts not a score; fixes never add a fact (M01 4c2e6d7) |
| R2 | Original PDF page view in the shell | ✅ Was returning 403: an `<img>` can't send the identity the router requires. Now fetched with the session's headers (M01 4c2e6d7) |
| R3 | Your own resume shows text only | ✅ Re-uploading the same file used to return the old row with no original. It now attaches the file, so the page view comes back (M01 6f85539) |
| R4 | An overall score like "87 / 100" | ⬜ Your call. M01's spec rules it out (§15 decision 1, and the Resume Worded read-through in M01_TODO §11.7). Its fallback is a separate "ATS view" tab, off the main flow |
| R5 | False alarms on the real resume: counts read as "no number", 22 skills called unused, 3 blanks on a long line, a timing template on a patent | ✅ Each check now says only what is true (M01 4c37bb8) |
| R6 | Delete a resume, with a pop-up, without losing the projects and skills in it | ✅ Remove from the resume list, the review page or Privacy. The dialog says what goes and, with counts, what stays in the library. The newest remaining resume becomes current (M01 6f85539) |
| R7 | Store achievements and certifications (and projects, skills) to pick from when editing or making a new resume | ✅ `/resume/library`: every upload fills it, de-duplicated, with titles and where each came from. Edit, move, remove or add items. "Build a new resume" turns a selection into resume text, then copy, download or check it. The review editor has "Pick from your library" (M01 6f85539; Ctrl K action, shell) |
| R8 | Uploading an older version again left the newer one current (and once, two at once) | ✅ Re-uploading a version makes it current (M01 6f85539) |
