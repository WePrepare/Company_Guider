# 08 — Comparison with Existing Methods

**Quarter 1 of 4 · Mid-Evaluation S7**

> **Scope note.** This section is a *positioning* analysis, supported by the literature
> and by a feature-level audit of ten commercial systems. **No head-to-head benchmark
> has been run against any competing system**, because the benchmark that would make
> such a comparison meaningful (`IIB-Bench`) does not yet have data. That is Q3–Q4
> work. Everything below is qualitative except where it references
> [07_Results](../07_Results/).

---

## 1. The core finding

The market is a **pile of point solutions**. Reviewers literally tell candidates to use
several tools at once — Yoodli to fix delivery, Final Round or Pramp for content. **No
existing system owns the connected loop**: intake → adaptive interview → trusted
evaluation → longitudinal coaching → outcomes.

That gap is the entire opening, and it is why the contribution is stated as connective
tissue rather than as any single feature. Every individual feature in this platform is
clonable; the shared learner model that every agent reads before acting and writes
evidence-linked observations back to is not, because it only has value once several
agents exist.

---

## 2. Competitor analysis

| Competitor | Category | Strong at — **adapt this** | Weak / missing — **the opening** |
|---|---|---|---|
| **Google Interview Warmup** | Free AI warm-up | Frictionless zero-commitment funnel; transcript + talking-point insights | No follow-ups, tiny bank, no scoring, no company calibration → we add adaptive probing + calibrated scoring |
| **Final Round AI / Verve / LockedIn** | AI mock + live "copilot" | Polished UX, resume/JD-tailored answers, real-time analytics | The live copilot **is cheating**; generic content; no trust story → we go integrity-first and practice-only, the thing colleges and recruiters can trust |
| **Yoodli** | Delivery coach | Best-in-class delivery analytics — filler words, pace, structure, conciseness | Delivery only, no technical correctness → we **fuse delivery + content** in one view; no one does this |
| **Pramp / interviewing.io** | Peer / real-engineer mock | Genuine conversational realism, unexpected follow-ups, anonymity | Scheduling friction, peer-quality variance, no longitudinal profile, US-priced → AI availability + a persistent skill graph |
| **LeetCode / CodeSignal / HackerRank** | Coding bank / OA | Huge company-tagged bank, real OA experience, contests | No behavioural, no interview simulation, no personalisation, no voice → we wrap the bank in a real interview plus a report |
| **InterviewBit / Scaler** | India coding prep | Free real-time peer mock; collaborative editor + audio; structured curriculum | Scaler is ₹2.5 L and course-shaped; no calibrated AI evaluation, no JD grounding |
| **PrepInsta / GeeksforGeeks** | India placement prep | Company-specific OA pattern libraries; interview-experience corpus | Static content, no adaptive simulation, no scoring → interactive, scored, personalised |
| **Big Interview / Exponent** | Curriculum + video | Structured learning paths; PM/behavioural depth | Dated, generic, expensive, not adaptive → path generated from *measured* gaps |
| **HireVue / Talview / Mercor** | Recruiter-side AI | Scale, standardisation, ATS integration | Low candidate-side value; **dropped facial analysis over bias** — the cautionary tale we design against |
| **Eklavvya & college-assessment tools** | College/placement AI | Proctoring + assessment workflows for institutions | Assessment-centric, no outcome loop, no calibrated coaching |

---

## 3. Method-level comparison — where this project differs technically

This is the comparison that matters for the research contribution, as opposed to the
product positioning.

### 3.1 Scoring method

| Approach | Who uses it | Failure mode | This project |
|---|---|---|---|
| **LLM-as-judge prompt** — send answer, take the number back | Most AI interview tools; the default in the literature | Inconsistent across runs; rewards fluency and length; cannot explain itself; no calibration to human judgement | **Rejected.** Rubric-as-schema, mandatory verbatim evidence span, blind evaluator ensemble, adjudication on disagreement, isotonic calibration against 3-rater human consensus |
| **Fixed rubric checklist** | Institutional assessment tools | Rigid; cannot handle a valid alternative approach | Anchors describe **observable behaviour**, and the reference answer is explicitly *a* good answer, not *the* answer |
| **Test-case execution only** | LeetCode-family | Says nothing about reasoning, communication, or approach | Used for the coding path *and combined with* the reasoning rubric |

**The structural difference:** in the standard approach, a model that fabricates a
justification produces a score anyway. Here, the evidence span is re-verified against
the source text by offset and checksum, and a dimension that cannot cite evidence is
**rejected rather than reported**. Confabulation is made impossible by the type, not
discouraged by the prompt.

### 3.2 Question selection

| Approach | Who uses it | Limitation | This project |
|---|---|---|---|
| **Static question bank** | Google Warmup, most banks | Same questions regardless of ability; no measurement | — |
| **Difficulty tiers** (easy/medium/hard) | LeetCode-family, most adaptive claims | "Adaptive" means moving between three buckets; difficulty is *assumed*, not measured | — |
| **IRT / CAT** | Standardised testing (GRE, GMAT); rare in interview prep | Needs a calibrated bank | **Adopted**: 2PL/3PL/GRM, selection by maximum Fisher information with content balancing, exposure control and freshness, over a **prerequisite concept graph** |

The concept-graph traversal is the part that is genuinely novel relative to standard
CAT: classical CAT selects to maximise information about a single latent trait, whereas
this selects across a prerequisite structure so that a failure can be walked back to
the concept that actually caused it.

**Measured advantage (simulation):** equal precision in **0.58×** the items of a fixed
form in the worst mis-specified world, with ability recovery **r ≥ 0.943** throughout.
See [07_Results](../07_Results/).

### 3.3 Learner modelling

| Approach | Limitation | This project |
|---|---|---|
| Per-tool history | Each tool knows only its own sessions; the market's central failure | One shared skill graph; every module reads before acting and writes evidence-linked observations after |
| Score averages | No uncertainty; a single lucky answer looks like mastery | Uncertainty-aware posterior — theta **and** SE, with the five-state contract |
| Streak / XP gamification | Measures activity, not knowledge | Decay that **widens the error bar and never lowers the estimate** — a student must never appear to get worse by doing nothing |
| Implicit zero for untested topics | Renders "no evidence" as "bad" | `mastery_p` is `None` when there is nothing to claim, **never 0.0** — enforced in the type |

### 3.4 Company intelligence

| Approach | Failure mode | This project |
|---|---|---|
| Open web scraping | Stale or fabricated facts, which are worse than no facts | **Allowlisted crawl only** — 66 hand-curated domains, no open-ended crawl in V1 |
| Aggregated blog content | No provenance, no freshness signal | Every rendered fact carries source, retrieval date and corroboration count |
| Single-source claims shown as fact | A company confirming its own marketing | `confirmed` requires **two independent sources or a verified post-drive submission**; independence is per *publisher*, not per page; a `company_stated` claim can never reach `confirmed` at all |

### 3.5 Visual and behavioural analysis — the deliberate divergence

**HireVue dropped facial analysis over bias concerns.** That is treated here as a
cautionary tale to design against rather than a reason to avoid the modality entirely.
The divergence is specific:

- Visual signals are **operationally defined** (eye-gaze direction, head stability,
  posture) rather than inferred affect.
- They are **reported as a separate delivery dimension** and never contribute to the
  technical-correctness score.
- The system **does not infer emotion, personality or hireability**.
- Each signal must carry a validity number or ship flagged coaching-only.
- A missing camera produces **"not measured"**, never a zero.

---

## 4. Literature positioning

Five papers currently anchor the review, each mapping to a specific design decision.

| Source | Bearing on this work |
|---|---|
| **LLM-as-a-Judge** | The baseline method this project argues against. Documents position bias, verbosity bias and self-preference — verbosity bias is measured directly here as `length_bias_beta`, with a 0.15 display gate |
| **Mitigating Bias in AI-Driven Recruitment** | Grounds the fairness metric set: statistical parity difference, equalised-odds gap, disparate-impact ratio, and the counterfactual-swap design for Claim 3 |
| **Out of One, Many: Using Language Models to Simulate Human Samples** | Bears on the GD Arena's AI participants — what LLM-simulated personas can and cannot stand in for, and why simulated raters cannot replace the human calibration set |
| **Computer Law & Security Review** (International Journal) | Regulatory framing for automated assessment; supports the DPDP-aligned consent design — itemised per purpose, versioned, revocable |
| **Recursive Summarization** | Technique reference for the longitudinal memory tiers — compressing session history without losing the evidence link |

**Gap in the review, stated honestly:** the current set is thin on the IRT/CAT
education-measurement literature, which is the theoretical base for Claim 2 and the
strongest Q1 result. Expanding it is a Q2 task.

---

## 5. What the comparison cannot yet claim

| Claim that would need a benchmark | Status |
|---|---|
| "Our scores agree with humans better than an LLM-judge baseline" | **Cannot claim.** No human ratings collected. The ablation configs exist and are keyed, so the experiment is runnable the moment D1 exists |
| "Students improve more using this than using tool X" | **Cannot claim.** Needs the pilot cohort and outcome capture (Q3–Q4) |
| "Our CAT beats a real fixed-form test on real students" | **Cannot claim.** Simulation only; the live half needs the 1,200-item bank |
| "Our company facts are more accurate than aggregator Y" | **Cannot claim.** No accuracy audit run |

The honest summary: **the differentiation is currently architectural and measured
in simulation, not empirical against competitors.** The mechanisms that would let a
competitor be compared fairly — a shared benchmark with multi-rater labels and
published item parameters — are themselves a planned contribution of this project
(`IIB-Bench`, `mnemos-eval`), which is why the comparison lands in Q4 rather than now.

---

## 6. The defensibility argument

Stated as the project states it: every individual feature is clonable. The defensible
part is the **connective tissue** — twelve deliberate connectors that make features
compound rather than sit side by side. The four scheduled for Q1–Q2:

| # | Connector | Status |
|---|---|---|
| **C1** | Unified Candidate Skill Graph — one profile every module reads and writes | **Built (M04)** |
| **C3** | Evidence Ledger — every score links to the exact span that earned it, and the report, counselor and dashboard cite the *same* evidence | **Built (M13 + `ai_core.evidence`)** |
| **C2** | JD as universal config — one paste configures rounds, difficulty and readiness target | Q2 — M02 exists and parses a paste into concept-mapped requirements plus a per-requirement gap; the *config* half (role archetype, question budget, round mix) is not built, so nothing is configured by it yet |
| **C4** | Single readiness score, drill-downable, that students, colleges and recruiters all read | Q2 |

C1 and C3 were the two scheduled for Q1, and both shipped. **That is the strongest
structural claim this quarter supports:** the spine that makes the rest compound
exists and is tested, even though the data that will validate its outputs does not.
