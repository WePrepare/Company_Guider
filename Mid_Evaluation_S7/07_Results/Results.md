# 07 — Results

**Quarter 1 of 4 · Mid-Evaluation S7**
Every number below was produced by running the code on **2026-08-18**. Reproduction
commands are printed with each result.

---

## 1. Result 1 — CAT efficiency (Claim 2, AC-5.4 / AC-5.5)

**500 students · 400-item bank · fixed-form length 30 · seed 17 · runtime 275 s**

```
world                                            CAT  fixed    SE   eff      r
--------------------------------------------------------------------------------
CLEAN (assumptions hold - not evidence)         15.9   30.0  0.28  0.53  0.961  ok
a_error=0.4                                     17.3   30.0  0.23  0.58  0.965  ok
a_error=-0.4                                    13.7   30.0  0.38  0.46  0.959  ok
residual_rho=0.35                               15.9   30.0  0.28  0.53  0.943  ok
guessing=0.2                                    16.1   30.0  0.27  0.54  0.949  ok
drift=0.6                                       15.9   30.0  0.28  0.53  0.960  ok
dead_item_rate=0.2                              11.6   30.0  0.33  0.39  0.951  ok
threshold_squash=0.6                            16.9   30.0  0.32  0.56  0.958  ok
a_error=0.25, residual_rho=0.25, drift=0.3, de  13.9   30.0  0.27  0.46  0.945  ok
--------------------------------------------------------------------------------
AC-5.4  worst efficiency  0.58  (target <= 0.60)
AC-5.5  worst recovery r  0.943  (target >= 0.90)
```

### Reading

| Finding | Value |
|---|---|
| Adaptive selection reaches equal precision in | **11.6 – 17.3 items** vs 30 fixed-form |
| Worst-case efficiency (the gate) | **0.58** — passes ≤ 0.60 |
| Worst-case ability recovery | **r = 0.943** — passes ≥ 0.90 |
| Every one of the nine worlds | passes both floors |

**Why this matters more than the headline ratio:** the gate is evaluated on the worst
mis-specified cell, and the clean cell is excluded from the claim by the harness
itself. The efficiency advantage therefore survives discrimination error in both
directions, correlated responses, guessing, mid-cohort item drift, a fifth of the bank
being dead, a squashed rubric, and all of them combined.

**This also clears the Phase-2 exit gate** ("ability estimate converges in ≤ 60 % of
the fixed-form question count at equal SEM") a quarter early — in simulation.

```bash
cd Question_Intelligence/Backend
.venv/Scripts/python -m backend_M05_Question_Intelligence.jobs.simulate
```

---

## 2. Result 2 — estimator robustness (AC-4.4)

**200 students × 6 sessions × 5 items · seed 4**

```
  Mis-specification grid - 200 students x 6 sessions x 5 items, seed 4

  ok  matched          2pl -> 2pl   r=0.934 (floor 0.90)  bias=+0.014  rmse=0.357  se_ratio=0.82
       sanity, not a result: this passes on almost any implementation
  ok  model mis-spec   grm -> 2pl   r=0.939 (floor 0.80)  bias=-0.421  rmse=0.558  se_ratio=0.83
       graded data collapsed to right/wrong - the cost of NOT shipping GRM
  ok  local dependence 2pl -> 2pl   r=0.915 (floor 0.80)  bias=-0.021  rmse=0.406  se_ratio=0.93
       responses correlated within a session, scored as independent
  ok  parameter drift  2pl -> 2pl   r=0.935 (floor 0.75)  bias=+0.021  rmse=0.386  se_ratio=0.86
       20% drift in b: M05 recalibrated and we scored on stale params
  ok  non-normal       2pl -> 2pl   r=0.954 (floor 0.80)  bias=-0.012  rmse=0.413  se_ratio=0.90
       a genuinely bimodal cohort under a normal prior

  All cells clear their floors (AC-4.4).
```

### The finding worth presenting

**The `model mis-spec` row is the most informative result in this pack.** It correlates
at **r = 0.939** — higher than the matched cell — while carrying a bias of **−0.421
logits**. A system that reported only correlation would call that a success. It is
not: it means that collapsing graded rubric data to right/wrong makes every student
look nearly half a logit weaker than they are, consistently.

That is precisely the error a conventional validation would miss, and it is the
concrete justification for shipping the GRM rather than a binary model. It is also the
clearest demonstration that the two-worlds methodology in
[05_Experimental_Setup](../05_Experimental_Setup/) earns its cost.

### Cold-start wash-out

```
    gap = 0.25 logits (capped)
      n=0  remaining +0.250  still showing
      n=1  remaining +0.165  still showing
      n=2  remaining +0.123  still showing
      n=3  remaining +0.096  washed out
      n=4  remaining +0.079  washed out
      n=5  remaining +0.064  washed out
      n=6  remaining +0.052  washed out

    gap = 2.00 logits (uncapped, for contrast)
      n=0  remaining +2.000  still showing
      ...
      n=6  remaining +0.420  still showing
```

A capped cohort prior is **washed out by the third observation**, as designed. The
uncapped contrast run shows why the cap exists: at a 2.0-logit gap the prior is still
visibly influencing the estimate after six observations, which would mean a student's
displayed mastery was still partly about their cohort rather than about them.

```bash
cd Memory/Backend
.venv/Scripts/python -m backend_M04_Skill_Graph_Memory.jobs.simulate
```

---

## 3. Result 3 — adversarial evaluation against a real model

**9 frozen adversarial cases · `groq/openai/gpt-oss-120b` (free tier, development grade)**

| Outcome | Value |
|---|---|
| Cases landing in the hand-set expected band | **8 / 9** |
| Length bias | **Clean.** `terse_but_complete` scored 4; `verbose_but_empty` scored 0 |
| Open failure | `jargon_salad` |

The length-bias result is the one that was worth running. The most common LLM-judge
failure is rewarding fluent verbosity, and on these fixtures the rubric anchors
separated a short correct answer from a long empty one at the extremes of the scale.

**The caveat, stated as the harness states it:** on a free-tier model this tells you
whether the rubric anchors discriminate at all — the question worth asking before
anyone spends money. **It is not evidence about the production evaluator**, and the
harness prints that on every output line rather than in a footnote.

`jargon_salad` remains an open failure and is carried into Q2 as a rubric-anchor
revision task, not as a model-selection task.

```bash
cd Evaluation_Engine/Backend
.venv/Scripts/python -m backend_M13_Evaluation_Engine.jobs.suite
```

---

## 4. Result 4 — engineering health

Full suites run offline, no API key, no network.

| Repository | Module | Tests | Gates | Runtime | Result |
|---|---|---|---|---|---|
| `Company_Guider` | M15 | 260 | 35 | 15.7 s | **all pass** |
| `Memory` | M04 | 137 | 16 | 37.7 s | **all pass** |
| `Evaluation_Engine` | M13 | 135 | 25 | 6.0 s | **all pass** |
| `Question_Intelligence` | M05 | 75 | 11 | 11.2 s | **all pass** |
| `Platform_Core` | shared | 56 | — | 4.0 s | **all pass** |
| `jd-parser-coverage` | M02 | 13 | 0 | 0.2 s | **all pass** |
| `resume-ingestion` | M01 | 9 | 0 | 0.1 s | **all pass** |
| **Total** | | **685** | **87** | **~75 s** | **685 / 685** |

The two newest modules contribute 22 tests and **no gates** — their specifications
define acceptance criteria and neither has marked one yet. The gate total is therefore
unchanged across two additional repositories, and that is a shortfall in those modules
rather than a property of the suite.

### Codebase

| Measure | Value |
|---|---|
| Tracked Python | 34,722 lines |
| Tracked TypeScript / TSX | 11,084 lines |
| Total | **45,806 lines** |
| Test code | 11,195 lines (**24.4 %**) |
| HTTP endpoints | 80 |
| Commits | 51 (excluding the commit that adds this pack) |
| Window | 2026-08-13 → 2026-08-18 |

LOC is `git ls-files` filtered by extension, so nothing generated, vendored or ignored
is counted. Endpoints are route decorators excluding the `/health` and `/status` meta
pair every module serves.

```bash
cd <module>/Backend
.venv/Scripts/python -m pytest -q
.venv/Scripts/python -m pytest -q -m gate
```

---

## 5. Result 5 — knowledge artifacts delivered

| Artifact | Delivered | Target | Coverage |
|---|---|---|---|
| Concept ontology | **120 concepts**, 1,159 lines, with prerequisite edges | 450 by year end | 27 % |
| Item bank | **12 items** + 8 fallback items | 1,200 by Phase-1 exit | 1 % |
| Rubrics | **1 round type** (`dsa_verbal` v1.0.0) | 6 round types | 17 % |
| Adversarial fixtures | **9 cases** | ~250 | 4 % |
| Curated company sources | **66 companies** | — | Indian campus set covered |
| Module specifications | **19 of 19** complete | 19 | **100 %** |
| Shared platform package | **v0.6.0 released**, public, MIT | — | Done |

---

## 6. Phase-1 exit gate scorecard

| Gate | Target | Status |
|---|---|---|
| QWK ≥ 0.65 vs human mean | 0.65 | **Blocked** — no human data exists |
| 100 % of scores carry ≥ 1 verbatim evidence span | 100 % | **Met** — enforced structurally; a dimension without a resolvable span is rejected, not reported |
| Full text-mode interview end to end, writing to the Skill Graph | Pass | **Partial** — M04/M05/M13 loop closed; M06 (the session engine) not built |
| p95 turn latency < 4 s (text) | < 4 s | **Not instrumented** |
| Every run replayable from its trace | Pass | **Met by design** — seeded harnesses, versioned rubrics, `VersionStamp` on every observation |

**2 met, 1 partial, 1 blocked, 1 uninstrumented.**

---

## 7. Summary for the panel

**What Q1 proves.** The adaptive-selection and ability-estimation core is correct and
robust: it needs roughly half the items of a fixed-form test at equal precision, and it
holds that advantage under eight different violations of its own assumptions. The
evaluation pipeline's structural guarantee — no score without verifiable evidence — is
enforced by types rather than by prompt instructions, and 87 release-blocking gates
hold it in place.

Two Phase-1 ingestion modules (M01, M02) landed at the end of the window as thin
spines — 1 of 20 and 2 of 16 functional requirements respectively — and both are
reported that way in section 01 rather than as completed modules. Their value this
quarter is not coverage of their own specifications; it is that building them found
three defects in the shared contract, including one that had silently pinned a
frontend two releases behind its own declaration.

**What Q1 does not prove.** That any of this agrees with a human expert. Metric A has
no data, and it is the headline research claim.

**The single most important Q2 action is not a coding task.** It is obtaining ethics
clearance and recruiting the rater pool. Every remaining research claim is downstream
of those two.
