# 06 — Performance Evaluation

**Quarter 1 of 4 · Mid-Evaluation S7**

This section covers **how the system is measured**. The measured values are in
[07_Results](../07_Results/).

---

## 1. Four distinct things get evaluated

A common failure in projects of this shape is to conflate them, so they are kept
separate throughout:

| # | What is measured | Against what | Q1 evidence |
|---|---|---|---|
| **A** | **Assessment quality** — does the system's score agree with a human expert? | 3-rater human consensus | None — machinery only |
| **B** | **Adaptation efficiency** — does it need fewer items than a fixed form? | Fixed-form test at equal SEM | **Yes — simulation** |
| **C** | **Estimator robustness** — does ability recovery survive wrong assumptions? | Known synthetic ability | **Yes — simulation** |
| **D** | **Engineering health** — does it work, degrade honestly, and stay correct? | Acceptance gates, CI | **Yes — 685 tests** |

---

## 2. Metric A — assessment quality

All implemented in `Evaluation_Engine/.../calibration.py` (377 lines) with **no
numerical dependencies** — plain Python arithmetic, so the metrics run in CI with no
wheels to install.

| Metric | Function | Purpose |
|---|---|---|
| **Quadratic Weighted Kappa** | `quadratic_weighted_kappa(a, b)` | Agreement with human raters on the ordinal 0–4 scale, penalising distant disagreements more |
| **Krippendorff's α** | `krippendorff_alpha(ratings)` | Inter-rater reliability across an *incomplete* matrix — the realistic case, where not every rater sees every item |
| **Expected Calibration Error** | `expected_calibration_error(pairs, bins=10)` | Whether the evaluator's stated confidence matches its accuracy |
| **Length-bias β** | `length_bias_beta(pairs)` | Regression slope of score on answer length — the single most common LLM-judge failure |
| **Isotonic mapping** | `fit_isotonic(pairs)` / `apply_mapping(raw, params)` | Monotone recalibration of raw model scores onto the human scale |
| **MFRM severity correction** | applied at analysis time | Corrects for raters who are systematically harsh or lenient |

### 2.1 The display gate — the part that matters

`evaluate_gate()` is the promise that *a dimension the system cannot score accurately
shows qualitative feedback and no number, and says so out loud*. Five conditions, each
producing a human-readable reason string:

| Threshold | Value | Meaning |
|---|---|---|
| `QWK_OVERALL_MIN` | **0.70** | Overall agreement floor before any number is shown |
| `QWK_DIMENSION_MIN` | **0.60** | Per-dimension floor — a dimension can be suppressed while others display |
| `LENGTH_BIAS_MAX` | **0.15** | Above this, scores track verbosity rather than quality |
| `ECE_MAX` | **0.10** | Above this, stated confidence is not trustworthy |

These are resolved **at render time from the fitted model**, not hardcoded at a call
site, so raising or lowering a bar is a data change rather than a code change.

**Calibration is keyed on `ensemble_config`.** A median of three is a different
estimator from a single draw, so a mapping fitted on one does not describe the other.
Without this key, a Practice-mode score would silently borrow the confidence of a full
ensemble — a subtle failure that would never surface as a bug.

### 2.2 Why the gate is the contribution

An LLM-as-judge baseline reports a number regardless of whether that number means
anything. This design refuses to. The evaluation of assessment quality therefore has
two outputs, not one:

1. the agreement statistics, and
2. **the proportion of dimensions the system declined to score**, which is itself a
   reported quantity rather than a hidden fallback.

---

## 3. Metric B — adaptation efficiency

| Metric | Definition | Acceptance criterion |
|---|---|---|
| **CAT length** | Items required to reach the fixed form's terminal SE | — |
| **Efficiency** | CAT length ÷ fixed-form length (30) | **AC-5.4: worst-case ≤ 0.60** |
| **Recovery r** | Pearson correlation, estimated vs true theta | **AC-5.5: worst-case ≥ 0.90** |
| **Terminal SE** | Standard error at stopping | Equal-precision constraint |

Evaluated on the **worst cell of the mis-specification grid**, with the clean cell
explicitly excluded from the claim. Also tracked: exposure and overlap statistics, and
bank exhaustion (how often selection falls through to the fallback playlist).

---

## 4. Metric C — estimator robustness

| Metric | Why it is reported |
|---|---|
| **Pearson r** | Headline recovery — but the least informative of the four |
| **Bias** | **The one that matters.** Where the cost of each mis-specification actually shows up. The graded-to-binary cell correlates at 0.93 and is still half a logit low — a system reporting only `r` would call that a success |
| **RMSE** | Total error magnitude |
| **SE ratio** | Whether the reported uncertainty is honest, or the model is confidently wrong |

Per-cell floors are set separately (r ≥ 0.90 matched, ≥ 0.80 for most mis-specified
cells, ≥ 0.75 for drift) because a mis-specified world should not be held to the
matched world's standard.

**Cold-start wash-out** is measured as the residual influence of a cohort prior at
n = 0…6 observations. The design target is that a capped prior is washed out by n = 3.

---

## 5. Metric D — engineering health

| Metric | Target | Measurement |
|---|---|---|
| Test pass rate | 100 % | `pytest -q` per repository |
| Acceptance gates | All pass | `pytest -m gate` |
| Test-code ratio | Healthy | Test LOC ÷ total LOC |
| Offline runnability | Full suite, no key, no socket | Enforced by the no-socket rule |
| Degradation correctness | Named module + explanation, never a gap | Dedicated degradation suites |
| Lint | Clean | `ruff check` (E, F, I, B, UP) |

### Latency and cost budgets — defined, not yet instrumented

The plan sets p95 turn latency < 4 s for text and < 1.2 s end-of-speech → first-audio
for voice, with a weekly cost review and a standing rule that if per-session cost
exceeds budget two weeks running, routing gets fixed before features get added.

**Neither latency nor cost is instrumented yet.** M15 records model calls
(`GET /admin/model-calls`) so the data path exists, but no budget dashboard has been
built. This is honest Q2 debt.

---

## 6. Fairness evaluation (Q4, designed now)

| Metric | Purpose |
|---|---|
| Statistical parity difference | Outcome-rate gap between subgroups |
| Equalised-odds gap | Error-rate gap conditioned on true ability |
| Disparate-impact ratio | The 80 %-rule style check |
| Per-channel contribution to disparity | *Which* modality carries the bias — the actionable one |
| Counterfactual name/voice swaps | Direct causal probe: does changing only the name change the score? |

Two fairness rules are enforced in the product itself rather than only measured:

- **A missing input narrows the scope and is reported as "not measured", never as
  zero.** An unavailable camera or microphone cannot cost a student marks.
- **Accented English is not penalised.** The Communication Coach coaches structure and
  intelligibility, never accent, and the scoring path is audited for it.

The bias audit requires a **pre-registered analysis plan** written before the data is
seen, so the result cannot be read as post-hoc. That document does not exist yet.

---

## 7. What Q1 can and cannot claim

**Can claim:**
- The measurement machinery for assessment quality is implemented and unit-tested.
- The efficiency and robustness claims have simulation evidence that survives
  deliberate assumption violations.
- The system is engineered to a standard where results are reproducible offline.

**Cannot claim:**
- Any agreement with human judgement. Metric A has no data.
- Any latency or cost figure. Not instrumented.
- Any fairness property. Q4.
- Any improvement in real student outcomes. That needs the pilot and outcome capture.
