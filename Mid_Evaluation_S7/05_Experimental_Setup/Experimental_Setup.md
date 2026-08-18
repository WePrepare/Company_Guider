# 05 — Experimental Setup

**Quarter 1 of 4 · Mid-Evaluation S7**

---

## 1. Two kinds of experiment, and why Q1 only has one

| Kind | What it establishes | Q1 status |
|---|---|---|
| **Simulation** — synthetic students with known abilities | That the estimation and selection arithmetic is correct, and that it survives realistic violations of its own assumptions | **Running, reproducible, results in section 07** |
| **Human-subject** — real students, real raters, real drives | That the system agrees with human judgement and improves real outcomes | **Not started.** Blocked on ethics clearance and rater recruitment |

Simulation cannot substitute for the second, and this document does not pretend
otherwise. What it can do — and what Q1 used it for — is eliminate the class of error
that would otherwise be discovered *during* the pilot, when it is expensive.

---

## 2. The methodological commitment: report every number twice

**The mis-specification grid is the core of the experimental design.**

Simulating students from a model and then fitting that same model tests your
quadrature, not your estimator. It is a sanity check that passes on almost any
implementation, and reporting it alone is how a paper gets its first reviewer
objection. So every cell in both harnesses **simulates under one set of assumptions
and scores under a different one**, which is the situation the modules are actually in:
real rubric data is graded, real sessions are correlated, real item parameters are
stale.

The matched cell is reported, and labelled in the output as *"sanity, not a result:
this passes on almost any implementation."*

Both harnesses are **pure Python and seeded throughout** — no numpy, no database, no
randomness that cannot be reproduced from the seed printed in the output. A harness
whose results move between runs cannot tell you whether your estimator changed.

Both were **built before the estimators they test**, on purpose. The stated
justification: the previous specification revision shipped two constants that were
provably wrong — a decay curve that could never fire, and a BKT transit that made wrong
answers raise mastery — and neither was visible to the tests written for them.

---

## 3. Experiment A — M04 estimator robustness

**Question:** does the mastery estimator recover true ability when its assumptions are
violated in the ways this deployment will actually violate them?

### Configuration

| Parameter | Value |
|---|---|
| Students | 200 |
| Sessions per student | 6 |
| Items per session | 5 |
| Seed | 4 |
| Runtime | ~15 s |

### Cells

| Cell | Simulated as | Scored as | Floor | What it represents |
|---|---|---|---|---|
| matched | 2PL | 2PL | r ≥ 0.90 | Sanity check only |
| model mis-spec | GRM | 2PL | r ≥ 0.80 | Graded rubric data collapsed to right/wrong — the cost of not shipping GRM |
| local dependence | 2PL (correlated) | 2PL | r ≥ 0.80 | Responses correlated within a session, scored as independent |
| parameter drift | 2PL (20 % drift in `b`) | 2PL | r ≥ 0.75 | M05 recalibrated and we scored on stale parameters |
| non-normal ability | 2PL (bimodal) | 2PL | r ≥ 0.80 | A genuinely bimodal cohort under a normal prior |

Reported per cell: **Pearson r, bias, RMSE, and SE ratio.** Bias is the metric that
matters — it is where the cost of each mis-specification actually shows up.

### The cold-start wash-out sub-experiment

Separately measured: how much of a cohort prior survives as a student's own evidence
accumulates, at `n = 0…6` observations, for a capped gap (0.25 logits) and an uncapped
one (2.00 logits, for contrast). The cap exists so that a cohort prior cannot keep
influencing a student's estimate once they have their own record.

### Reproduction

```bash
cd Memory/Backend
.venv/Scripts/python -m backend_M04_Skill_Graph_Memory.jobs.simulate
.venv/Scripts/python -m backend_M04_Skill_Graph_Memory.jobs.simulate --students 500 --sessions 10
```

---

## 4. Experiment B — M05 CAT efficiency (Claim 2)

**Question:** does adaptive selection reach the same measurement precision as a
fixed-form test in materially fewer items, *and does that advantage survive when the
model is wrong?*

### Configuration

| Parameter | Value |
|---|---|
| Students | 500 |
| Item bank | 400 items |
| Fixed-form comparison length | 30 items |
| Concepts | `concept:hashing`, `concept:recursion`, `concept:sorting` |
| Seed | 17 |
| Runtime | 275 s |

### The nine worlds

| World | Departure from the textbook |
|---|---|
| CLEAN | assumptions hold — **explicitly labelled "not evidence"** |
| `a_error = +0.4` / `-0.4` | authored or estimated discrimination is off in each direction |
| `residual_rho = 0.35` | a student uniformly weak on recursion rather than independently weak per item — local independence is the first assumption to break in practice |
| `guessing = 0.2` | multiple-choice-ish items modelled without a lower asymptote |
| `drift = 0.6` | `b` moves mid-cohort — what a leaked item looks like |
| `dead_item_rate = 0.2` | items with a < 0.4 still active in the bank |
| `threshold_squash = 0.6` | a rubric whose middle categories are barely used, so responses are not GRM-shaped at all |
| combined | `a_error 0.25`, `residual_rho 0.25`, `drift 0.3`, dead items — several at once |

### Metrics and acceptance criteria

| Metric | Definition | Gate |
|---|---|---|
| CAT length | Items to reach the fixed form's terminal SE | — |
| Efficiency | CAT length ÷ fixed-form length | **AC-5.4: worst case ≤ 0.60** |
| Recovery `r` | Correlation between estimated and true theta | **AC-5.5: worst case ≥ 0.90** |

The gate is evaluated on the **worst** cell, not the mean, and the clean cell is
excluded from the claim.

### Reproduction

```bash
cd Question_Intelligence/Backend
.venv/Scripts/python -m backend_M05_Question_Intelligence.jobs.simulate
```

---

## 5. Experiment C — M13 adversarial regression against a real model

**Question:** do the rubric anchors discriminate at all — specifically, do fluent-but-
empty answers score low and terse-but-correct answers score high?

### Configuration

| Parameter | Value |
|---|---|
| Cases | 9 frozen adversarial fixtures |
| Model | `groq/openai/gpt-oss-120b` (free tier, development grade) |
| Scale | 0–4, `expected_band` inclusive `[min, max]` |
| Band source | `hand_set_from_anchors` |

**This is deliberately not a pytest test.** It needs a network and a key, and the rule
that no test in this repository opens a socket is worth more than the convenience. It
runs as a job:

```bash
cd Evaluation_Engine/Backend
.venv/Scripts/python -m backend_M13_Evaluation_Engine.jobs.suite
```

### What a pass means here

Stated in the harness itself, and repeated on every output line rather than in a
footnote: on the free tier this tells you whether the rubric anchors discriminate at
all — the question worth asking before anyone spends money. **It is not evidence about
the production evaluator.**

The number that matters is not the pass rate. It is whether `confidently_wrong` and
`verbose_but_empty` land LOW while `terse_but_complete` lands HIGH — the length-bias
and fluency-bias question, and the one an evaluator most commonly gets wrong.

---

## 6. Experiment D — the CI regression suite

The 685-test suite is itself an experimental control. Every module runs its full suite
offline with no API key, and 87 of those tests are marked as release-blocking
acceptance gates tied to numbered specification sections.

```bash
cd <module>/Backend
.venv/Scripts/python -m pytest -q          # full suite
.venv/Scripts/python -m pytest -q -m gate  # release gates only
```

---

## 7. The human-subject setup (designed, not executed)

### 7.1 Calibration study for Claim 1

| Parameter | Design value | Status |
|---|---|---|
| Answers | ≥ 800 (≥ 400 for calibration study #1) | 0 collected |
| Raters per answer | 3 | 0 recruited |
| Rater training | 30 gold items | Not run |
| Proceed threshold | Krippendorff α ≥ 0.7 | — |
| Overlap sample for continuous IRR | 20 % | — |
| Adjudication | Sessions for disagreements > 1 level | — |
| Severity correction | MFRM at analysis time | Implemented in `calibration.py` |
| Ablations | no-evidence, single-evaluator, no-calibration | Ensemble configs exist and are keyed |

### 7.2 Pilot cohort

Planned for Month 8 (Q3): a real cohort running drive-shaped sessions with consented
outcome capture, in cooperation with an institutional placement cell. Phase-3 exit
requires ≥ 60 real students completing ≥ 2 sessions each.

### 7.3 Blocking dependencies

1. **IRB / institute ethics committee approval** — non-negotiable, on the Month-1
   critical path, **not obtained**.
2. **Placement-cell data-sharing MoU** — consent language, pilot cohort sizing,
   historical drive records. **Not signed.**
3. **Rater pool** — who labels the calibration set, and ≥ 2 per item minimum. **Open.**
4. **Pre-registered analysis plan** for the bias audit, so it cannot be read as
   post-hoc. **Not written.**

---

## 8. Phase exit gates — the standing experimental targets

These are the numbers the project is committed to hitting, quarter by quarter. Q1's
work is measured against Phase 1; the Phase-2 CAT gate is already met in simulation.

**Phase 1 (Q1) — all must pass**
- QWK ≥ 0.65 vs human mean on the held-out rubric set → **blocked, no human data**
- 100 % of scores carry ≥ 1 verbatim evidence span → **met, enforced structurally**
- A full text-mode technical interview runs end to end and writes to the Skill Graph → **partial; M06 not built**
- p95 turn latency < 4 s (text) → **not yet instrumented**
- Every run replayable from its trace → **met by design**

**Phase 2 (Q2)**
- Ability estimate converges in ≤ 60 % of fixed-form count at equal SEM → **met in simulation at 0.58**
- JD coverage report probes ≥ 90 % of extracted requirements → M02 not built
- Probe ladder finds a break point in ≥ 80 % of sessions → M06 not built

**Phase 3 (Q3)** — voice p95 end-of-speech → first-audio < 1.2 s; GD 5-participant
session with < 4 % overlap collisions; every multimodal signal carries a validity
number or is flagged coaching-only; ≥ 60 real students × ≥ 2 sessions.

**Phase 4 (Q4)** — outcome labels for ≥ 70 % of pilot participants who sat a real
drive; readiness score correlates with real outcomes at ρ ≥ 0.4; 3 papers submitted;
benchmark released.
