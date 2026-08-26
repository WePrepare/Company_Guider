# Data and Access Requirements — Module-Wise

**Project:** AI Interviewer — an adaptive, evidence-grounded interview preparation platform
**Programme:** B.Tech CSE (AI), Final Year Project
**Submitted to:** Dr. Geetha M
**Submitted by:** Ansh Bajpai
**Date:** 23 August 2026

---

## 1. Purpose of this document

Respected Ma'am,

This document lists the data and institutional access our project requires, organised **module by module**, with the technical justification for each item and the specific acceptance criterion that cannot be evaluated without it.

It is organised this way deliberately. A consolidated request ("we need placement data") is difficult to evaluate and easy to over- or under-approve. Stating which module consumes each item, and what measurable claim fails without it, allows each request to be judged on its own merits — and allows any of them to be refused without blocking the rest.

Three points to state at the outset:

1. **We are not requesting student names, roll numbers, or academic marks** for any module. Drive-level and pseudonymised data is sufficient throughout. The only exception is the outcome-label linkage in M19, which is performed on identifiers we supply, so that names never leave the placement cell's office.
2. **Nine of the nineteen modules require no external data at all.** These are listed in Section 5 for completeness, so that the scope of what is being asked is visible against the scope of what is not.
3. **The largest single item is not data but authoring effort** — approximately 1,000 hours of question, rubric and template writing that carries no external dependency and is already under way. The requests below are the subset that we genuinely cannot produce ourselves.

---

## 2. Summary of the request

| Source | Items | Approval required |
|---|---|---|
| Placement Cell — drive-level | Drive archive, job descriptions, company list, eligibility criteria, batch statistics | Permission only |
| Placement Cell — student-level | Outcome labels for pilot participants | Signed MoU + consent |
| Institutional Ethics Committee | Clearance for human-subject collection; consent language review | Formal application |
| Department / Faculty | Ontology review, syllabi, rubric review, rater credit, storage | Departmental |
| Students and alumni | Resumes, repositories, post-drive reports, pilot participation | Individual written consent |

**Blocking dependency:** ten of the datasets below cannot begin until ethics clearance is obtained. We would be grateful for guidance on the application process as the first priority, ahead of any of the data requests themselves.

---

## 3. Module-wise requirements

### M01 — Resume Ingestion and Claim Extraction

| | |
|---|---|
| **Required** | ~100 real student resumes; 30 of these hand-annotated by us into a golden set |
| **Format** | Original PDF/DOCX files — not printouts or screenshots |
| **Source** | Seniors and classmates, individually, with written consent |
| **Approval** | Individual consent only |

**Why this module needs it.** M01 converts a resume into structured, defensible claims with character-level offsets back into the source document, so that clicking a claim highlights the exact bullet it came from. That offset mapping is the module's entire trust proposition, and it breaks on real-world formatting — two-column layouts, tables, Canva exports, scanned pages — in ways that clean sample resumes never reveal. Section segmentation accuracy on genuine Indian campus resumes will never reach 100%, which is why the design includes a user confirmation screen; but we must know *where* it fails in order to know what the confirmation screen has to catch.

**Acceptance criterion at risk:** AC-1.3 — section segmentation F1 ≥ 0.90, measured on the golden set and run as a continuous integration check. Without the golden set this criterion cannot be computed at all, and a regression in the parser would go undetected.

**Note on sourcing.** We are aware the placement cell may hold student resumes on file. **We would specifically prefer not to receive these.** Those documents were collected for placement purposes, and using them to test a parser is a different purpose to which no student has agreed. We will collect them directly from students with written consent and a withdrawal option.

---

### M02 — JD Parser and Coverage Planner

| | |
|---|---|
| **Required** | ~60 real campus job descriptions; 25 hand-annotated into a golden set |
| **Format** | Original PDFs, documents, or pasted text — as received from recruiters |
| **Source** | Placement Cell |
| **Approval** | Permission only |

**Why this module needs it.** M02 turns a job description into a weighted requirement set and allocates the interview's question budget across those requirements. Recruiter-authored JDs have characteristic structure — implicit requirements, boilerplate, inconsistent seniority language — that synthetic or web-sourced descriptions do not reproduce. More importantly, the module's central claim is that the plan must differ between two students with different skill profiles reading the *same* JD; if it does not, the planner is a fixed template and the module has no reason to exist. Testing that requires real JDs with realistic requirement density.

**Acceptance criterion at risk:** AC-2.3 — requirement extraction F1 ≥ 0.85 on the golden set. Additionally, every one of the 60 real JDs must yield at least five extracted requirements and a feasible coverage plan.

**Timing.** This is needed early. The coverage planner cannot be meaningfully tested before these arrive.

---

### M03 — GitHub Analyzer and Authorship Forensics

| | |
|---|---|
| **Required** | ~30 student project repositories, spanning genuine projects, tutorial clones, group projects, notebook-only work, forks, and squashed histories. For ~10, the student's own account of how much they wrote |
| **Format** | Repository URL plus written consent |
| **Source** | Seniors, individually |
| **Approval** | Individual consent only |

**Why this module needs it.** M03 estimates how much of a linked repository the student actually authored, and extracts the engineering decisions embedded in the code into questions only the real author can answer. Validating an authorship estimate requires cases where the true answer is known — which means asking the student directly. The spread matters more than the count: the module exists to distinguish a real project from a tutorial clone, so a set of thirty clean solo projects would test nothing.

**What fails without it.** The contribution estimate would ship unvalidated. Given that this module makes an inference about a student's honesty, shipping it without ground-truth validation would be indefensible.

---

### M04 — Candidate Skill Graph and Memory Core

| | |
|---|---|
| **Required** | (a) Approximately six hours of subject-faculty time to review the concept prerequisite graph, edge by edge. (b) Current official syllabi for DSA, OS, DBMS, CN, OOP and the AI/ML electives |
| **Format** | Sign-off on the ontology file; syllabus PDFs |
| **Source** | Subject faculty; Department office |
| **Approval** | Departmental — no consent or ethics clearance required |

**Why this module needs it.** M04 maintains a 120-concept graph with directed prerequisite edges, and every mastery estimate, bottleneck diagnosis and study plan in the platform is produced by walking those edges. If an edge points the wrong way, the bottleneck query silently inverts — the system confidently recommends the wrong topic, and nothing in the output looks abnormal. This is not a class of error that testing catches; it requires a subject expert to read the ordering and say whether it is right.

The ontology was built from our own institution's syllabi, public company topic tags, and the communication constructs in our feature list. It was deliberately **not** generated by asking a language model for 120 concepts, because that produces a plausible list with wrong prerequisites and inconsistent granularity, and every downstream number inherits the error.

**Acceptance criterion at risk:** AC-4.9 gates Phase-1 exit on this faculty review. The file currently carries `reviewed: false`, and the API reports it as a draft rather than implying an authority it does not have. **This is the cheapest unblocking action available to the project and it is currently stalled.**

---

### M05 — Question Intelligence

| | |
|---|---|
| **Required** | Item response data from pilot sessions; real interview questions from post-drive reports; company topic associations |
| **Format** | Accrues from platform use; questions arrive via M15 |
| **Source** | Pilot cohort; Placement Cell archive; student submissions |
| **Approval** | Ethics clearance (pilot); permission (archive) |

**Why this module needs it.** M05 calibrates item difficulty from real response data using Item Response Theory, then selects each next question adaptively to maximise information gained. Item parameters cannot be authored — they are estimated from how real candidates actually perform, and an uncalibrated bank makes adaptive selection arithmetic that operates on fictional numbers.

Separately, roughly 15% of the question bank is intended to come from questions students actually report being asked in real drives. This is the highest-realism source available to us and it cannot be synthesised.

**A point of honesty regarding volume.** Our stated target is 8,000 item responses. Spread across a bank of over a thousand items this yields fewer than seven responses per item, which calibrates nothing. Our revised plan is to designate approximately 60 *anchor* items routed into every session regardless of adaptive selection, calibrate those properly, and report the remainder as operating on authored priors. We mention this because it changes the pilot design: it requires **more sessions per student rather than more students**, which is also what makes any longitudinal claim possible.

**Acceptance criteria at risk:** AC-5.4 and AC-5.5 (adaptive efficiency and ability recovery) currently pass in simulation across nine mis-specified worlds. The live half of that claim requires real responses.

---

### M06 — Mock Interview Engine

| | |
|---|---|
| **Required** | Observed round structure and sequence from past drives |
| **Format** | Derived from the M15 archive — no separate request |
| **Source** | Placement Cell archive |
| **Approval** | Covered by the M15 request |

**Why this module needs it.** M06 plans and runs a multi-round interview. The round sequence, time budget and difficulty band are configured from what a given company actually does — four rounds versus two, whether there is a machine-coding round, whether HR precedes or follows the technical rounds. Without observed structure the module falls back to a generic template, which reproduces the exact failure it exists to avoid: a mock interview that feels nothing like the real drive the student is preparing for.

**No separate data request.** This module consumes the archive requested for M15.

---

### M07 — Live Coding Surface and Auto-Judge

| | |
|---|---|
| **Required** | Human complexity labels on approximately 60 problems, from someone qualified to assign them |
| **Format** | Expert labels on our authored problem set |
| **Source** | Faculty or teaching assistants |
| **Approval** | Departmental |

**Why this module needs it.** M07 classifies the time complexity of a submitted solution both empirically (by timing against generated inputs) and structurally (by reading the AST). Both estimates must be validated against a human judgement of the true complexity, because the two methods disagree in interesting cases — a solution that is O(n log n) in theory but memory-bound in practice, or a recursive solution whose AST shape misleads the static analyser.

**Acceptance criterion at risk:** AC-7.5 — complexity classification agreement with human label ≥ 0.80 on a 60-problem set.

**Note.** The coding problems themselves, their hidden test suites and reference solutions are ours to author (~225 hours). Only the validation labels require external expertise.

---

### M08 — System Design Canvas

| | |
|---|---|
| **Required** | ~25 photographs of hand-drawn system design diagrams, with the correct structure transcribed by us as ground truth |
| **Format** | Photographs; one whiteboard session |
| **Source** | Classmates — approximately one afternoon |
| **Approval** | Individual consent; minimal |

**Why this module needs it.** The canvas produces an exact typed graph rather than an image, which is what allows deterministic trade-off probing. A photo-upload path lets a student photograph a diagram drawn on paper or a whiteboard and have vision produce the same graph. Validating that path requires real photographs with real handwriting, real lighting and real camera angles — a set of neat photographs of neat diagrams would measure nothing useful.

**Design constraint this validates.** Confirmation by the student is always required regardless of extraction confidence, so the risk here is user friction rather than incorrect scoring. The photographs tell us how much friction.

---

### M09 — ML / Research Viva

| | |
|---|---|
| **Required** | Student ML project repositories and accompanying reports |
| **Format** | Covered by the M03 repository request; ML projects specifically |
| **Source** | Seniors, individually |
| **Approval** | Individual consent |

**Why this module needs it.** M09 interrogates the student's own machine learning project the way a thesis examiner would — justify the baseline, defend the data split, explain the hyperparameter, state what would falsify the claim. The module's central detectors look for specific methodological faults: a random split on grouped data, preprocessing fitted before splitting, a missing evaluation script, an unreported seed. These detectors must be tested against real student projects, because real student projects contain these faults at a rate that constructed examples cannot represent honestly.

**Scope.** Phase 2 covers computer vision, tabular and NLP-classification projects, which together account for roughly 85% of campus projects.

---

### M10 — Aptitude and Online-Assessment Engine

| | |
|---|---|
| **Required** | Sectional cutoffs and aptitude round structure, per company |
| **Format** | Part of the eligibility and rounds fields in the M15 archive |
| **Source** | Placement Cell |
| **Approval** | Covered by the M15 request |

**Why this module needs it.** The aptitude round is the actual elimination point in Indian campus placement, and it is a pattern problem more than a knowledge problem — sectional cutoffs, negative marking, one-way navigation, a hard clock. Reproducing those patterns faithfully requires knowing what they actually are for each company, and cutoff values are precisely the fact students most often get wrong from informal sources.

Additionally, when fewer than 100 students have attempted a section, we present a percentile against a synthetic reference distribution rather than a cohort — and that reference distribution is fitted from reported cutoffs and typical pass rates. It is labelled as synthetic wherever shown.

**No separate data request.** The question templates themselves are ours to author (~214 hours), generating verified-unique instances so the bank cannot leak.

---

### M11 — Voice and Conversation Engine

| | |
|---|---|
| **Required** | ~2,000 utterance endings labelled complete/incomplete, plus 200 held out for evaluation |
| **Format** | Audio segments from our own pilot sessions, labelled by us |
| **Source** | Pilot cohort recordings |
| **Approval** | Ethics clearance + media consent |

**Why this module needs it.** The module must decide, within milliseconds, whether a student has finished speaking or merely paused. This runs on the hot path of a live conversation, where the difference between 15 ms and 400 ms determines whether the interaction feels like an interview or a chatbot. It therefore cannot use a language model call and must be a small classifier over part-of-speech tags and a final-token lexicon — which means it needs its own labelled data, and that data must be our own students' speech patterns.

**Acceptance criteria at risk:** premature-cut rate below 3%, over-wait rate below 10%.

**Cost note.** Much of this arrives at zero marginal cost once the interface includes a single-tap "it misheard me" control, which flags the turn and produces a labelled failure case automatically.

---

### M12 — Multimodal Analysis Suite

| | |
|---|---|
| **Required** | ~300 recorded sessions with aligned audio, extracted visual features and transcript; human ratings of delivery on the same constructs; ~4 hours of filler-labelled Indian-English speech; ~200 answers labelled for STAR structure |
| **Format** | Session recordings under consent; rating tables |
| **Source** | Pilot cohort; rater pool |
| **Approval** | Ethics clearance + explicit media consent |

**Why this module needs it.** This module measures four channels of delivery — language and structure, voice and prosody, disfluency, and visual behaviour. Every one of the 24 signals it produces must carry a documented validity record before it is permitted to contribute to a score; unvalidated signals are restricted to coaching feedback only, and this is enforced in code. Establishing convergent validity means correlating each machine-extracted signal against a human rating of the same construct, which requires human ratings collected on the same sessions.

**On the filler-detection corpus specifically.** Publicly available disfluency datasets are American English. A filler detector calibrated on the wrong accent and the wrong filler distribution would systematically penalise the students it exists to help — which makes this a fairness requirement, not merely an accuracy one.

**Efficiency note.** These ratings should be collected in the *same* session as the M13 rubric ratings. Running them as two separate studies doubles the cost and destroys the alignment between content and delivery scores that the analysis depends on.

**What this module does not do.** It does not infer emotion, personality, honesty or hireability. It measures observable behaviour and states exactly what was measured. Video defaults to feature extraction with no frame storage; retaining full video requires separate explicit consent.

---

### M13 — Evaluation Engine *(the project's headline research claim)*

| | |
|---|---|
| **Required** | (a) 400 answers scored independently by 3 raters each, extending to 800. (b) A pool of 5–6 student or TA raters, credited or paid. (c) Subject-faculty review of the scoring anchors |
| **Format** | Rated answers with evidence spans and adjudication records |
| **Source** | Pilot cohort (answers); recruited raters; subject faculty |
| **Approval** | Ethics clearance; departmental decision on rater credit |

**Why this module needs it.** M13 produces rubric-anchored scores in which every dimension must cite a verbatim span of the student's own answer or be rejected. The research claim is that this structure, combined with a blind evaluator ensemble and calibration, moves machine–human agreement from unusable to comparable with a second human rater. That claim is meaningless without human ratings to compare against.

Critically, **the platform will not display a numeric score for any dimension whose calibration has not passed its agreement gate** — students see qualitative feedback instead. This is a deliberate design decision, and it means the absence of this dataset does not produce a wrong number; it produces no number. The system is honest without the data, but it is not complete.

**Acceptance criteria at risk:** quadratic weighted kappa ≥ 0.65 against the human mean; Krippendorff's alpha ≥ 0.7 among raters as a precondition for proceeding at all.

**On the rater pool — a specific request.** We ask for **5 to 6 raters rather than 3**. Scoring 400 answers three times over, at roughly eight minutes per answer, is approximately 160 rater-hours. Three students cannot absorb that alongside coursework, and an under-resourced rater pool is the most common way a calibration study quietly fails. We would be grateful for guidance on whether this can be credited as coursework, offered as a paid assistantship, or arranged some other way. Raters would be named in the acknowledgements of any resulting publication.

**On faculty review of the anchors.** Each rubric level is described by observable behaviour rather than a quality adjective. Our test is: if a reader cannot decide between two levels by pointing at something the candidate actually said, the anchor is badly written. Faculty who have examined vivas are the right people to catch this, at roughly two hours per rubric.

---

### M14 — Group Discussion Arena

| | |
|---|---|
| **Required** | ~40 recorded group discussions with participant rankings from at least two human moderators |
| **Format** | Transcripts with speaker turns; moderator ranking sheets |
| **Source** | Student volunteers; faculty or trained moderators |
| **Approval** | Ethics clearance + consent |

**Why this module needs it.** The module's claim is that a contribution metric combining idea novelty, reference uptake and floor dynamics ranks participants closer to human moderators than speaking time does. Establishing that requires human moderator rankings as the reference, and both baselines — speaking time and a dominance index — must be computed on the same discussions in order for the comparison to be meaningful.

**Priority.** This supports a stretch claim and is appropriately scheduled late. It is listed here for completeness rather than as a near-term request.

---

### M15 — Company Guider *(the largest single request)*

| | |
|---|---|
| **Required** | (a) Historical drive records. (b) List of recruiting companies. (c) Eligibility criteria and cutoffs. (d) Pre-placement talk materials, if available. (e) The cell's endorsement of a post-drive reporting form. (f) A one-time message to recent graduates |
| **Format** | **A single CSV** with the header: `company, drive_date, campus, rounds, eligibility, package_lpa, questions` — where `rounds` and `questions` hold multiple values separated by a pipe character |
| **Source** | Placement Cell |
| **Approval** | Permission only — **no student-level data, no MoU required** |

**Why this module needs it.** Three days before a drive, a student wants to know what a company actually asks, how many rounds there are, what the cutoff is, and whether they are prepared. At present that information comes from a forwarded message and a senior who half-remembers. This module assembles the reliable version, under one rule: **if we cannot show where a fact came from, we do not show the fact.** Every rendered fact carries its source, the date it was retrieved, and how many independent sources corroborate it.

Official company sources — which we have already curated for 66 companies — fill the "what the company does" half of a company page on day one. **The placement cell's archive is the only thing that can fill the other half:** what actually happens in the room. That half is the reason a student opens the page.

**On why this is an easy approval.** No student names, roll numbers, marks or outcomes are required. An archive row is treated as an administrative record of what happened, deliberately distinct from a student's personal account of it, and is never recorded as a student submission. Company names we do not recognise are skipped and reported, never invented — so a file with inconsistent naming is safe to submit as-is. **We are glad to do all formatting work and return a cleaned copy for the cell's own records.**

**On the reporting form.** The corpus becomes self-sustaining once students log their own drives: seniors record what happened, juniors practise on real material. The form is deliberately under three minutes and anonymous by default. What we ask of the cell is not data but a single line in whatever follow-up message already goes out after a drive. A standalone collection campaign achieves roughly 4% completion and never bootstraps; the same request made as part of the cell's normal routine is the difference between a corpus that grows and one that does not.

**Time sensitivity.** Every drive that passes without this form running is data that is permanently lost.

---

### M16 — Counselor, Study Plan and Readiness Forecast

| | |
|---|---|
| **Required** | Nothing external |
| **Source** | — |

**Why nothing is needed.** This module's core correctness test uses fifteen *synthetic* student histories with deliberately constructed ground-truth problems — a purely articulation-limited student, a purely composure-limited student, a plateaued student, a coverage-gap student. Synthetic data is not a compromise here; it is the correct choice, because in real student histories nobody knows the true underlying cause, and the specific failure this test catches is the tendency for every difficulty to be misread as a knowledge gap.

The module does consume target-company expectations from M15, but through the request already made there.

---

### M17 — Communication Coach

| | |
|---|---|
| **Required** | ~30 answers from speakers of five different first languages, matched for content quality |
| **Format** | Audio with transcript, first-language label, and an independent content rating |
| **Source** | Student volunteers across language backgrounds |
| **Approval** | Ethics clearance + consent |

**Why this module needs it.** M17 coaches structure and intelligibility, and **never accent**. On a multilingual campus, that distinction is the module's entire ethical position — and at present it is an assertion rather than a verified property.

This corpus makes it checkable. Because the answers are matched for content quality across language groups, any systematic difference in the coaching produced must be attributable to delivery rather than to what was said. The gate asserts three things: no accent-related coaching item is ever generated; the distribution of coaching items does not differ significantly across first-language groups; and no pronunciation-related item appears unless genuine intelligibility criteria are met.

This is treated as a hard release gate rather than a desirable property.

---

### M18 — Integrity and Anti-Impersonation

| | |
|---|---|
| **Required** | Nothing external |
| **Source** | — |

**Why nothing is needed.** The module's primary integrity signal is behavioural: an answer that was not genuinely understood is fluent at the first level of questioning and collapses at the second. That signal is generated by the probing already happening in the interview, not by collected data.

We wish to record explicitly that **in practice mode this module collects nothing at all** — no keystroke timing, no camera requirement, no stored signals. This is enforced at the collection layer: the collectors are not instantiated, so there is no data that could be misused. Collecting behavioural telemetry from a student practising alone is both unnecessary and inappropriate, and the acceptance criterion for this is zero.

Nothing in this module automatically fails a student. Signals route a response to a deeper follow-up question or to human review, and every flag is evidence-linked and open to appeal.

---

### M19 — Reports, Evidence Ledger and Dashboards

| | |
|---|---|
| **Required** | (a) Outcome records for consenting pilot participants. (b) Prior batch placement statistics. (c) A pseudonym mechanism held by the cell |
| **Format** | (a) `pseudonym_id, company, drive_date, stage_reached, result` — joined on identifiers **we supply**. (b) Three aggregate figures in an email |
| **Source** | Placement Cell |
| **Approval** | (a) Signed MoU + consent + ethics clearance. (b) Nothing |

**Why this module needs it.** This is the only evidence that the platform's readiness assessment corresponds to anything real. Every feature in this project can be reproduced by a competitor; what cannot be reproduced without institutional cooperation is a demonstration that our readiness score predicts what actually happened at a real drive. It is the smallest dataset in the project and the most valuable.

**Acceptance criterion at risk:** readiness score correlates with real outcomes at ρ ≥ 0.4.

**On the linkage.** We supply pseudonymous identifiers; the cell performs the join on their side; names never leave the placement office and we never hold the mapping. We would ask that this arrangement be written into the agreement explicitly.

**On the prior-batch statistics — a small request, easily forgotten.** We ask for the previous batch's placement rate, mean package, median package and offers per student. These are aggregate figures, usually already published. We request them **now rather than at the end of the year**, because they are the baseline against which any improvement claim is measured, and a before-and-after comparison collected only after the fact has no "before". This is a single email and it is the item most commonly overlooked until it is too late to obtain cleanly.

**What we propose the placement cell receives in return.** A cohort readiness view: batch preparedness ahead of a specific drive, a heat map of what the batch is collectively weak at — which doubles as curriculum feedback for the department — and a shortlist of students who would most benefit from a session that week, ordered by actionability rather than by score and framed as support. Every access to an individual student's record is logged with a stated reason and is visible to that student, which protects the cell as much as it protects the student.

---

## 4. Approvals required

| # | Approval | Blocks | Requested from |
|---|---|---|---|
| 1 | Guidance on the ethics committee's application format, meeting schedule and turnaround | Ten datasets across M11, M12, M13, M14, M17, M19 | Ethics Committee / Dr. Geetha M |
| 2 | Ethics clearance for human-subject collection and anonymised dataset release | As above | Institutional Ethics Committee |
| 3 | Review of our consent language before it is shown to any student | Any future dataset release | Ethics Committee / institutional legal |
| 4 | Data-sharing agreement with the Placement Cell | M19 outcome labels only | Placement Cell + HoD |
| 5 | Decision on crediting or funding the rater pool | M13, M12 | Department |
| 6 | Faculty time: ontology review (~6 h) and rubric anchor review (~2 h each) | M04 Phase-1 exit gate; M13 | Subject faculty |
| 7 | Storage for consented recordings, with encryption at rest, access logging and a working deletion path | M11, M12 | Department / IT |

**We would be grateful if item 1 could be treated as the first priority.** It requires only a short conversation, and it determines the schedule for everything else. If the committee meets infrequently, we need to know that now rather than in six months.

---

## 5. Modules requiring no external data

Stated for completeness, so the scope of this request is visible against the scope of what is not being asked:

| Module | Why nothing is required |
|---|---|
| M04 (data) | The concept ontology is authored; only faculty *review* time is requested |
| M05 (bank) | ~1,200 questions are ours to author (~180 hours) |
| M06 | Consumes M15's archive; no separate request |
| M07 (problems) | Problems, test suites and reference solutions are ours to author (~225 hours) |
| M08 (rules) | ~35 design evaluation rules are ours to author |
| M09 (detectors) | Anti-pattern detectors are ours to author |
| M10 (items) | ~285 question generators are ours to author (~214 hours) |
| M13 (rubrics) | Six scoring rubrics are ours to author (~40 hours) |
| M14 (topics) | 120 discussion topics are ours to author |
| M16 | Uses synthetic histories by design — see above |
| M18 | Collects nothing in practice mode, by design |

---

## 6. Data protection commitments

We commit to the following irrespective of what is approved:

1. **We do not request or accept student names, roll numbers, or academic marks.** Where individual linkage is unavoidable (M19 only), it is performed on pseudonyms we supply, and the mapping remains with the placement cell.
2. **Consent is itemised by purpose** — practice, institutional reporting, research use, media retention — and never obtained as a single blanket agreement. Research use requires research consent specifically; institutional reporting does not imply permission to publish.
3. **Consent is versioned and revocable.** Withdrawal triggers deletion within 30 days and exclusion from any future dataset build, which requires the build process to read live consent records rather than a static export.
4. **Video defaults to feature extraction with no frame storage.** Retaining recordings requires separate explicit consent.
5. **Personal information is removed before any release** — names, roll numbers and institution references in both text and speech — with voice de-identification that preserves the measured characteristics, and manual review of a sample before any data leaves the institution.
6. **We will not accept data collected for another purpose**, including resumes held on file by the placement cell.
7. **Publication of any dataset is a separate permission**, sought in writing at that time, and not implied by any approval granted now.

These are consistent with the Digital Personal Data Protection Act, 2023, and are already reflected in the system design rather than being commitments made only for this document.

---

## 7. What we would like to request first

Should it be helpful to prioritise, four items are worth more than the rest combined, and none of them requires a committee:

1. **Guidance on the ethics committee process** — when it meets and what it expects. Five minutes, and it sets the schedule for ten datasets.
2. **An introduction to the Placement Officer**, to request drive-level records only. We would come with the cohort dashboard rather than only with a request.
3. **Six hours of one subject faculty member's time** on the concept prerequisite graph. This unblocks a Phase-1 exit criterion that is currently stalled.
4. **The previous batch's placement statistics**, in writing, now.

We would be glad to present the current working system at your convenience, so that these requests can be evaluated against something running rather than described.

Respectfully submitted,

**Ansh Bajpai**
B.Tech CSE (AI), Final Year
