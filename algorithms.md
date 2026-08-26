# Algorithms — Module by Module

**Project:** AI Interviewer (MNEMOS) — an adaptive, evidence-grounded interview preparation platform
**Purpose of this document:** one place that states, per module, *what is actually computed and how* — the named method, its parameters, its inputs and outputs, and what would falsify it.

This is the answer to the only question that matters in a design review: **"where is the algorithm, and why is it not just a prompt?"**

---

## How to read this document

Every step in every pipeline carries one of three tags:

| Tag | Meaning |
|---|---|
| **[D]** | **Deterministic.** Rules, arithmetic, parsing, graph walks. Same input → same output, always. Testable by assertion. |
| **[S]** | **Statistical / learned.** A fitted model: IRT, BKT, LightGBM, a classifier, a curve fit. Has parameters, an estimation procedure, and a validation protocol. |
| **[M]** | **Model call (LLM/VLM).** Used where judgement is genuinely required — and always **bounded**: structured output, a schema, a verification gate, or a downstream check that can reject it. |

**The load-bearing rule of the whole platform:** an **[M]** step never produces a number that is displayed without a **[D]** or **[S]** step being able to reject it. Scores come from rubrics, evidence spans are verified against the source artifact character-by-character, and diagnoses are computed before they are phrased. The model writes the *sentence*; the algorithm decides the *fact*.

**Notation.** θ = ability on the logit scale, SE = its standard error, `b` = item difficulty, `a` = discrimination, `c` = guessing. All logits unless stated.

---

## 0. The platform-level algorithmic spine

Before the modules, the four decisions everything else inherits.

### 0.1 Control layer — supervised state machine, not agent chatter

Three architectures were considered and two rejected:

| Option | Verdict |
|---|---|
| Single mega-prompt | **Rejected.** No separation of concerns; the interviewer's reasoning leaks into scoring (leniency bias); impossible to ablate. |
| Free-form agent round-table (AutoGen-style) | **Rejected as the control layer.** Unbounded turns → unbounded cost and latency; non-deterministic traces → unreproducible research. Retained *only inside* the GD panel (M14), where the conversation *is* the product and is externally scheduled. |
| **Supervised state machine with typed agent nodes** | **Chosen.** Deterministic control flow, typed I/O, per-node model tier + budget + timeout, replayable, and **per-agent ablation is a config flag**. |

Implemented as **LangGraph** (state machine, checkpointing, interrupts) with **Pydantic** models as the edge contracts, behind an internal `orchestration` package so the framework is swappable.

**An agent must justify its existence** by having at least one of: (a) a distinct model tier, (b) a distinct tool set, or (c) a **hard information boundary**. The blind Evaluator (M13) is a separate agent for reason (c) — it genuinely does not receive the Interviewer's reasoning, and that boundary is the anti-leniency mechanism.

**Ablation hooks** (`agents.evaluator.ensemble_n=1`, `agents.probe_strategist.enabled=false`) are what turn *"what does the multi-agent design buy us?"* from an opinion into an experiment.

### 0.2 State — one blackboard, checkpointed

A single `SessionState` (spec, plan, profile snapshot, rounds, append-only transcript, coverage ledger, probe-ladder state), checkpointed after every node. Agents read **projections** of it, never the whole thing — and the projections are typed functions with CI tests asserting what they cannot reach (§M13.2).

### 0.3 The write path — one door into memory

Every module writes evidence to M04 through **one** function, `record()`, with a content-hash idempotency key (`uuid5`). There is no `UPDATE … SET theta = …` anywhere else in the platform, enforced by a CI grep **and** a runtime guard on the ORM session. This is what makes the longitudinal record trustworthy across nineteen modules.

### 0.4 The two fairness invariants

1. **A missing input is never a low score.** No camera, no mic, no GitHub → the *scope* of assessment narrows, the *score* does not. The report says "not measured", never `0`.
2. **Every displayed number cites verbatim evidence**, verified against the immutable artifact, or it is not displayed.

---

# Part I — Context Building (M01–M03)

---

## M01 — Resume Ingestion & Claim Extraction

**Role.** Convert a resume into structured, *defensible* claims with character-level offsets back into the source document — so clicking a claim highlights the exact bullet it came from. Not a keyword list, not an ATS score.

### Pipeline

| # | Stage | Method | Tag |
|---|---|---|---|
| 1 | Intake | PDF/DOCX → text layer + layout boxes | D |
| 2 | Layout & reading order | Column detection, block ordering | D |
| 3 | Section segmentation | Two-tier: heuristic → LLM only on low confidence | D→M |
| 4 | Entity extraction & skill normalisation | 5-step cascade (below) | D+S |
| 5 | Claim extraction | Bullet segmentation → verb-lexicon typing → batched LLM pass → span verification | D+M |
| 6 | Defensibility scoring | Closed-form arithmetic | D |
| 7 | Probe generation | 4-depth ladder per claim | M |
| 8 | Red flags | Deterministic rules only — **no LLM** | D |

### Stage 3 — Section segmentation **[D→M]**

A line is a candidate heading if **≥3 of**: font-size z-score > 1.0 vs body · bold · ALL CAPS · ends without punctuation · < 5 words · followed by a blank line · matches a ~120-variant heading lexicon built for *Indian campus resume* vocabulary ("Position of Responsibility", "Areas of Interest").

Confidence = fraction of heuristics satisfied. **The LLM tier fires only if** mean confidence < 0.6 or a required section is missing — cheap tier, ~1.5k tokens, structured `{line_no: kind}`.

### Stage 4 — Skill normalisation cascade **[D+S]**

The order *is* the algorithm:

```
1. Exact match vs alias table (case/whitespace/punct-normalised)  → confidence 1.00
2. If token length ≤ 2 chars: ONLY exact match allowed. Stop.     (guards "R", "C", "Go")
3. Fuzzy match (rapidfuzz WRatio ≥ 92) against aliases            → confidence 0.85
4. Embedding NN vs concept names+aliases, cosine ≥ 0.86           → confidence 0.75
5. Unmapped → store surface form, queue for weekly ontology review
```

**Context weighting.** A skill in a skills list is a *claim of familiarity* (`context=skills_list`); the same skill inside a project description is a *claim of use* (`context=project_tech`). M05 asks much harder questions about the latter. This one distinction is what makes the interview feel targeted.

### Stage 6 — Defensibility scoring **[D]**

```python
specificity = clamp(
    0.30 * has_named_technology
  + 0.25 * has_quantifier
  + 0.20 * has_scope              # dataset size, users, duration, team size
  + 0.15 * has_method_detail
  + 0.10 * (1 - genericness))     # cosine distance from a generic-phrase corpus

verifiability = max(1.00 if linked_repo_verified else 0,
                    0.70 if has_url else 0,
                    0.60 if is_publication else 0,
                    0.40 if named_org else 0,
                    0.10)                              # floor

ownership_clarity = 1.0  if first_person_singular
                    0.5  if plural_with_specific_role
                    0.3  if plural_only
                    0.15 if passive voice

recency = exp(-months_since_end / 24)

risk_score = prominence * (1 - 0.40*specificity - 0.30*verifiability
                             - 0.20*ownership_clarity - 0.10*recency)

risk_band = "risky" if risk > 0.55 else "vague" if risk > 0.30 else "strong"
```

**`prominence` is the important multiplier.** A vague bullet at the bottom of page 2 is not a risk; the same bullet as the first line of the first project is a *serious* one, because it is what the interviewer reads first.

```
prominence = 0.5·(1 - normalised_vertical_position)
           + 0.3·section_weight
           + 0.2·is_first_bullet_in_group
```

### Stage 7 — The probe ladder **[M]**

| Depth | Form | Example for *"Built a CNN achieving 94% accuracy"* |
|---|---|---|
| 0 — what | Describe it | "Walk me through the crop disease project." |
| 1 — how | Design decision | "Why a CNN rather than fine-tuning a pretrained model?" |
| 2 — why | Defend the trade-off | "94% on what split — and what was your baseline?" |
| 3 — what-if | Counterfactual | "The farmer photographs a leaf your model has never seen. What happens?" |

Each probe carries `expects: list[str]` — which becomes the **rubric key points** when this question is administered (hand-off to M13).

### Guarantees & gates

- **Span verification:** every returned span must verbatim-match the source at the given offsets; mismatch → fuzzy repair; failure → **drop the claim**. Never store a claim whose span does not resolve.
- **PII isolation (FR-1.17):** phone/email/address extracted into a separate encrypted table and **stripped from the text layer before any model call**.
- **Prompt-injection filter:** regex + classifier pass before any text reaches a model; matches replaced with `[removed]` and logged. The student is not told.
- **Acceptance gate AC-1.3:** section segmentation **F1 ≥ 0.90** on a 30-resume hand-annotated golden set, run in CI.

### Pressure point
Segmentation on real Indian campus resumes (two-column, Canva exports, tables) will not reach 100%. The design answer is the **user confirmation screen** — but the golden set is what tells us *where* it fails, and it is currently the blocking data dependency.

---

## M02 — JD Parser & Coverage Planner

**Role.** Turn a pasted job description into a weighted requirement set and a **coverage plan** that allocates the interview's question budget across those requirements. One paste configures rounds, difficulty band and readiness target.

### Pipeline

| # | Stage | Method | Tag |
|---|---|---|---|
| 1 | Normalise | Boilerplate strip (rule list from 50 real campus emails); split admin block from role block; hash for cache key | D |
| 2 | Extract | Single mid-tier structured-output call; 4 deliberately-chosen few-shot examples | M |
| 3 | Archetype match & backfill | Embed title + requirements; cosine vs ~24 archetypes; margin check top-1 vs top-2 | S |
| 4 | Weighting | Closed form (below) | D |
| 5 | Gap analysis + budget allocation | Constrained optimisation (below) | D |
| 6 | Live coverage tracking | Ledger state machine | D |
| 7 | Company enrichment | Override archetype defaults with M15 observed reality | D |

**Belt and braces on disjunctions:** the LLM's requirement groups are merged with a **deterministic regex pass** (`/(\w+)\s*[/|]\s*(\w+)/`, `any one of`, `either .* or`) — because getting "Java **or** Python" wrong is visible and embarrassing.

**Backfill rule:** if the JD yields < 5 measurable requirements, add archetype requirements up to 8, each marked `source=archetype` and rendered in a lighter style: *"This wasn't in the JD, but it's standard for this role."*

### Stage 4 — Requirement weighting **[D]**

```python
necessity_mult = {"must": 1.0, "should": 0.6, "could": 0.3}[r.necessity]
position_w     = 1.0 - 0.4 * (first_mention_index / total_length)   # earlier = heavier
repetition_w   = min(1.0, 0.6 + 0.2 * (mention_count - 1))
emphasis_w     = 1.2 if in_bold_or_bulleted_must_section else 1.0
source_w       = 1.0 if r.source == "jd" else 0.75                  # inferred counts less

weight = (necessity_mult * position_w * repetition_w * emphasis_w * source_w) / Σ(all raw)
```

### Stage 5 — Gap state and budget allocation **[D]**

```
mastery    = skill_graph.mastery(concept_ids)     # posterior mean, weighted by centrality
confidence = 1 - mean(standard_error)

state    = "not_measured" if confidence < 0.25
           "unmeasurable" if not r.measurable
           "weak"         if mastery < 0.45
           "adequate"     if mastery < 0.70
           "strong"       otherwise

severity = r.weight * (1 - mastery) * confidence_discount
           # not_measured → severity = r.weight * 0.6  (we don't know, so probe)
```

**The allocation problem** — one question per ≈3.5 min verbal, ≈12 min coding, ≈20 min design:

```
maximise   Σ_i severity_i · log(1 + q_i)          # diminishing returns per requirement
subject to Σ_i q_i · time_i ≤ total_minutes
           q_i ≥ 1  for all measurable must-haves          # FR-2.9, hard constraint
           q_i ≤ 4                                          # nobody wants 7 DBMS questions
           round feasibility (a coding requirement needs a coding round)
```

Solved **greedily by marginal value per minute**; falls back to a small **ILP (`pulp`)** when the must-have constraints alone exceed the budget — in which case the plan honestly reports `uncovered` and suggests a longer session.

> **The log-utility is the whole point.** Without it the optimiser dumps the entire budget on the single worst gap and produces a mock that is nine DBMS questions. Diminishing returns is what makes the plan feel like a human designed it.

### Stage 6 — Coverage as a guarantee, not an intention **[D]**
M05 writes `coverage_ledger(session, requirement_id, turn_id, state='asked')` on selection; M13 moves the row to `scored`. The planner re-reads at each round boundary and re-prioritises the remaining budget toward least-covered high-weight requirements.

### Gate
**AC-2.3:** requirement extraction **F1 ≥ 0.85** on a 25-JD golden set; and every one of 60 real JDs must yield ≥ 5 requirements and a feasible plan.

### Pressure point
The module's central claim is that **two students reading the same JD get different plans**. If they do not, the planner is a fixed template and the module has no reason to exist. That is a testable claim and it should be tested explicitly.

---

## M03 — GitHub Analyzer & Authorship Forensics

**Role.** Estimate how much of a linked repository the student actually authored, and extract the **engineering decisions embedded in the code** into questions only the real author can answer.

### Pipeline

| # | Stage | Method | Tag |
|---|---|---|---|
| 1 | Repo selection & ranking | Heuristic ranking over the user's repos | D |
| 2 | Safe snapshot | Sandboxed clone, size/time caps | D |
| 3 | Inventory | Language/file/LOC census | D |
| 4 | Contribution analysis | Identity resolution → two independent estimates → range | D |
| 5 | Similarity findings | MinHash + LSH — **internal only** | S |
| 6 | Architecture extraction | AST/tree-sitter → `networkx` module graph → one bounded LLM pass | D+M |
| 7 | Decision extraction | 11 deterministic detectors → LLM ranks and phrases | D+M |
| 8 | Question generation | 4-depth ladder with mandatory `file:line` citation | M |

### Stage 4 — Contribution as a **range**, never a point **[D]**

Identity resolution first: collect all `author_email`/`author_name` pairs, match against the student's GitHub emails; anything ambiguous goes to a one-question UI (*"Are these commits yours?"*) — cheap, accurate, and it makes the student complicit in the measurement.

```
additions_share = Σ(additions by candidate on analysed files) / Σ(all additions)
blame_share     = lines attributed to candidate at HEAD / total analysed lines
share_low, share_high = min/max of the two, widened by ±5%
```

Disagreement > 30% → report the range and say *"attribution is unclear in this repo (looks like a big refactor or a formatting pass)"*.

**Cadence classification:**
```
single_dump : ≥80% of additions land within one 24-hour window
bursty      : commits cluster in ≤3 sessions with gaps > 7 days
steady      : commits on ≥8 distinct days across ≥3 weeks
unknown     : <5 commits or squashed history
```
`single_dump` is **not an accusation** — a student may develop locally and push once. It downgrades confidence in cadence statements and suppresses the "steady, not last-minute" compliment. Squashed history → `history_usable=false` and every contribution statement is suppressed: *"I can't tell from this history."*

### Stage 5 — Similarity **[S]**, and where it is allowed to go

**MinHash + LSH** (`datasketch`, 128 permutations, 5-token shingles) over normalised code (comments stripped, identifiers preserved, whitespace collapsed), against a ~2,000-repo tutorial corpus (stored as **signatures, not source**), known scaffolds, and upstream diff for forks.

Output feeds **exactly one field**: `CodeDecision.authored_confidence`. Decisions below 0.5 are excluded from question generation. **No verdict, no student-facing number, no `similarity` field reachable by the frontend.**

### Stage 7 — Decision extraction: 11 deterministic detectors **[D]**

| Detector | Rule |
|---|---|
| Magic constant | Numeric literal (not 0/1/-1/2) in a conditional, slice or kwarg, no named constant, no comment |
| Hyperparameter | Known kwargs: `lr`, `batch_size`, `epochs`, `n_estimators`, `max_depth`, `dropout`, `temperature` |
| Model architecture | Layer stacks, `nn.Module` subclasses, `Sequential([...])` |
| Data split | `train_test_split`, manual slicing, any `random_state`/`seed` |
| Algorithm choice | Sort/search/data-structure selection where alternatives are obvious |
| Schema design | Model/table definitions, indexes, denormalised fields |
| Concurrency | Threads, async, locks, queues, `n_jobs` |
| Error handling | Bare `except:`, swallowed exceptions, unvalidated external input |
| Caching | Memoisation, TTL, cache-key construction |
| Security | Hardcoded secrets (redacted immediately), missing authz, unvalidated upload |
| Dependency choice | A heavy dependency used for one function |

```
interest_score = 0.30·decision_kind_weight
               + 0.25·authored_confidence
               + 0.20·centrality_in_module_graph
               + 0.15·(1 - has_explanatory_comment)
               + 0.10·resume_claim_linkage
```
Top 12, with diversity constraints: **max 3 decisions per file, ≥3 distinct kinds**.

**Every question carries a `fallback_if_unanswered` that reframes rather than escalates** — because the goal is to find out what they understand, not to watch them fail:

> **Q:** "You set `threshold = 0.7` in `train.py:41`. How did you pick that?"
> **Fallback:** "No worries if you don't remember — what would you check to decide it now?"

### Pressure point
Validating an authorship estimate requires cases where the truth is known — i.e. asking students directly. The module makes an inference about a student's honesty; shipping it without ground-truth validation would be indefensible. **Spread matters more than count**: thirty clean solo projects would test nothing.

---

# Part II — The Adaptive Core (M04–M05)

> These two modules are where the research contribution lives. If the professor reads only two sections, make them these.

---

## M04 — Candidate Skill Graph & MNEMOS Memory Core

**Role.** Maintain a concept graph and, per student, an **uncertainty-aware belief about mastery that decays over time**. Every module reads it before acting and writes evidence-linked observations after. It is what lets a later session remember an earlier one.

### 4.1 The ontology **[D]**

120 concepts for Phase 1 (450 year-end target), hand-built with faculty, versioned as YAML in git:

```yaml
- id: concept:dynamic_programming
  domain: dsa
  level: advanced
  aliases: [DP, memoization, tabulation, "dynamic programing"]   # misspellings included
  foundational_floor: false        # true ⇒ never surfaced as a bottleneck
  typical_question_time_s: 900
  prerequisites:
    - {id: concept:recursion, strength: 0.9}
    - {id: concept:arrays,    strength: 0.4}
  specialises: [concept:knapsack, concept:lis, concept:edit_distance]
```

**Why 120 and not 450 on day one:** 120 is what M05 can realistically seed with ≥3 calibrated items per concept by Phase-1 exit. At 180 the granularity check fails *by construction*. **A thin correct ontology beats a large wrong one**, and growth is a YAML append, not a migration.

**`ontology_lint` runs in CI, not by eye:** acyclicity on `prerequisite_of` · orphan concepts · alias collisions · edges crossing `ontology_version` · and after M05 seeding, the **granularity check** (any concept with >40 or <3 items is mis-sized).

**Aliases are a platform contract (FR-4.21)**, not a nicety — M15 keys its corpus on free-text topic labels students typed ("DP", "dp problems"), M01 maps resume surface forms, M02 maps JD requirements. All three call `POST /v1/concepts/resolve`; none can invent it.

### 4.2 The estimator **[S]** — three IRT models, one posterior

**Who owns what:** M04 owns the *durable posterior* per `(candidate, concept)` — the only thing persisted, the only thing displayed, changed only through `record()`. M05 owns *item parameters* and a *session-scoped provisional θ* held in memory for item selection only — **never persisted, never displayed, discarded at session end**. (M13's evaluation is async and will not have returned before the next question must be chosen; that is exactly why the provisional estimate exists and exactly why it must not be written down.)

```
prior:  θ ~ N(θ_prior, σ_prior²)      θ_prior from cohort/branch at n=0, σ_prior = 1.5

2PL  (binary: coding pass/fail, numeric)
     P(correct|θ) = 1/(1+exp(-a(θ-b)))                    I = a²P(1-P)

GRM  (Samejima; rubric-scored ordinal 0..K — THE dominant case)
     P(X≥k|θ) = 1/(1+exp(-a(θ-b_k)))   P(X=k) = P(X≥k) - P(X≥k+1)
     I = a² Σ_k [(P'_k)² / P_k]

3PL  (MCQ aptitude, guessing)
     P(correct|θ) = c + (1-c)/(1+exp(-a(θ-b)))

posterior on a 61-point fixed grid over θ ∈ [-4.5, 4.5], trapezoidal
θ̂ = E[θ|obs]     SE = sd[θ|obs]     θ clamped to [-4, 4] on write
```

> **GRM is not optional and not deferred.** Most items are rubric-scored. Collapsing a 0–4 rubric score to right/wrong throws away most of the information and biases `b`. GRM is ~20 lines on top of the 2PL and it is the difference between a defensible Paper 2 and a reviewer's first objection.

**When `item is None`** — free-form probes, self-reports, drills, and *every* grounded (per-student) item — the observation updates `n_direct`, `last_evidence_at` and the episodic tier, and **does not touch θ or SE**. `theta_eligible` is stored, so the evidence drawer can say which answers moved the number and which did not.

**Local dependence.** Five questions on one concept in one session are not conditionally independent; treating them as independent understates SE by ≈ `√(1 + ρ(k−1))` — at ρ ≈ 0.2, k = 5 that is ~1.35×. Minimum viable rule: **cap the effective count per concept per session at 3 for SE purposes**, and report the cap.

**Weighting** is likelihood tempering: `logL_eff = w · logL`, `w ∈ (0,1]`. Never above 1 — a weight > 1 fabricates precision no answer supplied.

**Uncertain `b`:** attenuate rather than pretend — `a_eff = a / sqrt(1 + a²·se_b²)`.

### 4.3 BKT — display-only companion **[S]**

```
P(L0)=0.15   P(G)=0.20   P(S)=0.10
P(T)=0.0 WITHIN a session
P(T)=0.15·(1 - exp(-days_gap/60)) between sessions, applied once

correct:  P(L|obs) = P(L)(1-P(S)) / [P(L)(1-P(S)) + (1-P(L))P(G)]
wrong:    P(L|obs) = P(L)P(S)     / [P(L)P(S)     + (1-P(L))(1-P(G))]
then:     P(L)     = P(L|obs) + (1-P(L|obs))·P(T)
```

> **Why `P(T)=0` within a session.** `P(T)` models learning *between practice opportunities*, and nobody teaches you anything between question 3 and question 4. At `P(T)=0.20`, a student answering **everything wrong** goes 0.15 → 0.2173 → 0.2268 → … → a floor of **0.2286**. A wrong answer *raised* mastery. Verified by running the equations.

Parameters are a **single global set**, not fitted per concept: four free parameters × 120 concepts by EM needs thousands of sequences *per concept*, and a 50–300 student pilot is three orders of magnitude short. `bkt_p_known` is **computed on read, never persisted** — one source of truth, one arbitration problem removed.

### 4.4 Prerequisite propagation **[D]** — *the most important rule in the module*

```python
def propagate(obs, damping=0.3, max_hops=2):
    if obs.outcome >= 0.7:
        # SUCCESS: weakly RAISE prerequisites' θ (you can't do DP without recursion)
        for prereq, strength, hop in walk_up(obs.concept_id, max_hops):
            delta = damping**hop * strength * 0.15 * (obs.outcome - 0.5)
            emit_derived(obs, prereq, d_theta=+min(delta, 0.20), se_factor=1.02)
    else:
        # FAILURE: do NOT lower descendants' θ. Only WIDEN their SE.
        for desc, strength, hop in walk_down(obs.concept_id, max_hops):
            emit_derived(obs, desc, d_theta=0.0,
                         se_factor=1 + damping**hop * strength * 0.25)
```

> **The asymmetry is deliberate: evidence of competence is transferable; evidence of failure is not.** Failing DP does not prove you can't do recursion — it proves we should *check*. Widening SE makes the CAT selector go and check, which is exactly right.

Three constraints keep it honest:

1. **Propagation writes real observations** (`kind="propagated"`, carrying the *source* observation's evidence ref, `theta_eligible=False`). Without this, propagation would move a number with no observation behind it and the evidence drawer would have nothing to render.
2. **`n_direct` and `n_propagated` are separate, and only `n_direct` counts.** A concept whose evidence is purely propagated renders as **`not_tested`** — no sixth state, no honesty hole. The propagated θ still exists and is used by the one consumer that legitimately benefits from a prior it need not justify to a student: M05's selector.
3. **Both moves are clamped.** `se = min(se·factor, SE_PRIOR)` — you cannot know less than nothing. A single update is capped at 0.20 logits; **lifetime** propagated contribution to any concept is capped at 0.35, tracked in `theta_propagated_total`.

### 4.5 Decay **[D]** — SE widens, θ never moves

```
SIGMA_DRIFT = 0.45          # logits of true-ability drift per 90 days
SE_PRIOR    = 1.5

days         = (now - last_evidence_at).days
var_eff      = min(se² + SIGMA_DRIFT² · (days/90), SE_PRIOR²)
se_effective = sqrt(var_eff)
theta unchanged, always
```

`se` is persisted; `se_effective` is computed on read, from this one function, everywhere.

**Two thresholds doing different jobs:**
```
retest_candidate = (se_effective ≥ 0.55) or (days_since_evidence ≥ 120)
displayable      = state not in ("not_tested", "emerging")      # se_effective < 0.90
```

> **Why the earlier multiplicative form was abandoned.** `se_eff = se·(1 + 0.35(1−exp(−days/45)))` caps at 1.35×, so crossing 0.9 required stored `se ≥ 0.667`. But M05 stops a domain at SE < 0.30 — so every well-measured concept sat at `se ≤ 0.30`, and `0.30 × 1.35 = 0.405` at infinity. **A concept measured *well* could never become a re-test candidate, while a barely-measured one crossed in 30 days.** Exactly backwards. The additive-drift form saturates at the prior instead: `se = 0.30` → 0.541 at 90 days, 0.708 at 183, 0.955 at 365.

**Hysteresis:** once displayed, a concept stays displayed — it greys down and says *"not checked since March"*. A vanishing bar is worse than a lowered one.

### 4.6 Bottleneck query **[D]** — the map's one call-to-action

```sql
WHERE concept.level != 'foundational'      -- don't tell them to learn variables
  AND blocks_count >= 2                    -- must actually unblock something
  AND (mastery IS NULL OR mastery < 0.45)
ORDER BY blocks_count DESC, mastery ASC
```
Sanity check: if the top bottleneck has `blocks_count < 2`, **report no bottleneck** rather than a weak one.

### 4.7 Memory tiers **[D]**

| Tier | Contents | Property |
|---|---|---|
| **Episodic** | Every turn, evaluation, delivery vector, GD contribution, drill | Immutable rows. **This is the Phase-1 evidence store** — everything else can be rebuilt from it |
| **Semantic** | Distilled facts, written nightly + inline after each session | Four screens between a model and a stored fact |
| **Working** | Profile snapshot served to modules at session start | Goes stale for the *next* session, never mutates mid-session |

### Gates & pressure points

- **AC-4.1:** every mastery change traces to a resolvable `EvidenceRef` — 100%, asserted in CI.
- **AC-4.9:** faculty sign-off on the prerequisite edges gates Phase-1 exit. **This is the cheapest unblocking action available to the project and it is currently stalled.** If an edge points the wrong way, the bottleneck query silently inverts — the system confidently recommends the wrong topic and nothing in the output looks abnormal. Testing does not catch that class of error.
- **DKT/SAKT comparison is Phase 4 and runs primarily on public benchmarks** (ASSISTments 2009–10 corrected release + EdNet-KT1 subsample, via `pyKT`/`EduKTM`). Our own cohort is a **descriptive replication with bootstrap CIs and an explicit power statement**, never an adoption decision — because at ~8,000 responses and 60 pilot students the in-house experiment is guaranteed inconclusive before it is run.

---

## M05 — Question Intelligence (bank · IRT · CAT)

**Role.** Own the question bank, generate items grounded in the student's own resume/repo/JD, calibrate item difficulty from real response data, and select each next question adaptively to **maximise information gained**.

### 5.1 Bank composition **[D]**

| Phase | Items | Composition |
|---|---|---|
| End Phase 1 | 1,200 | 500 DSA · 300 CS core · 150 HR · 150 aptitude · 100 ML |
| End Phase 2 | 2,800 | + system design 200 · company-tagged 400 · OA-style 400 |
| Year end | 5,000+ | + GD 150 · case 100 · experience-derived 600 |

Sources: **curated 30%** (team + faculty, defines the style guide) · **synthetic-then-verified 45%** · **experience corpus 15%** (real reported questions via M15 — highest realism, cannot be synthesised) · **grounded 10%** (per-student, ephemeral, never calibrated).

### 5.2 Grounding priority — *this ordering is the personalisation* **[D]**

```
repo decision (M3) > resume claim (M1) > JD requirement (M2)
                   > company pattern (M15) > concept-only synthetic
```

### 5.3 The five verification gates **[D+M]** — every generated item passes all five or it does not enter the bank

| Gate | Check | Method |
|---|---|---|
| **G1 Schema** | All package fields present and well-formed | Pydantic **[D]** |
| **G2 Answerability** | A *second* model, given only the stem, produces an answer entailing ≥70% of the key points | Independent call + NLI **[M+S]** |
| **G3 Reference correctness** | The reference answer is factually right | Third model + retrieval fact-check; disagreement → human queue **[M]** |
| **G4 Uniqueness** | Not a near-duplicate | **SimHash blocking (Hamming ≤ 6) → cross-encoder ≥ 0.92 → reject** **[S]** |
| **G5 Style & safety** | House style, no discriminatory content, no PII, plausible band | Rule list + cheap classifier **[D+M]** |

Then `status=in_review`. **`scored_use_approved` requires a human click.**

### 5.4 Calibration lifecycle **[S]**

```
n = 0      → difficulty_band → logit via a VERSIONED band table, SE = 1.2
n = 1..29  → Elo location only:  R_item ← R_item + K(expected - actual)
                K = 32 → 16 after n=10;   b̄ = (R_item - 1500) / 173.7
n ≥ 30     → MML estimation nightly (`girth` / `py-irt`), EM over the response matrix
n ≥ 100    → parameters stable; drift monitoring begins
```

**The cold start must produce a *usable* parameter set, not a placeholder** — cold start is 100% of Phase 1, and if the `n<30` path cannot yield GRM parameters then `information(θ)` cannot be evaluated, ranking silently loses its information term, and **the CAT does not work at all in the phase that is entirely cold start, while every function still returns a number.** Two rules close that:

1. **Elo estimates a location, never a threshold vector.** Elo takes a binary outcome; a 0–4 rubric score can only be fed to it as `score/(K−1)`, which is the collapse GRM exists to avoid. That collapse is acceptable for a provisional *location* `b̄` and for nothing else — it never touches ability estimation, and `b̄` is discarded the moment MML runs.
2. **Thresholds come from a spacing prior until MML replaces them:**
   ```
   b_k = b̄ + δ_k     δ from a per-round_type table, e.g. (-1.2, -0.4, +0.4, +1.2)
   a   = a_prior     per modality, held fixed until n ≥ 30
   ```

`IRTParams.params_source ∈ {prior, elo, mml}` records which produced the numbers in hand — the honesty is carried in the type.

**The band → logit table is a versioned artifact.** Authors judge `intro | easy | core | hard | stretch`, which is a judgement a person can actually make; nobody reliably authors "0.8 logits". Re-calibrating is then a table bump, not a re-authoring of the bank.

**Drift detection:** `|Δb| > 2·se_b` → flag `drifted` (leaked answer, rubric change, or seasonal effect) → review, **not** auto-retirement.
**Bad-item detection:** `a < 0.4` → doesn't discriminate, usually ambiguous phrasing → auto-flag for rewrite. *This single check will improve the bank more than any amount of generation.*

### 5.5 Selection — constrained maximum information **[D+S]**

```python
def select(req):
    if req.forced_item_ids: return forced(req)       # M04 retest queue / M13 dispute

    pool = bank.filter(round_type, modality, status="active",
                       scored_use_approved=True,
                       time_budget_s ≤ time_remaining,
                       id ∉ seen_item_ids, not flagged_broken,
                       grounded_for_candidate ∈ (None, req.candidate_id))   # FR-5.22
    pool -= recent_90d(candidate)                    # freshness
    if not pool: return fallback(req)

    target = θ̂_provisional
           - 0.4  if first item of round        # warm-up: a gentle open
           + 1.2  if stretch slot (~70% through the round, never last)

    for q in pool:
        info        = q.model.information(target)
        coverage    = coverage_gain(q, req.coverage_debt)     # weighted penalty model
        exposure    = sympson_hetter_gate(q)                  # stochastic accept/reject
        concept_pen = 0.5 if concept_count_in_round(q) >= 2 else 1.0
        recency_pen = 0.7 if q.concepts overlap last_item else 1.0
        q.score = info * (1 + 0.8*coverage) * concept_pen * recency_pen * exposure

    return top(pool, k=3)        # #1 administered, #2–3 carried for pre-compute
```

**Weighted Penalty Model for content balance:** each unmet coverage requirement penalises items that don't address it, scaled by `remaining_debt / remaining_questions`. As the round nears its end coverage dominates information — **which is exactly the behaviour a human interviewer shows** ("I still need to check DBMS before we finish").

**Sympson–Hetter exposure control:** each item carries `k_i`; on selection it is *administered* with probability `k_i`, else the next candidate is tried. `k_i` updated nightly toward a target max exposure of **0.25**.

### 5.6 Stopping rule **[D]**
Stop a domain at **SE < 0.30**, subject to the coverage floor — coverage outranks precision, because an interview that measured DP beautifully and never touched DBMS has failed at its job.

### Gates & pressure points

- **AC-5.4 / AC-5.5:** adaptive efficiency and ability recovery — currently **pass in simulation across nine mis-specified worlds**. The live half needs real responses.
- **Honest volume statement:** the stated target of 8,000 item responses spread over a 1,000+ item bank is fewer than seven per item, which calibrates nothing. **Revised plan: ~60 *anchor* items routed into every session regardless of adaptive selection, calibrated properly; everything else reported as operating on authored priors.** This changes the pilot design — it needs **more sessions per student, not more students**, which is also what makes any longitudinal claim possible.
- **Paper 2 claim:** CAT + prerequisite-graph traversal reaches equal-precision ability estimates in materially fewer items than fixed-form, and finds the break point faster. Evidence: SEM curves, simulated + live comparison, exposure/overlap statistics.

---

# Part III — Assessment Surfaces (M06–M11, M14)

---

## M06 — Mock Interview Engine

**Role.** Plan and run a multi-round interview from a JD — persona selection, time budgeting, probing each answer until understanding breaks, and re-planning mid-session when reality diverges from the plan.

### 6.1 Session bootstrap **[D]** — target < 4 s from click to first question

```
1. Load working-tier profile from M4 (cached, 40 ms)
2. Load RequirementSet + gap from M2 (cached if the JD was seen before)
3. OrchestratorSupervisor → InterviewPlan            (frontier tier, ~2.5 s)
4. Warm the model cache with round 1's stable prefix (persona + rubric)
5. Pre-select the warm-up question from a fixed playlist (instant)
6. Open the WS/SSE channel, start the recorder, greet
```
Step 4 is why the first real turn is already a prompt-cache hit.

**Plan construction:**
```
minutes_available = requested - closing_reserve(5) - warmup(4)
round set = archetype template ∩ modalities available ∩ JD coverage needs
ordered:    warmup → project → technical → core → behavioural → closing
per-round minutes ∝ coverage weight, floored at minimum viable
            (a coding round under 12 min is not a coding round — drop it instead)
difficulty_offset = 0 (mock) | -0.3 (practice) | +0.8 (final boss) | company band (real drive)
```

### 6.2 The turn loop **[D]** — hot path vs off path

```python
async def run_turn(state):
    q         = await questions.next(state)            # M5, pre-computed, ~20 ms
    utterance = await interviewer.speak(state, q)      # mid tier, ~900 ms
    utterance = await safety.check(utterance)          # cheap tier, ~500 ms, concurrent
    await surface.present(utterance)

    answer   = await surface.collect_answer(state)     # blocks on the human
    features = await multimodal.extract(answer)        # M12, local, ~200 ms

    action = await probe_strategist.decide(state, answer)   # HOT: cheap tier, ~1.1 s
    enqueue(evaluate_turn, turn_id)                          # OFF: M13 ensemble, async

    return apply(state, action)
```

**The `ProbeStrategist` gets a deliberately narrow context** — the question, the answer, the rubric key points, the current ladder depth. *Not* the full transcript. That keeps it at ~1.1 s **and** forces the decision to be about *this answer*, which is the right scope.

### 6.3 The probe ladder **[D]**

```python
LADDER = ["clarify","deepen","mechanism","counterfactual","steelman","transfer"]

def decide(state, answer, rubric_gaps):
    if answer.is_ambiguous:              return "clarify"     # doesn't consume depth
    if L.current_depth >= 5:             return "move_on"
    if L.consecutive_successes >= 2 and L.current_depth >= 4:
        L.ceiling = L.current_depth;     return "move_on"     # don't punish success
    if answer.failed_justification:
        L.break_depth = L.current_depth; return "move_on"     # GRACEFUL EXIT
    if rubric_gaps:                      return "deepen"      # cover the rubric first
    if state.mode == "final_boss" and random() < 0.25:
        return "steelman"
    if answer.trailing_off:              return "silence"
    return LADDER[L.current_depth + 1]
```

**`break_depth` — the depth at which understanding failed — is the single most valuable number the platform produces.** It is what distinguishes "doesn't know it" from "knows it shallowly", and it feeds M16's diagnosis and M18's integrity signal.

**Graceful-exit copy, per persona register.** None of them say "wrong", "incorrect", or "you should know this":
> Friendly: *"That's fair — it's a detail people usually look up. Let's move on."*
> Bar-raiser: *"Alright. Next."*

**Steelman probes** assert something subtly false (*"Hash maps guarantee O(1) worst case, right?"*), stored with `deliberately_false=True` so the evaluator scores **push-back, not agreement** — and the report can show the moment: *"I said something wrong at 14:20. You agreed. Here's what was wrong with it."*

### 6.4 Information boundaries as typed projections **[D]**

```python
def project_for_interviewer(s):   # sees plan, profile, recent 6 turns, ladder, clock
    # ABSENT: any TurnEvaluation from this round, any composite score
def project_for_evaluator(s, turn_id):   # sees question, reference, rubric, answer
    # ABSENT: interviewer reasoning, candidate identity, prior scores, other turns
```
**These are functions with CI tests, not conventions.** A test asserts `EvaluatorView` has no field transitively reaching `candidate_id`.

### 6.5 Re-planning **[D]** — evaluated only at round boundaries, capped at 2

| Trigger | Condition | Action |
|---|---|---|
| Gap discovered | ≥2 turns broke at L1 on a prerequisite concept | Re-target next round to the prerequisite |
| Ceiling hit | Student cleared the stretch item | `difficulty_offset += 0.4` |
| Struggling | Mean score < 0.3 **and** delivery shows distress | Drop a round, extend closing, recovery posture |
| Time overrun | > 25% over budget | Compress next round, protect the closing |
| Modality lost | Mic died, no reconnect | Convert remaining rounds to text |

Every re-plan writes `{trigger, before, after}` to the trace and appears in the report — *"I changed the plan here because…"*. **Transparency turns adaptivity from spooky into impressive.**

---

## M07 — Live Coding Surface & Auto-Judge

**Role.** A real editor and sandboxed runtime; hidden-test execution; complexity measured **both** empirically and from the AST; and the coding *trace* — pauses, thrashing, changes of approach.

### 7.1 Trace capture **[D]**

Client buffers `EditEvent`s; flushes on 2 s idle, 200 events, any run, modality switch or `visibilitychange`; `navigator.sendBeacon` on unload. Events coalesced client-side (100 single-char inserts on one line → one `insert` with `chars=100`) → ~400 events for a 12-minute round.

```python
read_time_ms     = t_first_keystroke              # >30 s is a GOOD sign, not a bad one
thrash_score     = Σ(deletes on lines edited ≥3×) / total_edits
approach_changes = count of (delete ≥ 40% of buffer within 20 s)
phases           = segment timeline at approach changes; label each by an AST snapshot
                   ("nested loops" → "hash map")
silent_stretch   = any ≥30 s window with edits but no speech
```

### 7.2 Complexity estimation **[D + S]** — two independent estimates

**Static (AST)** — `ast` for Python, `tree-sitter` for Java/C++/JS:
```
loop_nesting_depth        → O(n^d) baseline
recursive calls per frame → recurrence detection (1 call + halving → log n; 2 calls → 2^n)
containment checks        → `x in list` inside a loop = the classic hidden O(n²)
known library complexities → sort() = n log n, dict/set = O(1), list.insert(0) = O(n)
```
Confidence is low by construction — **reported as a hypothesis, not a fact**.

**Empirical:**
```
n ∈ {100, 200, 400, 800, 1600}, fixed seed, 3 repetitions, take median
fit  log(t) = k·log(n) + c   →   k ≈ 1 → O(n), k ≈ 2 → O(n²), k ≈ 1.2 → O(n log n)
classify ONLY if R² > 0.9; otherwise "inconclusive"
guard: skip if any test failed; cap total scaling time at 15 s
```

> **Agreement between `stated`, static and empirical is what feeds the probe:** *"You said O(n) — but this ran 4× slower when I doubled the input. Want to look at line 5 again?"* That is a genuinely excellent interviewer moment and it falls straight out of the measurement.

### 7.3 Narration alignment **[S]**

```
1. Segment the round into 15-second windows
2. Per window: concepts from utterances (embedding + ontology matching)
               concepts from edits (AST diff of that window)
3. aligned = cosine(utterance_concepts, edit_concepts) > 0.45
4. alignment_ratio = aligned_windows / windows_with_edits

state = "good"               if ratio ≥ 0.5
        "sparse"             if 0.2 ≤ ratio < 0.5
        "talked_before_only" if most speech precedes the first keystroke
        "silent"             if ratio < 0.2 and total speech < 60 s
```
**Reported as a coaching observation, not a score, until validated** under the M12 §6.8 validity protocol.

### 7.4 Paste classification **[D]**
```
< 40 chars                           → ignore
matches provided scaffold/signature  → "scaffold"
matches text earlier in this buffer  → "internal"
otherwise                            → "external"  → M18 signal + probe trigger
```
External paste is **not an accusation** — it is one supporting integrity signal and, more usefully, a trigger: *"walk me through line 7."*

---

## M08 — System Design Canvas

**Role.** A **typed** diagramming canvas whose output is an exact graph, not an image — which is what makes deterministic trade-off probing possible. A photo-upload path produces the same graph via vision.

### 8.1 The rule engine **[D]** — ~35 deterministic rules over the graph

| Rule ID | Condition | Severity | Phase |
|---|---|---|---|
| `spof` | Any node on **every** path from client to data with no redundancy | blocker | failures |
| `db_no_replica` | `db_*` node with `replicas ≤ 1` and no second db node | significant | scale |
| `cache_no_invalidation` | `cache` exists AND no note/utterance mentions invalidation/TTL | significant | design |
| `unbounded_queue` | `queue` with no worker-scaling mention | significant | scale |
| `no_rate_limit` | Public entry with no rate-limit mention | significant | scale |
| `no_partition_key` | `db_*` labelled "sharded" with no `sharding_key` | significant | scale |
| `consistency_unstated` | Multi-replica store, no consistency choice stated | significant | scale |
| `no_capacity_estimate` | Zero `estimate` notes by end of estimate phase | significant | estimate |
| `sync_chain_depth` | ≥4 synchronous hops client→data | minor | design |
| `no_monitoring` | No `monitoring` node and no mention | observation | failures |

Findings feed the interviewer agent, which selects the **highest-severity unaddressed finding for the current phase** and phrases it in persona.

> **A finding the student addresses proactively is worth more than one they answer when asked** — tracked via `addressed` and whether it was prompted. This is the mechanism that rewards seniority rather than recall.

**Scoring weights put trade-off articulation and failure handling highest.** That is what separates a senior answer from a diagram.

---

## M09 — ML / Research Viva & Project Interrogation

**Role.** Interrogate the student's own ML project the way a thesis examiner would.

### 9.1 Sophistication tiering **[D]** — drives difficulty
```
0.00–0.30  single script, library model, no eval separation      → tutorial tier
0.30–0.60  modular, proper split, metrics beyond accuracy        → competent tier
0.60–0.85  ablations, multiple baselines, tuned, error analysis  → strong tier
0.85+      custom method, statistical testing, reproducibility   → research tier
```
The opening question is identical for everyone (*"walk me through what you built"*); the **second** question is where the tiers diverge.

### 9.2 Methodology detectors **[D]** — deterministic, evidence-required

| Rule | Detection | Severity |
|---|---|---|
| `no_holdout` | Evaluation reads the same split used for `fit` | critical |
| `random_split_grouped_data` | `train_test_split` without `groups=` on data with multiple samples per entity | critical |
| `temporal_leak` | Time-series data with a non-temporal split | critical |
| `tuned_on_test` | Test metrics computed inside a hyperparameter loop | critical |
| `preprocess_before_split` | `StandardScaler.fit` / vocab build on the full dataset before splitting | significant |
| `no_baseline` | No comparison model or trivial baseline anywhere | significant |
| `accuracy_only_imbalanced` | Only accuracy reported AND class imbalance > 3:1 | significant |
| `augment_on_test` | Augmentation in the eval transform | significant |
| `metric_mismatch` | Regression metric on classification or vice versa | significant |
| `no_seed` | No `random_state` / `manual_seed` | minor |
| `single_run_claim` | One run reported as a result, no variance | minor |

**Every finding carries the `SourceSpan` that triggered it. A finding with no span is a bug and is dropped** — that rule is what prevents hallucinated critique in front of faculty.

### 9.3 Results-table anomaly detection **[D]**
Tables via `pdfplumber` + vision fallback, **shown to the student for confirmation before any question references a number** (getting a number wrong in a viva question is worse than not asking it). Then:
```
accuracy ≫ F1                → class imbalance   → "what's your class distribution?"
beats every baseline by a lot → "that's a big jump — what's driving it?"
no baseline row at all        → the highest-value question in the round
params ours ≫ baseline        → "is the gain from the method or the capacity?"
val ≈ test exactly            → "did you tune on the test set?"
```

### 9.4 Verify-then-score for mathematics **[D→M]**
```
1. Extract claims (equations from the scratchpad + spoken statements)
2. Normalise notation (α/alpha, ∂/d, ^/**)
3. sympy.simplify(claim - reference) == 0 ?  → correct
   else align to reference_steps → per-step partial credit
4. ONLY NOW apply the rubric, with the verification result as context
```
> **This ordering is what prevents the "marked wrong because it looked unfamiliar" failure** — the single most damaging error an automated viva can make.

### 9.5 Round escalation **[D]**
```
Q1 describe (everyone)        Q4 metric or table reading
Q2 design decision (tiered)   Q5 derivation (tier ≥ competent AND θ_ml adequate)
Q3 highest-severity finding   Q6 limitations (EVERYONE)
```
Q6 is universal because *"what's wrong with your work?"* is answerable at every level and is enormously diagnostic.

---

## M10 — Aptitude & Online-Assessment Engine

**Role.** Reproduce the patterns of Indian campus OAs — sectional cutoffs, negative marking, one-way navigation, a hard clock — generate unlimited fresh items from parameterised templates, and report **which questions the student should have skipped**.

### 10.1 Template generation **[D]** — with misconception-mapped distractors

```python
QuestionTemplate(
  stem_template="A train {L} m long passes a pole in {t} s. "
                "How long to pass a platform {P} m long?",
  params={"L": (120,400,step 20), "t": (6,20), "P": (100,600,step 20)},
  constraints=["(L + P) * t % L == 0",      # keeps the answer an integer
               "P != L"],                    # avoids a degenerate case
  solver="(L + P) * t / L",
  distractor_rules=[
    ("used_platform_only", "P * t / L",       teaches="forgot the train's own length"),
    ("added_times",        "t + P * t / L",   teaches="added instead of total distance"),
    ("ratio_inverted",     "L * t / (L + P)", teaches="inverted the ratio")])
```

> **Distractors that map to real misconceptions are what make the analysis useful.** When a student picks `used_platform_only`, we know *exactly* what they misunderstand, and the drill targets that specifically.

**Instance verification at authoring time:** generate 200 instances and assert for every one — constraints satisfied, solver type correct, all distractors distinct from the answer and each other, **no distractor "more correct" under a plausible reading**, explanation renders. Only then `verification_passed = True`.

### 10.2 The counterfactual analysis — *the differentiator* **[D+S]**

```python
def skip_counterfactual(section):
    """What if they'd skipped their time sinks?"""
    time_sinks   = [r for r in responses if r.time_spent > 2.5*median_time and r.is_wrong]
    recovered_ms = sum(r.time_spent for r in time_sinks)

    unreached = [q for q in questions if not seen]
    expected  = sorted(unreached, key=lambda q: -p_correct(q, candidate))   # M04 prior
    gained, spent = 0, 0
    for q in expected:
        if spent + median_time_for(q.topic) > recovered_ms: break
        gained += p_correct(q, candidate) * marks_correct
        spent  += median_time_for(q.topic)

    return score - sum(marks_wrong_penalty(r) for r in time_sinks) + gained
```

**Per-question skip judgement:**
```
good_skip   : skipped, p_correct(topic) < 0.40         → "right call"
bad_skip    : skipped, p_correct(topic) > 0.75         → "you'd probably have got this"
should_skip : answered wrong after > 2× median time    → "should have moved on at 90 s"
good_solve  : answered right within median time        → ✓
```

### 10.3 Guess-vs-skip expected value **[D]**
```
EV(guess)                       = p·(+1) + (1-p)·(-0.25)
  4 options, no elimination, p = 0.250 → EV = -0.0625     → SKIP
  1 option eliminated,       p = 0.333 → EV = +0.167      → GUESS
```
Taught with the student's own numbers: *"You guessed on 6 questions with no elimination and lost 1.5 marks."*

### 10.4 Percentiles — honesty rule **[D]**
```
n_cohort ≥ 100 → empirical percentile within (institute, pattern, 90-day window)
n_cohort < 100 → synthetic reference distribution, LABELLED as such
```
A synthetic percentile is **never** presented as cohort-based.

---

## M11 — Voice & Conversation Engine

**Role.** The full-duplex spoken loop: capture, endpointing, streaming ASR with word timestamps, streaming TTS in a persona voice, and barge-in within 350 ms.

### 11.1 VAD & adaptive endpointing **[S+D]**

**Silero VAD**, 30 ms frames, on the media worker (not the browser — we want identical VAD behaviour everywhere).

```python
adaptive_threshold_ms = clamp(
    550 + 1.2 * (speaker_mean_intra_pause_ms - 250),
    lo=400, hi=1400)
# A speaker whose natural mid-sentence pauses average 500 ms gets ~850 ms
```
`speaker_mean_intra_pause_ms` is estimated over the session's first 3 turns and updated continuously. **This one adaptation removes most "it cut me off" complaints on its own.**

### 11.2 Semantic endpointing **[S]** — the 15 ms decision

```
ends with conjunction/preposition ("and", "because", "so", "the", "of") → +600 ms
ends with a filled pause ("um", "uh")                                   → +500 ms
ends mid-list ("first, … second, …")                                    → +800 ms
syntactically complete sentence                                          → commit now
ends with trailing "I think" / "right?"                                  → commit now
cap total extension at 1,500 ms; never wait more than 2.5 s total
```
A small classifier over POS tags + a last-token lexicon, trained on 2,000 hand-labelled utterance endings from our own recordings. **Explicitly not an LLM call — 15 ms vs 400 ms is the whole game.**

### 11.3 Speculative prefill **[D]**
```
partial transcript stabilises (no change 250 ms, ≥8 words)
  → fire the LLM request on the partial, keep streaming ASR
  → if final differs materially (edit distance > 15% of length): cancel, re-fire
    else: continue the in-flight stream                    [saves ~400 ms]
```
Expected cancel rate **25–35%**; net saving ≈ 250–350 ms/turn at ~0.3× extra input tokens on cancelled turns. **If cancel rate exceeds 50%, the stabilisation window is too short** — a self-monitoring parameter.

### 11.4 Barge-in **[D]** — the 350 ms budget, itemised
```
VAD detects speech during TTS: energy > noise_floor + 12 dB sustained 250 ms
  t0        stop feeding the playback buffer, duck over 80 ms
  t0+30ms   cancel the TTS stream
  t0+50ms   cancel the LLM generation
  t0+120ms  flush the playback buffer
  ────────  total stop ≤ 350 ms
  record heard_up_to_ms = playback position at t0
  truncate the interviewer transcript at the word covering that position
  turn.completion_reason = "barge_in"
```
**In Final Boss mode** the interviewer may *contest* a barge-in once per round, continuing 1.5 s ("—if I could just finish the question—"). Realistic senior-interviewer behaviour, uncomfortable by design, **never in other modes**.

---

## M14 — Group Discussion Arena

**Role.** Run GDs in three configurations (AI panel, the student's own friends, hybrid) and score **contribution versus domination** — measured as novelty, uptake and floor dynamics rather than speaking time.

### 14.1 Floor control **[D]** — the core engineering

```python
def compute_bid(agent, state) -> float:
    return (0.30 * relevance(agent.stance, state.last_contribution)   # do they disagree?
          + 0.20 * min(1.0, state.since_last_spoke_s[agent.id] / 90)
          + 0.20 * agent.assertiveness
          + 0.15 * has_unused_seed_fact(agent)                        # they hold info
          + 0.15 * moderator_nudge(agent)
          - 0.35 * recent_floor_share(agent))                         # balance

def allocate_floor(state):
    if human_speaking(state): return None            # humans always win
    if state.silence_ms < 350: return None           # let the pause breathe
    top = argmax(bids)
    if bids[top] < 0.35: return None                 # nobody has anything → REAL SILENCE
    return top
```

> **The `< 0.35` threshold produces genuine silences of 1–3 seconds, and this is the single most valuable teaching mechanic in the module** — the student learns to recognise and take an entry moment.

**Collision resolution:** if two agents start together, the lower bidder aborts within one TTS chunk (~120 ms). It sounds like a natural false start, which is more realistic than perfect politeness.

**Speculative pre-generation:** while the current speaker talks, generate the top-2 bidders' next contributions against the partial transcript → floor grant to first audio **p95 < 800 ms** (≈2.2 s without it, at which point the room feels broken). Cost: ~2.5 generated contributions per spoken one.

### 14.2 Discourse graph **[M+S]**
```
per contribution (batched every 3): for each prior contribution in the last 90 s,
  does this one build_on / rebut / respond_to / repeat / summarise / answer?
+ coreference resolution over "that point", "what you said"
→ typed edges with confidence
novelty = 1 - max cosine(this, all prior contributions)
```
**The graph is what makes uptake measurable, and uptake is what makes the score meaningful.**

### 14.3 Scoring **[D]**

```python
novel_ideas  = count(c for c in mine if c.novelty > 0.55)
uptake_count = count(edges from others → mine, relation ∈ {builds_on, rebuts, answers})
uptake_ratio = uptake_count / max(1, len(mine))

floor_share  = my_time / total_speaking_time
gini         = gini_coefficient([p.time for p in participants])      # room-level

entry_success = (clean + after_pause + overlap_won + invited) / total entry attempts
entry_latency = mean(ms between a transition-relevance point and my onset)

cooperative_overlap = overlap where the original speaker did NOT stop
competitive_overlap = overlap where the original speaker DID stop

responsiveness = mean semantic_link_strength(mine, immediately_prior)   # low = monologue

domination_index = max(0, floor_share - equal_share) / equal_share
                 * (1 + competitive_overlap_rate)
                 * (1 - uptake_ratio)
```

> **The `(1 - uptake_ratio)` factor is the whole insight.** High floor share **with** high uptake = leadership. High floor share **with** low uptake = domination. This metric can distinguish them; **no speaking-time-based metric can.** (Paper 5.)

### 14.4 Missed-moment detection **[D]** — the clips are the teaching
```
silence_after_point      : ≥1.8 s silence after a completed contribution, student silent
open_question_unanswered : a contribution ending in a question, no answer for ≥2 s
group_repeating          : ≥3 consecutive contributions with novelty < 0.3
direct_invitation        : addressed by name, not taken
```
Each generates a 6–8 second audio clip for the debrief.

---

# Part IV — Measurement (M12–M13, M17–M18)

---

## M12 — Multimodal Analysis Suite

**Role.** Extract four channels of **delivery** measurement, each quality-gated and operationally defined. It measures **observable behaviour only** — it does not infer emotion, personality or hireability.

### 12.1 Channel A — Prosody **[D+S]**
```
openSMILE eGeMAPSv02   → 88-dim standard acoustic vector
parselmouth (Praat)    → F0 contour, jitter, shimmer, HNR
WhisperX word timings  → rate, articulation rate, pause statistics
pause classification   → within-clause vs between-clause via POS of surrounding tokens
                         (within-clause = struggle)
```
**Quality gate:** SNR < 10 dB or duration < 3 s → prosody suppressed for that turn.

### 12.2 Channel B — Disfluency **[S]** — *the one that must be right*

**Dual detection, because ASR deletes fillers:**
```
LEXICAL  : filler lexicon over ASR output
           en: um, uh, er, hmm, ah, like, basically, actually, you know, I mean
           indian-en: haan, matlab, na, arre, yaar (in code-switched speech)
ACOUSTIC : small classifier over 400 ms windows in inter-word gaps
           features: F0 flatness, low energy variance, vowel-like spectrum, 150–800 ms
           trained on ~4 h of hand-labelled Indian-English speech
MERGE    : union, deduped by time overlap; record detection_source per instance
```
> **Expected outcome: acoustic-only detections will be 30–50% of the total. That number is itself a paper result**, because it shows why naive filler counting is wrong.

**Disfluency structure** — BERT tagger on the Switchboard scheme (`reparandum / interregnum / repair / fluent`):
```
repetition  : reparandum ≈ repair (string similar)
revision    : reparandum ≠ repair (content changed)   → often POSITIVE
false start : reparandum with no repair (abandoned)
```
Coached differently: *"You corrected yourself twice — that's a good instinct, panels read it as precision."*

### 12.3 Channel C — Language **[S]**
```
STAR labelling       : sentence-level sequence classifier (~200 labelled answers)
coherence            : entity-grid transitions + adjacent-sentence embedding cohesion
new-concept rate     : concepts per 10 s window not previously mentioned (M04 ontology)
self-similarity      : mean pairwise cosine within an answer
                       (high self-similarity + low new-concept rate = "talked in circles")
ownership            : dependency parse → subject of ACTION verbs → I / we / passive
hedging & boosting   : open lexicon (published with the paper), rate per 100 words
MTLD                 : lexical diversity, robust to length
jargon-w/o-substance : technical term mentioned AND no correct relation/definition
```

### 12.4 Channel E — Visual **[S]**, in-browser

**MediaPipe Tasks** (Face Landmarker + blendshapes, Pose Landmarker) via WASM+WebGL in a Web Worker at **15 fps** — sufficient for every feature and half the CPU of 30. OpenFace 2.0 is used **offline** on consented recordings for AU ground truth, not at runtime.

**Gaze calibration is mandatory:** 5 targets × 2 s at session start → per-user mapping from iris/head-pose to screen space → `gaze_to_camera_cone = calibrated centre ± 12°`. **No calibration → `gaze_to_camera_ratio = None`, not 0.**

```
gaze_aversion classified:
  thinking_away : < 2.5 s, direction varies, during a pause
  reading_away  : > 2.5 s, direction stable, DURING speech   → M18 signal
head_pose     : PnP solve → yaw/pitch/roll variance and drift
nod/shake     : band-pass 0.5–3 Hz on pitch/yaw, peak counting
AUs           : blendshape → AU mapping (AU1,2,4,6,12,25)
blink_rate    : EAR < 0.21 for 2–5 frames, per minute
fidget_index  : HF energy of hand+head landmark velocity, normalised to the
                student's OWN first-minute baseline
engagement_continuity : fraction of speaking time with face present AND gaze in cone
                        AND head pose stable
```

**Quality gating** (face bbox < 4% of frame · luminance < 40 or > 215 · backlight > 60 · fps < 8) → **features suppressed, reason recorded**, and the report says *"couldn't measure — your camera was backlit"* and how to fix it. **Suppression is never a low score.**

**Four hard rules, enforced in code:** camera opt-in per session · visual features contribute **only** to a separately-reported Presence dimension, excluded from the technical composite · unvalidated signals are `disposition="coaching"` · **no emotion/personality/honesty/hireability/intelligence inference — enforced by a CI grep for forbidden field names** (`emotion`, `nervous`, `confident_score`, `stress_level`, `personality`, `hireab`).

### 12.5 Clock alignment **[D]**
One server-issued `session_t0`; audio frames, ASR words, video frames and UI events all stamped as ms since t0; video reconciled against the WebRTC clock. **Any cross-modal feature computed on misaligned clocks is meaningless** — so there is an alignment assertion test in CI.

### 12.6 Fusion **[S]**
```
per-channel calibrated sub-scores → LightGBM → delivery sub-scores
                                     (fluency, clarity, structure, presence)
trained on human delivery ratings from the M13 calibration study
```
**Late fusion by choice** — it degrades gracefully, is interpretable per channel, and ablates cleanly.

**Per-configuration models, never imputation:**
```
content_only          (no mic)      content_voice   (no camera)      content_voice_visual
```
A student with no camera is scored by the `content_voice` model **and told which model was used**.

**Comparison model (Paper 4):** a cross-modal attention transformer (MulT-style). *Expectation at our data scale: late fusion wins.* **We report both regardless — that is the honest contribution.** Explanation via SHAP → per-channel contribution per session.

### 12.7 The validity protocol **[S]** — the gate that makes this defensible

Before any signal may have `disposition="scored"`:

| Step | Test | Threshold |
|---|---|---|
| 1. Reliability | Test–retest across two sessions ≤ 7 days apart, same student | **r ≥ 0.6** |
| 2. Convergent validity | vs human rating of **the same construct** (raters rate "pace", "clarity" explicitly — *not* "how good were they") | **r ≥ 0.4** |
| 3. Incremental validity | ΔR² over content-only in predicting human overall rating | **ΔR² ≥ 0.02** |
| 4. Fairness | Subgroup analysis: gender, L1/accent group, device/camera quality, lighting | no significant gap after correction |
| 5. Documentation | Signal card completed and reviewed | — |

Fail any step → `"coaching"` (an observation) or `"diagnostic"` (internal only).

> **The expected outcome for most visual signals in Year 1 is coaching-only, and that is a fine and honest result to publish.**

---

## M13 — The Evaluation Engine

**Role.** Rubric-anchored scores in which **every dimension must cite a verbatim span of the student's answer or be rejected.** Blind to candidate identity, produced by an independent ensemble, adjudicated on disagreement, calibrated against human ratings.

> This is the module that answers the original problem statement's demand: *"not just a prompt to the LLM… it should evaluate like a proper AI interviewer and not like some chatbot."*

### 13.1 The blind projection **[D]**

```python
def project_for_evaluator(turn, rubric) -> EvaluatorView:
    return EvaluatorView(
        question_stem, reference_answer, key_points, rubric, answer_text,
        code   = turn.code   if rubric.round_type.endswith("coding") else None,
        canvas = turn.canvas if rubric.round_type == "system_design" else None,
        # DELIBERATELY ABSENT: candidate_id, name, gender-coded anything, profile,
        #   θ, prior scores, interviewer reasoning, probe_intent, other turns,
        #   session metadata, timestamps
    )
```

**Architectural test:** a unit test **walks the `EvaluatorView` type graph** and asserts no path reaches `Candidate`, `Profile`, or `TurnEvaluation`. It runs in CI. **That test is the enforcement; the prompt is not.**

**Rubric selection is the caller's, and the evaluator never learns why.** A steelman turn is dispatched against the `push_back` rubric variant; the evaluator sees question + reference + rubric + answer exactly as always. Nothing leaks, because *"which rubric am I holding"* is not *"what was the interviewer thinking"*.

**The pairwise path gets its own projection and its own test** — comparators are anonymised to `ComparatorText{text, quality_band}` at projection time, because a prior `Turn` in the view reaches `Candidate` in one hop. Order is randomised and counterbalanced.

### 13.2 Evidence verification **[D]** — *the trust mechanism*

```python
def verify(span: EvidenceSpan, artifact: str) -> bool:
    if normalise(artifact[span.start:span.end]) == normalise(span.quote):
        return True
    idx = fuzzy_locate(artifact, span.quote, min_ratio=0.95)     # offsets slightly wrong
    if idx is not None:
        span.start, span.end = idx
        span.quote = artifact[span.start:span.end]    # ← THE ARTIFACT IS THE TRUTH
        span.repaired = True
        return True
    return False
```

> **That one assignment is the whole trust mechanism.** Without it, repair fixes the offsets and leaves the *model's* string in `quote` — and `quote` is what renders inside the box captioned "What you said:". At `min_ratio=0.95`, a 60-character quote passes with three characters different, which is enough to turn *"I think it overwrites"* into *"it overwrites"*. **It is the only failure in this module that would be fatal rather than embarrassing, because it fails in the direction of looking correct.**

```
attempt 1 fails → retry with the validation error appended to the prompt
attempt 2 fails → drop that evaluator's output for that dimension
all fail on a dimension → status = needs_human_review; dimension shown WITHOUT a
                          score, reasoning only
```
**AC-13.16 asserts the "never store an unverified span" guarantee over the entire table in CI**, not merely at write time — because a guarantee checked once at insertion is a guarantee until the first migration.

**Prompt injection is neutralised in place, never stripped:**
```
1. Detect injection spans on the artifact → store as `neutralised_spans`
2. EvaluatorView presents them replaced by a fixed marker PADDED TO EQUAL LENGTH
   → every offset outside them is still exact
3. Reject any returned span overlapping a neutralised range
4. Log it. Score the remainder. Say nothing to the student mid-session.
```
**Equal-length substitution is the entire trick**, and it is what keeps verification mechanical. (Stripping the text would make every subsequent offset index the wrong string.)

### 13.3 The evaluation flow **[D+S+M]**

```
[0] FREEZE THE ARTIFACTS                                                     [D]
    snapshot transcript/code/canvas/alignment; sha256 each → artifact_checksums.
    Spans are offsets into a mutable thing; a late ASR correction silently
    invalidates every stored span otherwise.

[1] KEY-POINT COVERAGE — local DeBERTa-v3-MNLI, ~180 ms                      [S]
    entail(answer, key_point) per key point; threshold 0.5, VERSIONED.
    Record `scaffold_used`.

[2] FACT-CHECK — mid tier + retrieval over a curated technical corpus  [P1]  [M]
    Purpose: prevent marking a CORRECT-but-unfamiliar answer wrong.
    Answer contradicts reference BUT retrieval supports the answer
      → flag `reference_may_be_incomplete`, DO NOT penalise, queue the reference.

[3] ENSEMBLE — N=3, independent, no shared context                           [M]
    `n3_het_v1`: 1× frontier + 2× mid tier. HETEROGENEITY MANDATORY.
    Same-model members decorrelated by a rubric-neutral permutation
    (dimension and key-point order shuffled per member). Same content, different bytes.
    Structured output, schema-enforced: raw_score as an ENUM [0..4],
    additionalProperties:false, artifact_id constrained to an enum of THIS turn's
    artifacts — so a hallucinated artifact id is structurally impossible.

[4] AGGREGATE                                                                [D]
    per dimension: median of raw scores
                   spread_levels = max − min      (ONE definition, integer)
                   agreement = high | medium | low
    evidence: union, deduped by overlap, capped at 3 spans per dimension

[5] ADJUDICATE — frontier tier, if spread_levels ≥ 2 on any dimension        [M]
    Input: the disagreeing outputs + the answer + the rubric.
    Output: reconciled score + a note, shown to the student when agreement is low.

[6] HINT PENALTY — credited = raw × hint_penalty[level]. ONCE, here.         [D]
    raw_score untouched, so the calibration corpus stays comparable.

[7] CALIBRATE + COMPOSE                                                      [S]
    calibrated = calibration[dimension, round_type, ensemble_config].apply(raw)
    composite  = Σ(w·calibrated)/Σ(w) over CONTENT dimensions only
    composite is None if ANY contributing dimension is display-suppressed.
    Delivery dimensions are excluded BY CONSTRUCTION — never averaged in.

[8] EMIT                                                                     [D]
    → M04 batch observations (GRM: raw_category, n_categories=5, item, weight,
           evidence, consent_id, VersionStamp), idempotent uuid5 id
    → M02 coverage_ledger row → 'scored'
    → M19 append-only evidence ledger
```

> **Steps 0 and 8 are why this module exists.** An M13 that produces a score and stops is a demo; an M13 that produces a **verifiable, attributable observation** is the spine. If M04 is unreachable the observation goes to an outbox and replays — a student's evaluation never fails because a downstream module is down.

**`spread` has exactly one definition:** `max − min`, integer, threshold ≥ 2. (σ and range disagree at N=3 on common cases: {2,2,4} is range 2 but σ ≈ 0.94. Range is interpretable to a rater — "two levels apart" — and robust at N=3.)

**Coverage is a scaffold *or* an independent measure, not both.** Once the NLI vector is in the evaluator's context, the score is conditioned on it. So: store `scaffold_used`, stratify the calibration fit on it, and get the clean measure from a **held-out slice with the scaffold withheld**.

**Cost control:** step 3 is where the money goes. **Drop the count, never the tier.** A single-evaluator run shows qualitative feedback **plus a scheduled re-score** — not a number — because the calibration was not fitted for it; the number appears when the overnight batch lands, and the copy says so.

### 13.4 Pairwise scoring for weakly-absolute dimensions **[S]** *(Phase 2)*
Communication and design quality resist absolute scoring — humans are far more consistent comparing two answers than assigning a number to one.
```
1. Sample comparators: 2 reference answers at known quality bands
   + optionally the candidate's own best prior answer, ANONYMISED
2. Model judges A vs B (order randomised and counterbalanced)
3. Fit Bradley–Terry over the comparison graph → latent quality θ_q  (PER ITEM)
```
Paper 1 includes the head-to-head: **absolute rubric scoring vs pairwise-derived scores, measured against human agreement.** A clean, useful result either way.

### 13.5 Calibration & human agreement **[S]**
- **Many-Facet Rasch Measurement (MFRM)** separates *candidate ability*, *item difficulty* and *rater severity* — this is what lets us claim the model is calibrated to a **corrected** human standard rather than to whichever raters we happened to recruit.
- Metrics: **QWK, Krippendorff's α, ECE, Brier**.
- **Phase-1 exit gate:** QWK ≥ 0.65 vs human mean on a held-out rubric set · 100% of scores carry ≥1 verbatim evidence span · p95 turn latency < 4 s (text) · every run replayable from its trace.
- Ablations for Paper 1: no-evidence · single-evaluator · no-calibration.

### 13.6 The display gate **[D]**
A number is displayed only if the calibration model for that `(dimension, round_type, ensemble_config)` exists and was fitted for that configuration. Otherwise: reasoning, no number. **Versioning:** a re-score inserts a new ledger entry with `supersedes`; the old one stays.

---

## M17 — Communication Coach

**Role.** Convert delivery signals and content scores into short drills built from **the student's own recordings**. It coaches structure and intelligibility, **never accent**.

### 17.1 The fused timeline **[D]**
```python
segments  = content_hits            # M13 key-point spans mapped to word timings
segments += filler_clusters         # ≥2 fillers within 4 s
segments += long_silences           # > 1.5 s
segments += repetition_windows      # self-similarity high, new-concept rate < 0.2
segments += self_corrections

best_content_moment = latest content_hit with the highest key-point weight
attention_risk      = start of the first repetition window lasting > 20 s, or 60 s,
                      whichever is earlier — ONLY IF content continues after it
```
> **`attention_risk` only fires when there is content after it.** A student who rambles at the *end* has a concision problem, not a "your best point was missed" problem. Firing the marker wrongly makes the whole timeline feel arbitrary.

### 17.2 Selecting what to coach **[D]**
```python
leverage = signal_severity            # distance from the student's OWN baseline
         × interview_impact_weight    # fixed table below
         × coachability               # how fast it moves with practice
         × (1 - recently_coached_decay)
```
| Signal | Impact weight | Coachability |
|---|---|---|
| structure / STAR completeness | 1.00 | high (2–3 sessions) |
| rambling / concision | 0.95 | high |
| ownership language | 0.80 | — |
| start lag | 0.70 | medium |
| filler density | 0.65 | high |
| pace | 0.50 | medium |
| monotone | 0.35 | low |
| gesture / presence | 0.20 | coaching-only anyway |

**Top 1 primary, next 2 secondary. Never more.**

### 17.3 Fairness rules in the coaching layer **[D]**
**Never a coaching target:** accent, native-likeness, "sounding professional", vocabulary "sophistication". Disability handling is explicit: declared conditions affecting speech suppress the corresponding signals entirely.

---

## M18 — Integrity & Anti-Impersonation

**Role.** Treat **collapse under probing** as the primary integrity signal — because a copied answer is fluent at depth 0 and empty at depth 2. Nothing auto-fails; every flag is evidence-linked and appealable.

### 18.1 Mode gating **[D]** — the first and most important rule
```
practice      : NO telemetry collected. No camera. No signals stored.
self_assessed : telemetry on; signals visible ONLY to the student; no attestation
proctored     : full signal set; consent required; attestation; shared with the cell
```
**Enforced at the collection layer** — in practice mode the client-side collectors are not even instantiated, so there is no data to leak.

### 18.2 The primary signal — probe collapse **[D]**
```python
if ladder.depth_0_score >= 3.5 and ladder.depth_2_score <= 1.0:
    gap = depth_0 - depth_2
    return Signal(kind="probe_collapse", severity="medium",
                  confidence=min(0.8, gap/4),
                  evidence=[quote(depth_0), quote(depth_2)])
```
> **This is the highest-precision signal available**, because it measures the thing that actually matters: *does the student understand what they said?* It cannot be defeated by hiding a phone, and it produces useful pedagogical information whether or not cheating occurred. A memorised answer looks the same — and that is worth flagging too, as a **learning** finding rather than an integrity one.

### 18.3 Supporting telemetry **[D+S]**

| Signal | Detection | Severity |
|---|---|---|
| `speaker_mismatch` | **ECAPA-TDNN** cosine vs session enrolment | high |
| `external_paste` | Editor paste, classified (M07 §7.4) | medium |
| `near_duplicate` | **MinHash** vs known model answers + public solutions | medium |
| `multi_face` | MediaPipe face count > 1 for > 3 s | medium |
| `focus_loss` | `visibilitychange`/`blur`, with duration | info/low/medium |
| `latency_anomaly` | z-score of TTFT vs personal baseline, conditioned on difficulty | low at z > 2.5 |
| `style_shift` | Register vs the student's other answers **in the same session** | low–medium |
| `reading_gaze` | Stable off-axis gaze > 2.5 s **during speech** | low |
| `face_absent` | No face > 10 s while speaking | low |

**Escalation rule:** no single signal above `low` produces any action other than a re-probe. **Escalation to human review requires two independent signal *kinds* at medium+ in the same session, or one `high` with good audio quality.**

### 18.4 Speaker consistency **[S]** — session-scoped by design
```
enrol : first 8 seconds of confirmed candidate speech IN THIS SESSION
        (not a global voiceprint — no cross-session biometric store)
check : rolling cosine of 3-second windows against the enrolment
gate  : suppress if SNR < 12 dB, diarisation uncertain, or a declared voice condition
flag  : sustained similarity below threshold > 6 s → "high"
```
> **We answer "did the same person speak throughout?" without ever storing a biometric identifier that could later identify them.**

### 18.5 Quality gating **[D]** — where the false positives die
```
multi_face       : suppressed if lighting poor, second face < 3 s, or at the frame edge
                   (a person walking past ≠ a collaborator)
speaker_mismatch : suppressed if SNR < 12 dB or the mic changed mid-session
reading_gaze     : suppressed without gaze calibration
latency_anomaly  : suppressed with < 3 prior sessions (no baseline)
style_shift      : suppressed with < 6 answers (nothing to compare)
focus_loss       : never escalates alone
```
**Every suppression is recorded with its reason, and suppression rate is a health metric** — if we suppress 60% of a signal, that signal is mostly noise and should be reconsidered.

### 18.6 The re-probe mechanism **[D]**
```
signal fires at turn N
  → schedule a variant question on the same concept for turn N+2..N+4
    (not immediately — that telegraphs the check)
  → asked naturally, in flow, with no indication
  → answered well  → resolution = "cleared_by_reprobe", severity drops to info
    answered badly → signal stands, AND is recorded as a genuine knowledge gap
```
**Useful either way** — which is the property that makes it ethical to run.

### 18.7 Bands, disclosure and appeal **[D]**
```
band = clean | minor_anomalies | review_recommended | strong_anomalies
disclosure : ALWAYS to the student, with full evidence, before or at the same time
             as any institutional sharing. Never a report the student can't see.
appeal     : one click; free text; human review within 2 working days; outcome
             shown with the reviewer's note
```

---

# Part V — Synthesis (M15–M16, M19)

---

## M15 — Company Guider

**Role.** Assemble per-company briefs from verified student submissions, placement-cell archives, official sources and an allowlisted crawl. **Every rendered fact carries a source, a retrieval date and a corroboration count; single-sourced facts are visually segregated.**

### 15.1 Trust is a function of `source_type × block` **[D]** — not a per-source scalar

> A careers page is *excellent* evidence about office locations and *near-worthless* evidence about interview difficulty. One trust number per source cannot express that.

| Block | Official | Cell archive | Student ≤12 mo | Student 12–24 mo | Web |
|---|---|---|---|---|---|
| `eligibility` | **0.95** | **1.00** | 0.55 | 0.35 | 0.30 |
| `locations` | **0.95** | 0.70 | 0.45 | 0.30 | 0.40 |
| `products` / `tech_stack` | **0.95** | 0.50 | 0.40 | 0.25 | 0.40 |
| `compensation` | 0.70 | **1.00** | 0.85 | 0.50 | **never ingested** |
| `process` | 0.40 | **0.95** | **0.90** | 0.60 | 0.30 |
| `technical` (difficulty) | 0.10 | 0.60 | **0.90** | 0.60 | 0.25 |
| `questions_tech` / `questions_hr` | 0.10 | 0.70 | **0.95** | 0.65 | 0.35 |
| `culture` / `growth` | 0.30 † | 0.40 | **0.85** | 0.55 | 0.20 |

† Official claims about culture and growth are stored with `stance="company_stated"` — strong evidence about what the company *asserts*, weak evidence about reality. They can never render as a verified fact, only as **"Company says"** beside **"Students report"**.

**Two invariants:** web can never alone produce a `confirmed` claim, in any block; web is never ingested into `compensation` at all.

### 15.2 V1 renders structured claims — with **no generated prose** **[D]**

The original design routed every fact block through *claim → LLM prose → char spans → fact links → NLI entailment check → regenerate on failure → fall back to a bulleted list.* That whole chain exists to make generated prose safe. **But if the fallback is acceptable, and the fallback is cheaper, faster, and has zero fabrication surface — then the fallback is the product.**

```
🧭 THE PROCESS                          confirmed · 11 reports
1. Written coding test    3 hr    pen and paper, 5 problems
2. Advanced programming   3 hr    on machine, C, no internet
3. Technical interview    45 min
4. HR interview           20 min
ⓘ 11 students · this campus · Aug 2024 – Jan 2025    [ sources ]
```
Structured **+** sourced **+** dated. **No sentence on that block was written by a model, so no sentence on that block can be fabricated.** What this deletes: prose generation, fact-link schema validation, the entailment post-check, the regenerate path, and all their latency and cost. What it keeps: everything that decides *which* claims are true enough to show.

### 15.3 Likely-question ranking **[D]**
```
score = 0.35 · frequency_in_corpus
      + 0.25 · recency_weight            exp(-months/12)
      + 0.15 · source_trust
      + 0.15 · role_match
      + 0.10 · (1 + gap_severity_for_this_candidate)
```
> **The last term is what makes it *our* product:** the questions you're least ready for surface first. A static list is a blog post; this is a study plan.

### 15.4 Preparation — the profile run against the company **[D]**
```
company topic mix (corpus)  ×  candidate θ (M04)  →  per-topic coverage comparison
                            →  coverage bars + named weakest topic + START HERE
                            →  M16 (plan) · M06 (mock) · M10 (aptitude drill)
```
**The student profile is not maintained here** — M04 owns it; a second copy would guarantee drift.

**Why coverage bars in V1 and a single readiness number only later:** *"62% ready"* is the most memorable thing on the page and the least defensible — it invites a student to stop preparing at 80% or panic at 40%, on the strength of a model fitted to eleven reports. **Coverage bars carry the same information, name the actual gap, and cannot be over-trusted in the same way.** The readiness estimate is promoted only when the corpus supports it, behind a confidence band, and still suppressed at `data_sufficiency == "thin"`.

---

## M16 — Counselor, Study Plan & Readiness Forecast

**Role.** Read the longitudinal record to detect plateaus and regressions, walk the prerequisite graph to locate the *real* bottleneck, distinguish **"doesn't know it" from "can't say it" from "falls apart under pressure"**, and issue at most three grounded actions.

### 16.1 The diagnosis is computed, not generated **[D]**
```python
def diagnose(candidate) -> Diagnosis:
    trends     = compute_trends(candidate)                  # §16.2
    bottleneck = find_bottleneck(candidate)                 # M04 §4.6
    kinds  = detect_knowledge_gaps(...)  + detect_articulation_gaps(...)
           + detect_composure_gaps(...)  + detect_coverage_gaps(...)
           + detect_strategy_gaps(...)   + trend_alerts(trends)
    kinds  = rank_by_leverage(kinds)
    positive = find_whats_working(trends)                   # REQUIRED
    actions  = [action_for(k) for k in kinds[:3]]
    return phrase(...)     # ONLY NOW does a model get involved: phrasing, not deciding
```
`phrase()` receives the computed findings **plus the evidence quotes**, is instructed that it may not add findings, and **a post-check asserts every sentence maps to a finding.**

### 16.2 Trend, plateau and regression detection **[S]**
```python
if n_points < 4 or span_days < 14: return "insufficient_data"

fit = curve_fit(power_law, n_practice, scores)    # score ≈ a - b·n^(-c)
slope_recent = derivative at the last point

cps = pelt_changepoints(scores, penalty=tuned_on_holdout)      # PELT / `ruptures`
significant = [cp for cp in cps if p_value(cp) < 0.05 and |magnitude| > 0.4]

state = "regressing" if a significant down-changepoint in the last 21 days
        "plateau"    if |slope_recent| < 0.05/week AND ≥3 sessions in window
                        AND span ≥ 28 days
        "volatile"   if residual variance > threshold   (don't call a trend)
        "improving"  if slope_recent > 0.1/week
```
**Plateau requires practice volume.** A student who did nothing for a month has not plateaued — they've been busy, and the copy differs accordingly. **Alert cooldown: the same alert fires at most once per 21 days per concept** — nagging destroys credibility.

### 16.3 The four diagnostic engines **[D]**

**(b) Articulation gap — knows it but can't say it** (needs ≥2 signals):
```
hint_lift high     : one hint moves them wrong → right ≥60% of the time
break_depth deep   : reaches L3+ before failing (understands, loses the thread)
delivery poor      : structure low, ramble detector firing, TTFT high
code-vs-talk gap   : coding correctness high, verbal explanation low
→ intervention: M17 communication drills, NOT more DSA
```
> **This diagnosis is enormously valuable and almost nobody makes it.** A student told to "practise more DP" when their DP is fine but *unspeakable* will practise for a month and not improve.

**(c) Composure gap — falls apart under pressure:**
```
fragility = mean_score(practice, matched difficulty)
          - mean_score(final_boss / real_drive, matched difficulty)
signals: fragility > 0.8 levels · TTFT +60% under timer
         · disfluency +50% under timer · accuracy drops on items solved untimed
→ intervention: graded exposure — timed drills at increasing pressure, NOT more content
```

**(d) Leverage ranking:**
```
leverage = (concepts_unblocked × weight_in_target_roles) / estimated_hours_to_close
         × urgency(days_to_nearest_drive)
         × (1 - recently_recommended_and_ignored × 0.5)
```
The last factor prevents repeating ignored advice at full volume; instead the **kind** of suggestion changes (a 10-minute drill instead of a 40-minute one).

### 16.4 Study plan generation **[D]**
```
1. Horizon = min(next drive date, 42 days)
2. Mode:  >21 days → build (fix root causes)
          7–21     → focused (bottleneck + format familiarity)
          <7       → triage (highest-EV only; SAY SO explicitly)
3. Capacity = student-stated weekly minutes
4. Order by prerequisite topology, then leverage
5. INTERLEAVE: no more than 2 consecutive items on the same concept — with a
   one-line explanation, because it feels random otherwise
6. Inject FSRS reviews as REAL interview questions, not flashcards
7. Backward-schedule from the drive: format familiarity in the final 3 days,
   never new content
8. Every item is a DEEP LINK that runs something
```
**Triage copy is different and it matters:** *"Your drive is in 4 days. We're not fixing recursion properly in 4 days, so we're not going to try. Their round 1 is aptitude, you've never done one, and that's where people get cut. Do two sections. Then one mock in their format. That's it."*

### 16.5 Spaced repetition **[S]**
**FSRS** — state per `(candidate, concept)`: `{stability, difficulty, due_at}`, updated on every scored observation. Chosen over SM-2 because it fits real review data better and has a clean open implementation. **Reviews are injected into the next mock as genuine interview questions — retrieval practice in the target format.**

### 16.6 Readiness forecast **[S]**
```
Bayesian hierarchical growth model:
  score_ij ~ Normal(a_i - b_i · n_ij^(-c), σ)
  a_i, b_i, c ~ population priors (partial pooling across the cohort)
  → a student with 4 sessions BORROWS STRENGTH from the cohort instead of
    extrapolating nonsense from 4 points

ready_date = first date where P(score ≥ bar) > 0.5, given planned practice volume
report p10 / p50 / p90 as a RANGE
```

**Display gate (FR-16.14):**
```
displayable = (n_sessions ≥ 6)
            AND (rubric versions compatible across the window)
            AND (forecast_validated == True)      # Phase 4, against real outcomes
```
> Until validated, the chart is labelled **"practice trajectory"** and **no date is shown. We do not ship a prediction we have not measured.**

---

## M19 — Reports, Evidence Ledger & Dashboards

**Role.** Render the student, placement-cell and research views from **one append-only evidence ledger**, so there is one truth about why any number is what it is.

### 19.1 The evidence ledger **[D]**

Every module writes here and nothing else reads elsewhere:
```
M13 → dimension_score entries with evidence spans     M4  → mastery_delta entries
M12 → delivery_signal entries with timestamps         M6  → break_point entries
M2  → coverage entries per requirement                M18 → integrity_signal entries
M10 → oa_score entries                                M14 → gd_metric entries
```

**Append-only.** A re-score inserts a new row with `supersedes` pointing back; the old one stays. **This is what makes "we re-scored under rubric v2.1" honestly displayable, and what makes the whole thing auditable in a viva.**

```sql
CREATE TABLE evidence_ledger (
  id UUID PRIMARY KEY, candidate_id UUID NOT NULL, session_id UUID NOT NULL,
  turn_id UUID, claim_kind TEXT NOT NULL, claim_key TEXT NOT NULL,
  value_num REAL, value_text TEXT,
  evidence JSONB NOT NULL, versions JSONB NOT NULL,
  computed_at TIMESTAMPTZ NOT NULL, superseded_by UUID REFERENCES evidence_ledger(id));
CREATE INDEX ON evidence_ledger (session_id, claim_kind) WHERE superseded_by IS NULL;
```

### 19.2 Selecting "the one line" **[D]**
```python
cost = (4 - score)                           # how much was lost
     * rubric.weight[dim]
     * requirement_weight(turn)              # did the JD care?
     * (1 + 0.5 * repeat_offence(concept))   # again?
     * (1.3 if turn.is_break_point else 1.0)
best = max(candidates)
# Guard: the quote must be a real sentence a human would recognise
if len(best.span.quote) < 15 or is_filler_only(best.span.quote):
    best = next_best_with_valid_quote(candidates)
```
> **The guard matters.** "Um." is technically the worst moment and a useless thing to show someone.

**When the session went well the section flips** to *"The line that won you the most"* — same machinery, opposite selection. It matters for students who are doing fine and would otherwise get a report that manufactures a problem.

### 19.3 Cohort aggregation **[D]** — k-anonymity in the view, not the UI
```sql
CREATE MATERIALIZED VIEW cohort_concept_mastery AS
SELECT cohort_id, concept_id, count(*) AS n,
       avg(theta) FILTER (WHERE n_observations >= 2) AS mean_theta,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY theta) AS median_theta,
       count(*) FILTER (WHERE theta < bar) AS below_bar
FROM concept_mastery JOIN enrollments USING (candidate_id)
GROUP BY cohort_id, concept_id
HAVING count(*) >= 20;            -- k-anonymity enforced HERE, not in the UI
```

**Every dashboard block must produce an `ActionableInsight` or it does not render:**
```
"one intervention away" : within 0.4 logits of the bar on ≥1 target company,
                          clustered by shared weak concept
"dormant"               : no session in 21 days, registered > 30 days
"coverage gap"          : never attempted a round type their target company uses
"declining"             : significant negative changepoint in the last 21 days
```

---

# Appendix A — Named-algorithm index

| Method | Where | Purpose |
|---|---|---|
| **IRT 2PL / GRM (Samejima) / 3PL** | M04 §4.2, M05 §5.4 | Ability posterior; item calibration |
| **Grid-quadrature posterior** (61-point, θ ∈ [−4.5, 4.5], trapezoidal) | M04 §4.2 | θ̂ and SE |
| **Bayesian Knowledge Tracing** | M04 §4.3 | Display-only companion, global priors |
| **MML / EM estimation** (`girth`, `py-irt`) | M05 §5.4 | Item parameters at n ≥ 30 |
| **Elo rating** (K = 32→16) | M05 §5.4 | Provisional item *location* at n < 30 |
| **Fisher information maximisation** | M05 §5.5 | CAT item selection |
| **Sympson–Hetter exposure control** | M05 §5.5 | Item overexposure, target 0.25 |
| **Weighted Penalty Model** | M05 §5.5 | Content balance vs information |
| **Bradley–Terry** | M13 §13.4 | Pairwise → latent quality |
| **Many-Facet Rasch (MFRM)** | M13 §13.5 | Separate ability / difficulty / rater severity |
| **QWK · Krippendorff α · ECE · Brier** | M13 §13.5 | Human agreement + calibration |
| **NLI entailment (DeBERTa-v3-MNLI)** | M13 §13.3, M05 G2 | Key-point coverage; answerability gate |
| **PELT changepoint detection** (`ruptures`) | M16 §16.2 | Regression/plateau detection |
| **Power law of practice** (`a − b·n^(−c)`) | M16 §16.2, §16.6 | Learning curve fit |
| **Bayesian hierarchical growth model** | M16 §16.6 | Readiness forecast with partial pooling |
| **FSRS** | M16 §16.5 | Spaced repetition scheduling |
| **MinHash + LSH** (`datasketch`, 128 perms) | M03 §3.5, M18 §18.3 | Code/answer near-duplicate detection |
| **SimHash blocking + cross-encoder** | M05 G4 | Item uniqueness |
| **AST / tree-sitter static analysis** | M03 §3.6–7, M07 §7.2, M09 §9.1–2 | Structure, complexity, methodology detectors |
| **Log-log regression** (`log t = k log n + c`) | M07 §7.2 | Empirical complexity, R² > 0.9 gate |
| **`sympy` symbolic verification** | M09 §9.4 | Derivation checking before rubric |
| **Greedy + ILP (`pulp`)** | M02 §2.5 | Question-budget allocation |
| **Topological sort over prerequisites** | M04 §4.4, M16 §16.4 | Propagation, plan ordering |
| **Silero VAD** | M11 §11.1 | Endpointing |
| **WhisperX forced alignment** | M12 §12.1 | Word-level timestamps |
| **openSMILE eGeMAPSv02 / Praat** | M12 §12.1 | Prosody |
| **Switchboard disfluency tagger (BERT)** | M12 §12.2 | Reparandum/interregnum/repair |
| **Entity grid coherence** | M12 §12.3 | Discourse coherence |
| **MTLD** | M12 §12.3 | Lexical diversity |
| **MediaPipe Face/Pose Landmarker** | M12 §12.4 | Visual channel, 15 fps, in-browser |
| **PnP head-pose solve** | M12 §12.4 | Yaw/pitch/roll |
| **LightGBM late fusion + SHAP** | M12 §12.6 | Delivery sub-scores + per-channel attribution |
| **MulT cross-modal transformer** | M12 §12.6 | Paper 4 comparison arm |
| **ECAPA-TDNN speaker embedding** | M18 §18.4 | Session-scoped speaker consistency |
| **Gini coefficient** | M14 §14.3 | Room-level floor distribution |
| **DKT / SAKT** (`pyKT`, `EduKTM`) | M04, Phase 4 | Benchmark comparison on ASSISTments / EdNet |

---

# Appendix B — Algorithms → research claims

| Paper | Core claim | The algorithms that carry it |
|---|---|---|
| **1** — Calibrated, evidence-grounded LLM evaluation | Evidence-forcing + ensemble + calibration moves LLM–human agreement from "unusable" to "operationally comparable to a second human rater" | M13 §13.1 blind projection · §13.2 span verification · §13.3 heterogeneous ensemble + adjudication · §13.4 Bradley–Terry · §13.5 MFRM + QWK/α/ECE/Brier. **Ablations: no-evidence, single-evaluator, no-calibration.** |
| **2** — Adaptive questioning via IRT/CAT over a concept graph | CAT + prerequisite traversal reaches equal-precision ability estimates in materially fewer items than fixed-form, and finds the break point faster | M05 §5.4 calibration lifecycle · §5.5 constrained max-information + Sympson–Hetter · M04 §4.2 GRM posterior · §4.4 asymmetric propagation. **Evidence: SEM curves, simulated + live, exposure/overlap stats.** |
| **3** — Bias audit of multimodal scoring | A counterfactual + subgroup audit across name-coded gender, accent/fluency and camera conditions, with the mitigation that actually moved the needle | M13 §13.1 blind projection (the mitigation under test) · M12 §12.7 step 4 fairness gate · counterfactual name/voice swaps; statistical parity difference, equalised-odds gap, disparate-impact ratio. **Pre-registered analysis plan.** |
| **4** *(stretch)* — What each modality contributes | Most predictive signal is content + prosody; visual presence adds little beyond engagement continuity | M12 §12.6 late fusion vs MulT · full ablation grid · SHAP per-channel contribution |
| **5** *(stretch)* — Contribution vs domination in GD | A metric combining novelty, floor dynamics and uptake ranks participants closer to human moderators than speaking time does | M14 §14.2 discourse graph · §14.3 `domination_index` with the `(1 − uptake_ratio)` factor · Gini baseline |

**Released artifacts:** `IIB-Bench` (anonymised, consented Indian-campus interview Q&A with multi-rater rubric labels, evidence spans and IRT item parameters) and `mnemos-eval` (the open rubric/evidence/calibration harness, Inspect-compatible).

---

# Appendix C — Where this design is weakest

State these before they are asked. Each is a real limitation with a stated plan, not a hole.

| # | Weakness | Current position |
|---|---|---|
| 1 | **Item calibration volume.** 8,000 responses over a 1,000+ item bank is <7 per item — that calibrates nothing. | Designate ~**60 anchor items** routed into every session and calibrate those properly; report everything else as operating on authored priors. Changes the pilot to **more sessions per student, not more students**. |
| 2 | **Ontology correctness is unverified.** A reversed prerequisite edge silently inverts the bottleneck query and nothing looks abnormal. | AC-4.9 faculty edge-by-edge review gates Phase-1 exit. **Currently stalled — the cheapest unblocking action available.** The file carries `reviewed: false` and the API reports it as a draft. |
| 3 | **Knowledge-tracing comparison is underpowered in-house.** | Run DKT/SAKT primarily on **public benchmarks**; our cohort is a descriptive replication with bootstrap CIs and an explicit power statement, never an adoption decision. |
| 4 | **Multimodal visual signals will mostly fail the validity protocol in Year 1.** | Expected and planned for: they ship as `disposition="coaching"`, never as points. **Publishing that is the honest result.** |
| 5 | **Readiness forecast is unvalidated until real outcomes exist.** | Gated off entirely (`forecast_validated`); labelled "practice trajectory", no date shown. |
| 6 | **Local dependence** within a session inflates precision. | Effective count capped at 3 per concept per session for SE purposes, and the cap is reported. |
| 7 | **Evidence-span repair could silently alter a student's words.** | The artifact is the truth: repair overwrites `quote` from the artifact, sets `repaired=True`, and a rising repair rate is monitored as a prompt-drift signal. |
| 8 | **Golden sets for M01/M02 do not exist yet.** | AC-1.3 (F1 ≥ 0.90) and AC-2.3 (F1 ≥ 0.85) are uncomputable until real resumes and JDs arrive. **Blocking data dependency, ethics-gated.** |

---

## Source of truth

| Content | Written spec |
|---|---|
| Per-module internals, parameters, pseudocode | [`plan_in_depth/M01…M19`](plan_in_depth/) §6 of each file |
| Pre-implementation reviews (where a spec was corrected) | [`plan_in_depth/M04_REVIEW.md`](plan_in_depth/M04_REVIEW.md), [`M05_REVIEW.md`](plan_in_depth/M05_REVIEW.md), [`M13_REVIEW.md`](plan_in_depth/M13_REVIEW.md) |
| Architecture, agent registry, budgets, model roster | [`AI_Interviewer_Master_Plan.md`](AI_Interviewer_Master_Plan.md) §24–§49 |
| Research plan and target venues | [`AI_Interviewer_Master_Plan.md`](AI_Interviewer_Master_Plan.md) §7 |
| Diagrams (architecture, DFD, ER, sequence, ML pipelines) | [`sys_design/`](sys_design/) |
| Data and access requirements per module | [`Data_Requirements_Module_Wise.md`](Data_Requirements_Module_Wise.md) |

**If this document and a module spec disagree, the spec wins — then fix this document.**
