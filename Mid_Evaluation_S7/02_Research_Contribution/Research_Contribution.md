# 02 — Research Contribution

**Quarter 1 of 4 · Mid-Evaluation S7**

---

## 1. The thesis in one paragraph

Existing interview-preparation platforms are **point tools**: a delivery coach that
cannot judge correctness, a coding bank with no interview, a mock interviewer with no
memory. Reviewers routinely tell candidates to use several at once. This project's
claim is that the contribution is not any single feature — all are clonable — but the
**connective tissue**: one shared learner model that every agent reads before acting
and writes evidence-linked observations back to, and one evaluation pipeline whose
every score must cite the span of the student's own answer that earned it. The
research question is whether that connected design produces assessment that is
*measurably* more trustworthy than an LLM-as-judge prompt, and adaptation that is
*measurably* more efficient than a fixed-form test.

---

## 2. Five falsifiable claims

The contribution is stated as five claims, each with the evidence that would refute
it. This framing is deliberate: it prevents the project from being evaluated on
whether it was built, and forces evaluation on whether it works.

| # | Claim | Owner | Window | Evidence required | Q1 status |
|---|---|---|---|---|---|
| **1** | Evidence-forcing + blind evaluator ensemble + calibration moves LLM–human agreement from "unusable" to "operationally comparable to a second human rater" | E1 | M3–M6 | ≥800 answers × 3 raters; QWK, Krippendorff α, ECE, Brier; MFRM severity correction; ablations (no-evidence, single-evaluator, no-calibration) | **Machinery built, no human data** |
| **2** | CAT over a prerequisite concept graph reaches equal-precision ability estimates in materially fewer items than fixed-form, and finds the break point faster | E3 | M5–M9 | Item bank with 2PL parameters from ≥8k responses; simulated *and* live comparison; SEM curves; exposure/overlap statistics | **Simulation evidence obtained** ✔ |
| **3** | A counterfactual + subgroup bias audit across name-coded gender, accent/fluency and camera condition, with the mitigation that actually moved the needle | E1 | M9–M12 | Counterfactual name/voice swaps; statistical parity difference, equalised-odds gap, disparate-impact ratio; per-channel contribution to disparity | **Not started — Q4** |
| **4** *(stretch)* | Most predictive signal is content + prosody; visual presence adds little beyond engagement continuity — stated honestly, with numbers | E1+E3 | M10–M12 | Full ablation grid on the fusion model against human ratings and real outcomes | **Not started — Q4** |
| **5** *(stretch)* | A contribution metric combining idea-novelty, floor dynamics and reference-uptake ranks GD participants closer to human moderators than speaking-time does | E2 | M10–M12 | Rated GD transcripts; Gini/dominance baselines; moderator agreement | **Not started — Q4** |

Target venues: CODS-COMAD, INDICON, IEEE Access, Expert Systems with Applications,
LAK, EDM, AIED, ICMI, Interspeech, BEA workshop @ ACL.

---

## 3. What Q1 actually contributes

Three contributions are **complete and defensible now**, independent of the pilot.

### 3.1 Evidence-grounded evaluation as an enforced type, not a prompt instruction

The standard LLM-as-judge approach asks a model for a score and accepts the number.
This project makes that structurally impossible. Every scored dimension must return a
verbatim span of the student's answer; the span is then **re-verified against the
source text by offset and checksum**, and a dimension that cannot cite evidence is
*rejected rather than reported*.

This is implemented as a shared platform type (`ai_core.evidence.EvidenceRef`) with
three resolution states:

```
result.state       resolved | tombstoned | unresolvable
result.storable    tombstoned counts: retention deleting a recording
                   must not erase a student's history
```

The contribution is the **enforcement mechanism**, not the idea that evidence is good.
An evaluator that is merely *asked* to cite evidence will confabulate spans; one whose
output is rejected unless the span is literally present at the recorded offsets cannot.

### 3.2 The five-state mastery contract — "not tested" is not zero

A published, shared definition of what a mastery estimate means, with the property
that a state carrying no evidence **cannot render a number**:

```python
view = evaluate(theta=1.2, se=0.3, n_direct=5, last_evidence_at=then)
view.state         # not_tested | emerging | weak | adequate | strong
view.mastery_p     # None when there is nothing to claim - NEVER 0.0
view.stale         # decayed, but held open by hysteresis
```

Decay **widens the error bar and never lowers the estimate**: a student must never
appear to get worse by doing nothing. This is a substantive modelling decision, not a
UI choice, and it is the kind of thing that is invisible in a paper that reports only
aggregate agreement.

### 3.3 Methodological: the mis-specification grid

**This is the most transferable Q1 contribution.** The standard way to validate an IRT
or CAT implementation is to simulate students from the model, fit the same model, and
report the correlation. That number passes on almost any implementation — it tests
your quadrature, not your estimator.

Both M04 and M05 therefore report **every headline number twice**: once under the
model's own assumptions, and once under a world that disagrees with it. Only the
second is treated as evidence. The grid deliberately simulates the ways reality is
known to depart from the textbook:

| Mis-specification | What it represents in the real deployment |
|---|---|
| `a_error` | authored or estimated discrimination is wrong |
| `residual_rho` | a student is uniformly weak on recursion rather than independently weak per item — local independence is the first assumption to break |
| `guessing` | multiple-choice-ish items modelled without a lower asymptote |
| `drift` | item difficulty `b` moves mid-cohort — what a leaked item looks like |
| `dead_item_rate` | items with a < 0.4 still active in the bank |
| `threshold_squash` | a rubric whose middle categories are barely used |

The harnesses were built **before** the estimators, on purpose. The stated reason is
that the previous specification revision shipped two constants that were provably
wrong — a decay curve that could never fire, and a BKT transit that made wrong answers
*raise* mastery — and neither was visible to the tests written for them. A harness
catches that class of error in an afternoon instead of in a pilot.

---

## 4. Claim 2 — the one with Q1 evidence

Claim 2 is the only claim with results this quarter, and the results clear its gate.
Full numbers in [07_Results](../07_Results/).

**Setup:** 500 simulated students, 400-item bank, fixed-form comparison length 30,
nine worlds in the mis-specification grid, seeded and reproducible.

**Result:** worst-case efficiency **0.58** against a target of ≤ 0.60, and worst-case
ability recovery **r = 0.943** against a target of ≥ 0.90. Both acceptance criteria
(AC-5.4, AC-5.5) pass, and they pass *in the mis-specified worlds*, not only in the
clean cell.

**What this is not.** It is simulation. It establishes that the selection arithmetic
is sound and that the efficiency claim survives realistic assumption violations. It
says nothing yet about real students, because the item bank holds 12 authored items
rather than the 1,200 the claim needs. That is Q2 work and is stated as such in
[04_Dataset_Data_Sources](../04_Dataset_Data_Sources/).

---

## 5. Released artifacts — the citable output

| Artifact | Description | Status |
|---|---|---|
| **`IIB-Bench`** | Anonymised, consented Indian-campus interview Q&A benchmark with multi-rater rubric labels, evidence spans and IRT item parameters. HuggingFace Dataset, private → public. | Schema fixed; 0 items collected |
| **`mnemos-eval`** | Open-source rubric/evidence/calibration harness (Inspect-compatible), so the evaluation claims are independently reproducible. | Core metrics implemented inside M13; not yet extracted |
| **`Platform_Core`** | The shared contracts package — public, MIT-licensed, tagged. Not a planned research artifact, but it is the reproducibility substrate for the other two. | **Released, v0.6.0** ✔ |

---

## 6. Non-negotiables, and where they stand

These were fixed at project start and are on the critical path.

| Requirement | Status at Q1 |
|---|---|
| IRB / institute ethics clearance **before** any human-subject data collection | **NOT OBTAINED — the single largest schedule risk.** Flagged in the plan as "on the Month-1 critical path; it takes longer than you think" |
| Explicit written consent covering dataset release | Consent language drafted; not reviewed |
| Anonymisation pipeline (name/roll/college scrubbing, voice de-identification) | Designed, not implemented |
| Pre-registered analysis plan for the bias audit, so it cannot read as post-hoc | Not written — due before Q4 |
| DPDP Act 2023 compliance: itemised consent per purpose, revocable, 30-day deletion | Designed in detail; product features not built |

**The honest position for the panel:** claim 1 cannot begin until ethics clearance and
the rater pool exist. Neither is a coding task, both have external dependencies, and
both should be treated as Q2's first milestone rather than as background work.

---

## 7. Where the contribution is weakest

Stated plainly, because a mid-evaluation that hides this produces a bad Q2 plan.

1. **No human agreement data exists.** Claim 1 — the headline claim — has zero
   empirical support this quarter. Everything built for it is machinery.
2. **The item bank is 12 items against a 1,200 target.** Claim 2's simulation evidence
   is real but the live half of it cannot start until the bank is authored.
3. **No head-to-head comparison against a competing system has been run.** Section 08
   positions the work qualitatively against ten competitors; it does not yet measure
   against any of them.
4. **The one real-model run is on a free-tier model** (`groq/openai/gpt-oss-120b`,
   9 adversarial cases, 8 in band). Useful as a smoke test of whether the rubric
   anchors discriminate at all; not evidence about the production evaluator, and the
   harness prints that caveat on every line rather than in a footnote.
