# Algorithms

Every method the nineteen modules use, in one place, written to be read while you build
slides rather than while you write code. Parameters, rationale and pseudocode stay in the
module specs under `plan_in_depth/`.

**Numbers in backticks are real.** They come from a spec or from running code, and a panel
can ask where they came from.

Where a method has a closed form, it is written out in full in a block you can lift
straight onto a slide. [`algorithm_atlas.html`](algorithm_atlas.html) renders the same
formulas with the design argument beside each one — *why this and not the obvious
alternative*, and what breaks without it. That is the better thing to read the night
before a viva; this is the better thing to have open while building the deck.

---

## Status, so that no slide overclaims

| Module | State at Q1 close |
|---|---|
| Platform_Core, M04, M05, M13, M15 | Running, tested, acceptance gates passing |
| M01, M02 | Ingestion spine only — a fraction of each specification |
| M03, M06–M12, M14, M16–M19 | Specified, not started |

For the five working modules the design below and the code are the same thing. For the
rest it is a plan with a signature on it. Say "designed" out loud when a slide quotes one.

## Using this while making the deck

The five parts map to the natural acts of a talk. Inside a module, **bold** terms are the
named, citable methods — those are what goes on the slide. Everything unbolded is what you
say over it.

The question a panel always asks is *how much of this is just an LLM?* That has its own
table at the bottom. Put that table on a slide.

---

## The five platform rules

These hold everywhere, and together they are the argument that this is a system rather
than a collection of prompts.

1. Control flow is a **supervised state machine** (LangGraph) with Pydantic contracts on
   every edge. No agent decides what runs next.
2. One checkpointed `SessionState`. Agents read typed projections of it, never the whole
   thing.
3. Every write goes through a single `record()` function keyed by a `uuid5` content hash,
   so a retry cannot double-count.
4. Missing input narrows the scope of the assessment. It is never scored as zero.
5. A number reaches the screen only if it cites a verbatim span that still matches the
   frozen artifact.

Rule 5 is the one to dwell on. The rest is ordinary engineering; that rule is what makes
the output auditable rather than merely plausible.

---

# Part 1 — Before the interview

## M01 — Resume ingestion and claim extraction
*Turns a resume into claims, each pinned to a character offset in the original file.*

Intake is layout-aware: PDF or DOCX into a text layer plus layout boxes, then column
detection to recover reading order. Sections are found by **seven-heuristic scoring** —
font-size z-score above `1.0`, bold, caps, fewer than five words, and a heading lexicon of
about `120` variants. An LLM segmentation pass runs only when mean confidence falls below
`0.6`, which on an ordinary resume never happens.

Skills normalise through a **four-stage cascade**: exact alias, then rapidfuzz WRatio
`≥ 92`, then embedding nearest-neighbour at cosine `≥ 0.86`, then an unmapped queue that a
human drains. Tokens of two characters or fewer match exactly and nothing else — "R", "Go"
and "C" are the reason.

Claims come out of bullet segmentation, verb-lexicon typing and a batched LLM pass, and
every one is **span-verified**: verbatim offset match, then fuzzy repair, then the claim is
dropped. A claim that cannot be pointed at does not exist.

Each surviving claim is then scored for **defensibility**, and this one is worth writing
out because the decomposition is the argument:

```
specificity   = clamp(0.30·tech + 0.25·quantifier + 0.20·scope + 0.15·method
                      + 0.10·(1 − genericness))
verifiability = 1.00 repo · 0.70 url · 0.60 publication · 0.40 named_org · 0.10 floor
ownership     = 1.0 "I" · 0.5 "we" + role · 0.3 "we" · 0.15 passive
recency       = exp(−months / 24)

risk = prominence · (1 − 0.40·specificity − 0.30·verifiability
                       − 0.20·ownership − 0.10·recency)

prominence = 0.5·(1 − vertical_pos) + 0.3·section_weight + 0.2·is_first_bullet
```

Five named factors rather than one confidence number, because each weight then has to be
argued on its own — and because "vague" and "unverifiable" are different failures that
need different advice. `prominence` is there for a plainer reason: a woolly bullet at the
top of page one is a different risk from the same bullet buried on page two, and the
probe budget should follow what an interviewer actually reads first.

Every claim then gets a **four-depth probe ladder**: what, how, why, what-if.

Red flags are a rule list with no model call anywhere near them, because a false accusation
produced by a hallucination is not recoverable. PII is extracted into a separate encrypted
table and stripped before anything is sent to a model.

## M02 — JD parser and coverage planner
*Turns a job description into a question budget.*

Normalisation is boilerplate-strip rules and an admin/role split, hashed for a cache key.
Requirements come from a structured-output call with four few-shot examples. The
**disjunction merge** that follows is regex over the model's groups, catching `X/Y`, "any
one of" and "either … or" — models split those inconsistently, and a disjunction scored as
two requirements double-counts the candidate's gap.

**Archetype matching** is embedding cosine against about `24` role archetypes with a
top-1/top-2 margin check. If a JD yields fewer than `5` requirements the archetype backfills
up to `8`. Thin JDs are common, and a thin JD should not produce a thin interview.

Requirement weight is a normalised product of five factors, and gap severity is built on
top of the M04 posterior:

```
weight       = (necessity · position_w · repetition_w · emphasis_w · source_w) / Σ(all raw)
position_w   = 1 − 0.4·(first_mention_idx / length)
repetition_w = min(1, 0.6 + 0.2·(count − 1))

confidence = 1 − mean(SE)
severity   = weight · (1 − mastery) · confidence_discount
             not_measured → severity = weight · 0.6
```

That last line is a fairness rule wearing a formula's clothes. A requirement nobody has
been tested on must not render as a confirmed weakness, so it is discounted rather than
scored as ignorance.

The one worth a slide is **budget allocation**:

```
maximise  Σ severityᵢ · log(1 + qᵢ)
subject to  Σ qᵢ · timeᵢ ≤ total_minutes,   1 ≤ qᵢ ≤ 4
```

Greedy by marginal value per minute solves it; an ILP via `pulp` is the fallback when the
caps bind badly. The `log` is the entire point. A linear objective would spend the whole
budget on the single worst gap, and the plan would stop looking human-designed — it would
be nine DBMS questions in a row.

Coverage itself is a ledger state machine: `asked` → `scored`.

## M03 — GitHub analyzer and authorship forensics
*Works out how much of a repository the candidate actually wrote, then asks about the
decisions inside it.*

Repositories are ranked heuristically and cloned into a sandbox under size and time caps.
**Contribution** is deliberately reported as an interval, never a figure:

```
additions_share = Σ(candidate additions) / Σ(all additions)
blame_share     = lines surviving at HEAD / total
range           = [min, max] of the two, widened ±5%
                  the two disagree by > 30%  →  "unclear", no number shown
```

Git history rarely yields one honest "percent authored" across merges and refactors, and
authorship is too sensitive a thing to assert with false precision. **Cadence** is a rule
over commit time windows: single_dump, bursty, steady, unknown.

**MinHash + LSH** (`datasketch`, `128` permutations, 5-token shingles) against a signature
corpus feeds `authored_confidence` and nothing else. It never blocks a question, never
produces an accusation, and never reaches the student.

Architecture is AST or tree-sitter into a `networkx` module graph, with exactly one bounded
LLM pass over the result. **Eleven rule detectors** find the decisions worth asking about —
magic constants, hyperparameters, data splits, concurrency, caching, security and five more.
They then compete on interest:

```
interest = 0.30·kind_weight + 0.25·authored_confidence + 0.20·centrality
         + 0.15·(1 − has_comment) + 0.10·resume_link
```

`authored_confidence` carries a quarter of the weight for a specific reason: without it the
interview can end up interrogating code the student pasted in. The top `12` survive, with at
most `3` per file and at least `3` distinct kinds, so a session cannot collapse into twelve
questions about one file.

Questions use the same four-depth ladder as M01 with a mandatory `file:line` citation. A
question that cannot cite a line is not asked.

---

# Part 2 — The adaptive loop

This is the research contribution. If the deck has one technical deep-dive, it is these two
modules.

## M04 — Skill graph and memory core
*The number that moves is a posterior over ability, not a running average.*

The estimator is **item response theory**. Rubric answers are ordinal, so the workhorse is
Samejima's **graded response model**; binary items use **2PL**, multiple-choice uses **3PL**
with a guessing floor.

```
2PL   P(correct | θ) = 1 / (1 + exp(−a(θ − b)))
GRM   P(X ≥ k | θ)   = 1 / (1 + exp(−a(θ − bₖ)))
      P(X = k | θ)   = P(X ≥ k) − P(X ≥ k+1)

θ̂ = E[θ | x],  SE = sd[θ | x]   on a 61-point grid, θ ∈ [−4.5, 4.5], clamped to [−4, 4]
```

No sampler, no optimiser — sixty-one numbers per concept, which is why it runs inside a
turn. GRM is the choice that matters: collapsing a 0–4 rubric to right/wrong throws away
most of the information in the score and biases the fitted difficulty.

Four corrections sit on top, and they are the part that is actually novel:

- Repeated questions on one concept stop counting after `3` per session
  (**local dependence**).
- Weak evidence is tempered before it enters the likelihood: `logL_eff = w·logL`, `w ≤ 1`.
- An item whose own difficulty is uncertain is attenuated:
  `a_eff = a / √(1 + a²·se_b²)`.
- Time widens variance but never moves the estimate:
  `se_eff = √min(se² + 0.45²·(days/90), 1.5²)`, with a forced retest once
  `se_eff ≥ 0.55` or `days ≥ 120`.

That last one matters more than it looks. Forgetting makes you less *sure* what someone
knows; it does not make them worse. Most systems decay the score, and that is wrong — and
without the drift at all, a "mastered" badge earned six months ago stays trusted forever
and nothing ever triggers a re-check.

**Prerequisite propagation** is a damped graph walk over the concept graph, and its
asymmetry is the fairness property:

```
success  Δ = damping^hop · strength · 0.15 · (outcome − 0.5)
             prerequisite θ  +=  min(Δ, 0.20)

failure  se_factor = 1 + damping^hop · strength · 0.25
             descendant SE widens;  θ unchanged
```

Damping is `0.3`, at most `2` hops, clamped both per-update and over a lifetime. Symmetric
propagation would let one bad answer quietly drag down concepts that were never tested;
this way a failure can only ever say *we know less than we thought*.

**Bayesian Knowledge Tracing** runs alongside as a display-only companion — global priors,
`P(T)=0` within a session, computed on read and never persisted:

```
right   P(L|obs) = P(L)(1−P(S)) / [P(L)(1−P(S)) + (1−P(L))P(G)]
wrong   P(L|obs) = P(L)P(S)     / [P(L)P(S)     + (1−P(L))(1−P(G))]
then    P(L) ← P(L|obs) + (1 − P(L|obs))·P(T)
```

It exists because a logit reads clearly to a psychometrician and to nobody else. BKT gives
the student a mastery curve that visibly climbs.

**Bottleneck queries** are a graph query rather than a model — `blocks_count ≥ 2`, mastery
below `0.45`, not foundational. Memory splits three ways: episodic rows that are immutable,
semantic knowledge distilled nightly, and a working snapshot for the session.

*If asked why not a running average:* because an average cannot tell you when to stop
asking. SE can.

## M05 — Question intelligence: bank, IRT, CAT
*Where a question's difficulty comes from, and which question gets asked next.*

**Grounding priority** is a fixed order and it is not negotiable: repo decision, then resume
claim, then JD requirement, then company pattern, then synthetic. Synthetic is last because
it is the only one that is not about this candidate.

Five gates, every generated question, all five must pass:

| Gate | What it does |
|---|---|
| G1 Schema | Pydantic validation |
| G2 Answerability | An independent model answers it; NLI entailment must cover `≥ 70%` of key points |
| G3 Reference correctness | A third model plus retrieval fact-check; disagreement goes to a human queue |
| G4 Uniqueness | SimHash blocking at Hamming `≤ 6`, then a cross-encoder; `≥ 0.92` is rejected |
| G5 Style and safety | Rule list plus a cheap classifier |

Calibration is staged by how many responses an item has, because you cannot fit IRT
parameters to four answers:

- **`n = 0`** — a versioned difficulty-band-to-logit table, SE fixed at `1.2`.
- **`n < 30`** — **Elo**, location only:
  `R_item ← R_item + K·(expected − actual)`, `K = 32` dropping to `16` after ten
  responses, converted by `b̄ = (R_item − 1500)/173.7`. Phase 1 is entirely cold start,
  so without this there is no difficulty to evaluate information against at all.
- **`n ≥ 30`** — **marginal maximum likelihood / EM** nightly via `girth` or `py-irt`. Real
  parameters at last.

Before MML there is a spacing prior, `b_k = b̄ + δ_k` from a per-round-type table, with
discrimination held at its prior value.

**Item selection** is one line, and it is the line to put on the slide:

```
score = info(θ) · (1 + 0.8·coverage_gain) · concept_pen · recency_pen · exposure_gate
```

Fisher information alone would maximise precision on one topic and never touch a
JD-required one, so the coverage term is what makes selection behave like an interviewer
working through a checklist. The **Sympson–Hetter** gate administers item *i* with
probability `kᵢ`, updated nightly toward a maximum exposure of `0.25` — without it, the
single most informative item at a given θ gets asked to nearly everyone, and the bank's
best items are the first to leak.

Stopping is `SE < 0.30`, subject to the coverage floor — and the floor wins. An interview
that skipped a must-have requirement is not finished, however precise the estimate is.

An item is flagged drifted when the shift in difficulty exceeds `2·se_b`, and flagged for
rewrite when discrimination falls below `0.4`.

---

# Part 3 — The interview surfaces

Six ways to be interviewed. They share the platform, the estimator and the evaluator, and
differ only in what the candidate is doing while being watched.

## M06 — Mock interview engine
*Builds the plan, runs the turn loop, decides when to dig.*

The plan is an archetype template intersected with the available modalities and the current
coverage needs, with minutes proportional to coverage weight and a minimum viable floor per
round.

The turn loop splits **hot path from off path**: the probe decision has to return in about
`1.1 s`, while evaluation is queued and runs behind it. Nobody waits for a rubric.

The **six-rung probe ladder** is the module's real contribution — clarify, deepen,
mechanism, counterfactual, steelman, transfer. What gets recorded is `break_depth`, the rung
at which the candidate stops being able to go deeper, and that number is more informative
than the score.

**Steelman probes** assert something deliberately false, flag it internally, and score the
push-back. Agreement with a false premise is the signal.

Re-planning happens only at round boundaries, from a trigger table, at most twice a session.

## M07 — Live coding surface and auto-judge
*Watches how the code got written, not just whether it passes.*

- **Trace capture** — client-side event coalescing, flushed on idle, count, run and unload
  (`sendBeacon`).
- **Trace metrics** — approach-change detection, phase segmentation from AST snapshots,
  and the thrash score:
  `Σ(deletes on lines edited ≥ 3 times) / total_edits`. Raw edit count cannot separate
  steady iteration from flailing; restricting to lines touched repeatedly can.
- **Static complexity** — AST and tree-sitter: loop nesting depth, recurrence detection,
  containment checks, and a table of known library complexities.
- **Empirical complexity** — log-log regression `log t = k·log n + c` over
  `n ∈ {100…1600}`, classified only when `R² > 0.9`. Below that it declines to answer.
- **Narration alignment** — 15-second windows, `cosine(utterance_concepts, edit_concepts)`
  aligned above `0.45`, reported as `aligned_windows / windows_with_edits`. This is what
  separates thinking aloud from narrating after the fact.
- **Paste classification** — length plus scaffold / internal / external match rules.

## M08 — System design canvas
*The candidate draws a diagram; the system reads it as a graph.*

Output is a typed graph, never an image — a photographed whiteboard goes through vision into
that same graph. About `35` deterministic graph rules find the problems: SPOF path analysis,
`db_no_replica`, `unbounded_queue`, `sync_chain_depth`, `no_partition_key` and the rest.

The probe is always the highest-severity unaddressed finding for the current phase, and
credit records whether the candidate raised it **proactively or only when prompted**. That
distinction is most of the score.

## M09 — ML and research viva
*Reads the student's own ML project and asks what a supervisor would ask.*

**Sophistication tiering** scores the project's features and drops it into a band, and the
fixed Q1–Q6 question sequence is gated on that band and on θ:

```
0.00–0.30  tutorial      0.30–0.60  competent
0.60–0.85  strong        0.85+      research
```

Without the tiering every student gets the same question regardless of what they actually
built, which defeats the point of a viva grounded in the real project.

**Eleven methodology detectors** run over the AST: `no_holdout`, `temporal_leak`,
`tuned_on_test`, `preprocess_before_split` and seven more. Each must produce a source span or
it does not fire.

Results tables come out via `pdfplumber` with a vision fallback, and the student confirms the
extraction before it is used for anything. **Anomaly rules** flag accuracy far above F1,
validation indistinguishable from test, a missing baseline, and parameter counts far above
the baseline's.

Mathematics is checked symbolically first — `sympy.simplify(claim − reference) == 0`. Only
when that fails does step alignment run for partial credit, and only then is a rubric
applied. The rubric never sees a derivation that algebra has already settled.

## M10 — Aptitude and OA engine
*Generates items, and grades the time strategy rather than only the answers.*

Items come from parameterised templates with constraint satisfaction and a solver, and
distractors map to **named misconceptions** so that a wrong answer says which one. Authoring
verification generates `200` instances of every template and asserts constraints, distinctness
and explanation rendering before it ships.

The **skip counterfactual** is the interesting part — it answers "what would a better
strategy have scored" with an actual number:

```
recovered_ms = Σ time spent on time-sinks
gained       = Σ p_correct(q)·marks  over items reachable within recovered_ms,
               ranked by p_correct from the M04 prior
```

A time-management mistake and a knowledge gap look identical on a scoreboard, and they
need opposite coaching. This is what tells them apart.

Per-question judgement is a rule over median time and `p_correct` — good_skip, bad_skip,
should_skip, good_solve. Guess-versus-skip is plain expected value, `p(+1) + (1−p)(−0.25)`.

Percentiles are empirical once a cohort reaches `100`. Below that a labelled synthetic
reference distribution is used, and it is labelled as synthetic on screen too.

## M11 — Voice and conversation engine
*Making turn-taking feel human, which is mostly a latency problem.*

**Silero VAD** at 30 ms frames runs on the media worker. **Adaptive endpointing** fits the
pause to the speaker rather than to a constant:

```
threshold_ms = clamp(550 + 1.2·(speaker_mean_intra_pause_ms − 250), 400, 1400)
```

A fixed silence threshold cuts off naturally slow speakers and feels sluggish to fast ones,
and "it cut me off" is the single largest complaint category any voice interviewer has.
Anchoring to each speaker's own pause habits is the only fix that addresses both ends. A
small **semantic endpointer** — a classifier over POS tags and a last-token lexicon costing
about `15 ms` — then decides whether the sentence actually sounds finished, and can extend
the wait to `1500 ms` from a table.

**Speculative prefill** fires the model on a stabilised partial transcript and cancels if the
final transcript differs by more than `15%` edit distance. **Barge-in** triggers on energy
`12 dB` above the noise floor sustained for `250 ms`, then a staged cancel that stops all audio
within `350 ms`.

Those four numbers are the module. Everything else is plumbing.

## M14 — Group discussion arena
*Several AI participants, and a real floor to compete for.*

**Floor control** is a scheduler, not an agent decision. Every agent bids, the scheduler
takes the argmax, and the grant can be refused:

```
bid = 0.30·relevance + 0.20·min(1, idle/90) + 0.20·assertiveness
    + 0.15·unused_fact + 0.15·moderator_nudge − 0.35·recent_floor_share

if silence_ms < 350:   no grant   # let the pause breathe
if max(bid) < 0.35:    no grant   # nobody actually has anything
```

Note that the two `0.35`s are unrelated and a panel will ask: the first is the balance
penalty on an agent that has been hogging the floor, the second is the grant threshold.
The threshold is the important one — it produces genuine silences of one to three seconds,
and recognising an entry moment is the single most valuable thing a GD teaches. Free-running
agents give you either total deference or total chaos; this gives you a room.

Collisions resolve by the lower bidder aborting within one TTS chunk, roughly `120 ms`, and
the top two bidders pre-generate speculatively so the winner speaks in about `250 ms`
instead of `2.2 s`.

The **discourse graph** classifies relations in batch — builds_on, rebuts, answers, repeats,
summarises — with coreference resolution underneath. **Novelty** is `1 − max cosine` against
everything said so far.

Scoring is deterministic on top of that graph — uptake ratio, entry success rate and
latency, cooperative versus competitive overlap, and two room-level measures:

```
domination = max(0, floor_share − equal_share)/equal_share
           · (1 + competitive_overlap_rate)
           · (1 − uptake_ratio)

Gini  G = Σᵢ Σⱼ |xᵢ − xⱼ| / (2n²x̄)      over floor time
```

The `(1 − uptake_ratio)` term is what makes the index mean anything. High floor share with
high uptake is leadership; high floor share that nobody builds on is domination. Without
that factor the speaker everyone quotes and the speaker everyone ignores score identically.
Gini gives the individual number a room to be compared against.

**Missed moments** are rules over silences, unanswered questions, low-novelty runs, and direct
invitations that went nowhere.

---

# Part 4 — Measurement

## M12 — Multimodal analysis suite
*Eleven signal channels, fused only when they are trustworthy.*

| Channel | Method |
|---|---|
| Prosody | openSMILE eGeMAPSv02 (88-dim); `parselmouth`/Praat for F0, jitter, shimmer, HNR; WhisperX forced alignment for word timings; pauses classified by surrounding POS |
| Disfluency, lexical | Filler lexicon covering English and Indian-English code-switching |
| Disfluency, acoustic | Small classifier over 400 ms inter-word windows, merged with the lexical pass; `detection_source` recorded on every hit |
| Disfluency structure | BERT tagger on the Switchboard scheme: reparandum, interregnum, repair |
| Language | STAR sentence classifier; entity-grid coherence; MTLD; dependency-parse ownership; hedging and boosting rates; new-concept rate against the M04 ontology |
| Visual | MediaPipe Face and Pose Landmarker at 15 fps (WASM/WebGL); PnP head-pose solve; EAR blink detection; band-pass 0.5–3 Hz nod/shake; blendshape-to-AU mapping |
| Gaze | Mandatory 5-point calibration into a per-user cone |

Three rules keep the whole thing honest, and they present better than the channel list.

**Uncalibrated gaze returns `None`, never `0`.** A missing signal and a bad signal are
different things, and collapsing them is how affect analysis gets a bad reputation.

**Quality gating comes before fusion.** SNR, duration, bounding-box size, luminance, backlight
and frame rate all have thresholds, and a channel that fails one is suppressed with the reason
recorded. Clock alignment is a single server `session_t0` with millisecond stamps and a CI
assertion that the streams line up.

**Fusion is late, not early.** A **LightGBM** model per available-modality configuration, with
**SHAP** for per-channel attribution, so a delivery sub-score can always be decomposed. A
**MulT** cross-modal transformer runs as the comparison arm.

The **validity protocol** is the slide that separates this from an emotion-detection demo:
test–retest `r ≥ 0.6`, convergent `r ≥ 0.4`, incremental `ΔR² ≥ 0.02`, and subgroup fairness.
A channel that fails becomes coaching or diagnostic output only — it never reaches a score.

## M13 — Evaluation engine
*Scores the answer without ever seeing who gave it.*

The evaluator receives a typed `EvaluatorView`, and a CI test walks the type graph to assert
that no path from it reaches candidate identity. Blindness is a property of the type system
here, not a promise in a prompt.

Before scoring, every artifact is snapshotted and hashed with sha256. **Evidence
verification** then runs on each quote: exact offset match, then fuzzy locate at a minimum
ratio of `0.95` with the quote overwritten from the artifact and marked `repaired=True`, and
otherwise the dimension is dropped. Prompt-injection spans are neutralised by replacing them
with an equal-length marker so that every offset stays exact, and any returned spans that
overlap are rejected outright.

**Key-point coverage** is local DeBERTa-v3-MNLI entailment at a versioned threshold of `0.5`.
**Fact-checking** is a mid-tier model over a curated retrieval corpus, and when it finds a
supported contradiction it flags the reference answer rather than penalising the candidate.

The **ensemble** is `N = 3` heterogeneous models — one frontier, two mid-tier — with no shared
context, schema-enforced enum output, and rubric-neutral permutation to decorrelate them:

```
credited  = median(3 independent scores)
spread    = max − min          (integer)
adjudicate if spread ≥ 2       (frontier-tier reconciliation)
```

Median and an integer range are the right primitives at N = 3 because they are things a
human rater can say out loud — "two levels apart" is a sentence, σ is not. Without spread as
a trigger, a two-against-one disagreement gets quietly averaged away instead of escalated.
The evidence union is deduped and capped at `3` spans.

```
credited  = raw_score × hint_penalty[level]     raw_score itself is never modified
composite = Σ(w · calibrated) / Σw              over content dimensions only
            None if any contributing dimension is suppressed
```

Keeping `raw` separate from `credited` is not bookkeeping fussiness — the calibration corpus
needs un-penalised scores to stay comparable, so mixing them would contaminate the data used
to calibrate every future score. And delivery dimensions are excluded from the composite by
construction, so fluency can never quietly inflate a technical result.

Two things exist for the research claim rather than the product:

```
Bradley–Terry   P(A beats B) = e^θA / (e^θA + e^θB),  fit over a comparison graph
MFRM            log(P_nij / P_ni(j−1)) = θ_n − β_i − τ_j
                (ability − item difficulty − rater severity)

ECE = Σ_b (n_b/N)·|acc_b − conf_b|        Brier = (1/N)Σ(pᵢ − oᵢ)²
```

Bradley–Terry is there because models, like people, are far more consistent comparing two
answers than scoring one in isolation. MFRM is there because the human raters who build the
calibration corpus are not equally lenient, and without separating their severity the system
calibrates to whoever happened to be recruited. QWK and Krippendorff α ask whether it *ranks*
like humans; ECE and Brier ask whether its confidence means anything. A model can pass one
pair and fail the other, which is exactly why both are reported.

And then the **display gate**: a number renders only if a calibration model exists for that
exact configuration. If it does not, the screen shows evidence and no score.

## M17 — Communication coach
*Turns delivery signals into one thing worth fixing.*

The **fused timeline** maps M13's key-point spans onto word timings and merges in filler
clusters, silences longer than `1.5 s`, repetition windows and self-corrections. Attention risk
fires on the first long repetition window, and only if content continues after it — rambling at
the very end is a different problem.

Coaching targets are ranked, and exactly one primary plus two secondary are shown:

```
leverage = signal_severity × interview_impact_weight × coachability
         × (1 − recently_coached_decay)
```

`coachability` is the term that earns its place. Without it the top recommendation drifts
toward whatever scores worst — monotone delivery, or accent — rather than toward whatever
the student can actually move before the drive.

Fairness is a hard constraint rather than a disclaimer: accent, native-likeness and vocabulary
sophistication are excluded as targets outright, and a declared condition suppresses the
signals it would affect.

## M18 — Integrity and anti-impersonation
*Detects assistance without ever making an accusation.*

Nothing here is instantiated in practice mode — the collectors do not exist on that code path.

The signal that matters most is **probe collapse** — fluent at the surface, empty one layer
down:

```
if depth_0 ≥ 3.5 and depth_2 ≤ 1.0:
    gap = depth_0 − depth_2
    confidence = min(0.8, gap/4)
```

This measures understanding directly rather than proxying for it. It also cannot separate
"cheated" from "memorised without understanding" — which is fine, because the response to
both is the same and is pedagogically useful either way.

Supporting signals, each weak on its own:

- **Speaker consistency** — ECAPA-TDNN embeddings, session-scoped enrolment on the first `8 s`,
  rolling `3 s` cosine.
- **Near-duplicate** — MinHash against known model answers and public solutions.
- **Latency anomaly** — z-score of time-to-first-token against a personal baseline, conditioned
  on difficulty.
- **Style shift** — register compared against the student's other answers in the same session.
- **Visual** — more than one face; stable off-axis gaze beyond `2.5 s` during speech; face
  absent beyond `10 s`.

Per-signal quality gating suppresses anything measured under bad conditions (SNR, calibration,
session count, answer count), and the suppression rate is itself monitored. **Escalation needs
two independent medium-or-higher signal kinds, or one high signal with good audio quality** —
and escalation means a **re-probe**, a variant question on the same concept scheduled `2` to
`4` turns later. The system asks again. It never accuses.

---

# Part 5 — After the interview

## M15 — Company guider
*Company-specific preparation, with provenance attached to every claim.*

Trust is a `source_type × block` matrix rather than a single number per source, because a
source can be authoritative about one thing and worthless about another. Two invariants follow
from it, and they are the slide: **web scraping alone can never confirm a claim**, and **web is
never ingested into compensation at all.**

Rendering is structured claim blocks carrying source, date and corroboration count. No
generated prose anywhere on the page — the moment it reads as an essay, nobody can tell what
was sourced.

**Likely-question ranking** is a weighted sum:

```
score = 0.35·frequency + 0.25·exp(−months/12) + 0.15·source_trust
      + 0.15·role_match + 0.10·(1 + gap_severity)
```

The `gap_severity` term is small and it is the whole product argument. Without it, two
students preparing for the same company see an identical list — which is a blog post. With
it, the list is a study plan.

It depends on a question corpus that does not exist yet: the cold-start plan is
placement-cell archives plus a push to recent graduates, and until that lands the page shows
an honest empty state rather than a padded one.

The **preparation view** crosses the company's topic mix with the candidate's θ from M04 to
produce per-topic coverage bars.

## M16 — Counselor, study plan and forecast
*Diagnosis, then a plan with dates on it.*

Findings are computed first and completely. The model is used only for phrasing, and a
post-check asserts that every sentence it produced maps back to a finding. Nothing is diagnosed
by a language model.

Progress is fitted with the **power law of practice** and cut by **PELT** changepoint
detection (`ruptures`):

```
score(n) ≈ a − b·n^(−c)
changepoints kept where p < 0.05 and |magnitude| > 0.4
```

The result is one of four states — regressing, plateau, volatile, improving — gated on
practice volume and span, so three sessions cannot produce a trend. Both guards matter:
without the significance test the alerts fire on noise constantly, and without the volume
guard "stopped practising" gets mislabelled as "stuck", which is the opposite advice.

Five diagnostic engines run over that — knowledge, articulation, composure, coverage,
strategy — and each requires at least `2` independent signals before it will fire. The
composure one has a formula worth showing, because it isolates a specific and common
student:

```
fragility = mean_score(practice, matched difficulty)
          − mean_score(final_boss, matched difficulty)
```

Matching on difficulty is what makes it real. Without that, fragility is confounded with
the pressured round simply being harder, and every student looks fragile.

**Leverage ranking** then decides what to do about it:

```
leverage = (concepts_unblocked × role_weight / hours_to_close)
         × urgency(days_to_drive)
         × (1 − 0.5·recently_ignored)
```

Practice time is scarce, so this recommends whatever unblocks the most weighted value per
hour rather than simply the weakest concept. The `recently_ignored` decay means advice that
went unheeded comes back in a different form — a shorter drill instead of the same long one
repeated at full volume.

The plan is a topological sort over prerequisites, ordered within that by leverage, with an
interleaving cap of `2` consecutive items on one topic, scheduled backwards from the drive
date. **FSRS** holds spaced-repetition state per `(candidate, concept)` and reviews are
injected as real interview questions rather than flashcards:

```
state: {stability S, difficulty D, due_at}      R(t, S) = (1 + t/(9S))^(−1)
```

The **readiness forecast** is where the statistics have to be careful, because most students
will have four to six sessions when they want an answer:

```
scoreᵢⱼ ~ Normal(aᵢ − bᵢ·nᵢⱼ^(−c), σ),  with aᵢ, bᵢ, c partially pooled across the cohort
ready_date = first date where P(score ≥ bar) > 0.5   →  reported as p10/p50/p90
```

Fitting a curve to four raw points independently produces wild extrapolations. Partial
pooling lets a thin-data student borrow the cohort's shape, which is what makes the range
honest rather than noise dressed as precision. It is reported as a range and never as a
single number, and it displays only after `6` sessions with compatible rubric versions and
`forecast_validated` set.

## M19 — Reports, evidence ledger and dashboards
*The audit trail, and the one line the student actually remembers.*

The **evidence ledger** is append-only. A re-score inserts a new row pointing at the old one
through `supersedes`, with a partial index over live rows, so history is never rewritten.

The **"one line" selection** picks the single most useful sentence to show the student:

```
cost = (4 − score) × dim_weight × requirement_weight
     × (1 + 0.5·repeat_offence) × (1.3 if break_point)
```

The moment that cost the most, weighted by what the JD actually cared about and by whether
it is a repeat pattern. It needs a length and filler guard on top, for an unglamorous
reason: the worst-scoring utterance in a transcript is often "Um."

Cohort aggregation is a materialised view with k-anonymity enforced inside the view itself
(`HAVING count ≥ 20`), not in the application layer where someone can forget it. Insight rules
are four: one-intervention-away, dormant, coverage gap, declining.

---

# Where the model calls are

This is the answer to *"isn't this just ChatGPT?"*, and it is the slide worth building
carefully. Every model call below is schema-bound, and every one has a deterministic check
behind it. **Nothing a model returns reaches a score without something non-negotiable
verifying it first.**

| Where | The call | What checks it |
|---|---|---|
| M01 | Claim extraction; probe generation | Verbatim span match, or the claim is dropped |
| M01 | Section segmentation | Fallback only, below `0.6` confidence |
| M02 | Requirement extraction | Regex disjunction merge; deterministic weighting |
| M03 | Architecture summary; question generation | One bounded pass; mandatory `file:line` citation |
| M05 | G2 answerability, G3 correctness, G5 style | NLI entailment, retrieval fact-check, human queue on disagreement |
| M06 | Probe and steelman phrasing | Ladder position is chosen by the state machine, not the model |
| M08 | Photo of a whiteboard to graph | Vision output enters the same typed graph the rules run on |
| M09 | Table extraction fallback; rubric | Student confirms the table; `sympy` runs before any rubric |
| M13 | Ensemble of `3`; fact-check; adjudication | Median aggregation, evidence verification, calibration gate |
| M14 | Discourse relation classification | Scoring is deterministic over the resulting graph |
| M16 | Phrasing of the diagnosis | Every sentence must map to a pre-computed finding |

Scoring, ability estimation, item selection, integrity signals, floor control and every
threshold in this document are deterministic or fitted. No language model computes a number
that a student sees.

---

# Named-algorithm index

Appendix slide. Useful when someone asks what a specific module actually runs.

| Method | Where | Purpose |
|---|---|---|
| IRT 2PL / GRM (Samejima) / 3PL | M04, M05 | Ability posterior, item calibration |
| Grid-quadrature posterior, 61-point trapezoidal | M04 | θ̂ and SE |
| Bayesian Knowledge Tracing | M04 | Display-only companion |
| MML / EM (`girth`, `py-irt`) | M05 | Item parameters at n ≥ 30 |
| Elo rating, K = 32 → 16 | M05 | Provisional item location at n < 30 |
| Fisher information maximisation | M05 | CAT item selection |
| Sympson–Hetter exposure control | M05 | Overexposure, target 0.25 |
| Weighted penalty model | M05 | Content balance against information |
| Bradley–Terry | M13 | Pairwise comparison to latent quality |
| Many-Facet Rasch (MFRM) | M13 | Ability / difficulty / rater severity |
| QWK, Krippendorff α, ECE, Brier | M13 | Agreement and calibration |
| NLI entailment (DeBERTa-v3-MNLI) | M13, M05 | Key-point coverage, answerability |
| PELT changepoint detection (`ruptures`) | M16 | Regression and plateau |
| Power law of practice | M16 | Learning-curve fit |
| Bayesian hierarchical growth model | M16 | Readiness forecast |
| FSRS | M16 | Spaced repetition |
| MinHash + LSH (`datasketch`) | M03, M18 | Near-duplicate detection |
| SimHash blocking + cross-encoder | M05 | Item uniqueness |
| AST / tree-sitter analysis | M03, M07, M09 | Structure, complexity, methodology detectors |
| Log-log regression | M07 | Empirical complexity |
| `sympy` symbolic verification | M09 | Derivation checking |
| Greedy + ILP (`pulp`) | M02 | Question-budget allocation |
| Topological sort | M04, M16 | Propagation and plan ordering |
| Silero VAD | M11 | Endpointing |
| WhisperX forced alignment | M12 | Word-level timestamps |
| openSMILE eGeMAPSv02 / Praat | M12 | Prosody |
| Switchboard disfluency tagger (BERT) | M12 | Reparandum / interregnum / repair |
| Entity-grid coherence | M12 | Discourse coherence |
| MTLD | M12 | Lexical diversity |
| MediaPipe Face / Pose Landmarker | M12 | Visual channel at 15 fps |
| PnP head-pose solve | M12 | Yaw / pitch / roll |
| LightGBM late fusion + SHAP | M12 | Delivery sub-scores and attribution |
| MulT cross-modal transformer | M12 | Comparison arm |
| ECAPA-TDNN | M18 | Speaker consistency |
| Gini coefficient | M14 | Floor distribution |
| DKT / SAKT (`pyKT`, `EduKTM`) | M04 | Benchmark comparison |

---

Two modules have no formulas anywhere above, and that is not an omission. **M06** is control
flow and **M08** is a rule engine — a state machine and thirty-five graph predicates. Neither
has a closed-form score to write down, which is itself the point worth making if anyone asks
why the interview logic is not "a model".

If this document and a module spec disagree, the spec wins. If it disagrees with
[`algorithm_atlas.html`](algorithm_atlas.html), they were written from the same specs and
one of them needs fixing — say so.
