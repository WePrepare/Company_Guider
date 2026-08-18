# 03 — Implementation

**Quarter 1 of 4 · Mid-Evaluation S7**
All figures measured from the working tree on 2026-08-18.

---

## 1. Implementation at a glance

| Metric | Value |
|---|---|
| Repositories | 7 (6 modules + 1 shared package) |
| Tracked Python | 34,722 lines |
| Tracked TypeScript / TSX | 11,084 lines |
| **Total** | **45,806 lines** |
| Test code | 11,195 lines across 52 test files |
| Tests passing | **685 / 685** |
| Release-blocking acceptance gates | 87 |
| HTTP endpoints implemented | 80 |
| Commits | 51 (excluding the commit that adds this pack) |
| Development window | 2026-08-13 → 2026-08-18 |

Test code is **24.4 %** of the tracked codebase.

Counting rules, so the figures are reproducible: LOC is `git ls-files` filtered by
extension, so nothing generated, vendored or ignored is counted; endpoints are
`@router` / `@app` route decorators excluding the `/health` and `/status` meta pair
every module serves.

---

## 2. Technology stack

| Layer | Choice | Notes |
|---|---|---|
| Backend | Python ≥ 3.11, FastAPI, SQLModel, Uvicorn | One module per repository, one package per module |
| Frontend | React 19, React Router 7, TanStack Query 5, Tailwind 4, Vite 6, TypeScript 5 | npm workspaces; Node ≥ 20 |
| Database | SQLite by default, `DATABASE_URL` for Postgres | Master plan specifies Postgres + pgvector for real use |
| Shared package | `Platform_Core` — `@ai/core` (npm) + `ai-core` (pip) | Public, MIT, pinned by git tag |
| LLM access | Anthropic (production tiers), Groq free tier (development runs) | Lazily imported; absence degrades rather than fails |
| Lint / test | ruff (E, F, I, B, UP), pytest | `line-length = 100`, `target-version = py311` |

**Zero numerical dependencies.** No numpy, scipy or sklearn anywhere in the
statistical code. IRT, BKT, quadrature, isotonic regression, quadratic weighted kappa,
Krippendorff's alpha and expected calibration error are all implemented in plain
Python. The stated reason: the alternative is a wheel that must be present on a
marker's laptop for the module to start, and fitting 800 items is milliseconds either
way.

---

## 3. What each module implements

### M01 — Resume Ingestion & Claim Extraction (593 py + 1,202 ts, 9 tests, 0 gates)

Four endpoints and a two-screen frontend. **The thinnest module in the tree, and the
name overstates it: it extracts no claims.** In specification terms nothing below
`SkillMention` exists — no `SourceSpan`, no `ResumeClaim`, no `Quantifier`, no
`ClaimProbe` — so 1 of its 20 functional requirements is met. Four of its five
downstream consumers read claims, which means none of them can consume it yet.

What it does implement is the ingestion seam and the trust rule that has to hold before
anything is built on top of it: a `concept_id` is a licence for M05 to author a question
and for M13 to score against, so every id it publishes records whether M04's ontology
resolved it (`m04`) or a five-entry offline table guessed it (`offline_fallback`), and
skills the ontology cannot map are kept in `unresolved_skills` rather than dropped.

**The defect worth showing a panel** was invisible from outside the process. The
manifest declared M04 as an upstream with no `base_url`; `DependencyRegistry.from_manifest`
defaults that field to `""`, and every helper short-circuits on a falsy base URL. So the
module never called M04 — not when M04 was down, but *always*, including with M04
healthy on its own port. The offline fallback table was not the fallback path, it was the
only path, and nothing in the response said so. FR-1.17 (PII separation of the contact
block) is unimplemented and is recorded as a liability rather than a missing feature.

### M02 — JD Parser & Coverage Planner (802 py + 1,446 ts, 13 tests, 0 gates)

Four endpoints and a two-screen frontend. 2 of 16 functional requirements met:
concept mapping with `unmeasurable` marked, and a per-requirement gap with
`not_measured` as a distinct state. No role archetype, no `CoveragePlan`, no
requirement weighting, no disjunction groups, no eligibility extraction — so M15's
declared role-matching feature and M06's mock configuration both remain on their
fallback paths.

**This module is where Rule 3 was violated and then fixed, which makes it the clearest
worked example of the rule in the tree.** The first version of the coverage endpoint
returned `coverage_score: 0.0` with every requirement in a `missing` bucket at severity
1.0 whenever M04 could not be reached — a confident, specific statement that the
student meets none of the job's requirements, produced by a service nobody had asked,
on the default path because of the `base_url` defect above. Its test suite asserted the
zero.

It now returns `null` with `measured_against: null` and a `degraded` block naming M04;
`not_measured` is a state carrying severity 0.6 (specification §6.5 — *we do not know,
so we should probe*); and the mirror case is closed too, since a JD with no mappable
requirements previously returned `1.0`, fabricated full coverage. The frontend renders
those states through `MasteryBar` from `Platform_Core` rather than a local component,
because "not measured must look different from weak" is a fairness property and a
student with no session history has every requirement unmeasured — the most common
first-run state on the platform.

### M04 — Skill Graph & MNEMOS Memory (7,177 LOC, 137 tests, 16 gates)

The root of the dependency graph. Sixteen endpoints.

| File | Responsibility |
|---|---|
| `estimators.py` | IRT (2PL, GRM) and BKT. Pure functions over plain values — no database, no session, no config |
| `ontology.py` | The 120-concept graph with prerequisite edges and alias normalisation |
| `propagation.py` | Evidence propagation across prerequisite edges, obeying the estimator's admissibility rule |
| `priors.py` | Cohort priors and the cold-start wash-out |
| `simulation.py` | The mis-specification grid (387 lines) |
| `store.py` / `service.py` / `router.py` | Persistence, business logic, HTTP surface |
| `jobs/decay.py` | The scheduled decay sweep |

**The design decision worth showing a panel:** IRT is the single source of truth —
theta and SE are the posterior, everything displayed derives from them. BKT is
computed on read as a display-only companion. Two persisted beliefs about one latent
quantity, with no arbitration rule, is a bug rather than a feature.

**The item travels with the observation.** An earlier draft specified
`P(correct|theta) = 1/(1+exp(-a(theta-b)))` over an observation carrying neither `a`
nor an item reference. Whoever implemented it would have hardcoded two constants, and
those constants would have silently defined the entire ability scale while every test
passed. An observation with no item is now *not theta-eligible*, explicitly, and the
evidence drawer says so.

### M05 — Question Intelligence (3,614 LOC, 75 tests, 11 gates)

Ten endpoints. The bridge between the item bank, the learner model and the evaluator.

| File | Responsibility |
|---|---|
| `models_irt.py` | 2PL, 3PL and GRM over a fixed ability grid |
| `selection.py` | CAT selection by maximum Fisher information, with content balancing, exposure control and freshness |
| `session.py` | Per-session theta seeding, observation and close |
| `bank.py` | Item bank loading, health and exhaustion reporting |
| `simulation.py` | CAT vs fixed-form comparison across the mis-specification grid (408 lines) |

A fixed **fallback playlist** was built on day one — eight short items that are
broadly answerable — so the interview never stalls when selection exhausts the bank.
The reasoning is recorded in the file: these are deliberately not good CAT items, and
if the playlist is being hit often that is the bank-health console telling you what to
author next.

### M13 — Evaluation Engine (7,766 py + 3,721 ts, 135 tests, 25 gates)

Seventeen endpoints plus a React evidence-drawer UI.

| File | Responsibility |
|---|---|
| `rubrics.py` | Rubric-as-schema loading and versioning |
| `evaluator.py` | The blind scoring pass |
| `evidence.py` | Verbatim span extraction and offset/checksum verification |
| `ensemble.py` | Self-consistency ensemble and the adjudicator |
| `calibration.py` | QWK, Krippendorff α, ECE, length-bias β, isotonic fit, and the display gate (377 lines) |
| `projection.py` | The blind projection — strips candidate identity before scoring |
| `coverage.py` | Key-point coverage checking |
| `emit.py` / `adapters.py` | The outbound path to M04 and the seams other modules plug into |

**The display gate is the mechanism, not the mapping.** `evaluate_gate()` encodes the
promise that a dimension the system cannot score accurately shows qualitative feedback
and *no number*, and says so out loud. Five conditions, each with a human-readable
reason string, resolved at render time from the fitted model:

```
QWK_OVERALL_MIN   = 0.70
QWK_DIMENSION_MIN = 0.60
LENGTH_BIAS_MAX   = 0.15
ECE_MAX           = 0.10
```

Calibration is **keyed on `ensemble_config`**, because a median of three is a
different estimator from a single draw. Without that key, a Practice-mode score would
silently borrow the confidence of a full ensemble.

### M15 — Company Guider (12,665 py + 3,550 ts, 260 tests, 35 gates)

Thirty endpoints; the largest module and the only one with a complete V1 API surface.

| Area | Files |
|---|---|
| Trust & verification | `trust.py`, `verification.py` — trust as a function of `source_type × block`, and the four-state promotion rule |
| Submission loop | `submissions.py`, `archive.py` — student submissions and placement-cell archive import, kept structurally distinct |
| Ingestion | `ingest/fetcher.py`, `robots.py`, `extract.py`, `validate.py`, `pipeline.py` (1,428 LOC) |
| Ranking | `ranking.py` — likely-question ranking with a multiplicative personalisation term |
| Generation | `llm.py`, `talking_points.py`, `jobs/` |

**The compliance box is enforced in one function**, so "did we honour it" is
answerable by reading forty lines rather than auditing call sites: robots.txt honoured
always including careers paths, curated official domains only, no login-walled
content, 1 request per domain per 10 s, max 200 requests/day/domain, identifying
User-Agent, extracted facts plus a ≤300-character excerpt stored rather than copies,
takedowns honoured. A robots.txt that cannot be read is treated as **disallow** — the
opposite of the usual convention, chosen because failing closed costs a delay and
failing open costs someone else their stated wishes.

**The ranking formula, and why it multiplies:**

```
likelihood = (0.35·frequency + 0.25·recency + 0.15·source_trust + 0.15·role_match) / 0.90
score      = likelihood × (1 + 0.6·gap_severity)
```

The specification originally wrote personalisation as a fifth additive term. An
additive term gives the same absolute lift to a question asked by every student and to
one asked by nobody, which is backwards. Multiplying makes a gap matter *in proportion
to how likely the question is*, and protects the property an additive term could not:
a near-zero likelihood stays near-zero however weak the student is, so nothing
irrelevant can be personalised onto the top of the page.

### Platform_Core v0.6.0 (2,105 py + 1,165 ts, 56 tests)

Public, MIT-licensed, tagged v0.1.0 → v0.6.0 across the quarter. Contents listed in
[01_System_Modules](../01_System_Modules/). Two contracts — `EvidenceRef` and
`VersionStamp` — were promoted here *after* two modules had written incompatible
copies; in the `VersionStamp` case M04 had declared `str` fields with invented
defaults and M13 had declared `str | None`, and posting M13's shape to M04 would have
been a 422 that nobody had hit only because the emit path was not yet wired.

**Three releases landed on the last day of the window, each caused by a module trying
to use the package and failing.** That is the intended failure mode of a shared
contract and worth stating as such rather than as churn:

| Release | Cause |
|---|---|
| v0.5.0 | The 19-module registry reported M01, M02 and M05 as `implemented=False` while all three had running repositories. `module_status()` renders that flag as *"Not implemented yet… callers can tell 'not built' from 'broken'"* — a module that **is** built and says that has inverted the sentence's only purpose. |
| v0.5.1 | `CORE_VERSION` in the TypeScript entry point had reported `"0.3.0"` through two releases. Nothing imported it, which is why it survived; a version string misreporting itself inside the provenance package is the failure the package exists to prevent, in its own source. |
| v0.6.0 | `MasteryValue.n_direct` was a required field, so a surface with a mastery state but no access to M04's evidence ledger had to pass `0` — and `n_direct: 0` renders as *"tested 0×"* beneath a strong bar. A fabricated fact, produced by the type signature of the component built to prevent fabricated facts. M02's first coverage row hit it. |

All six module repositories are pinned to v0.6.0, and the manifest, the Python pin, the
npm pin **and the lockfile** were moved together — see the debt table below for why that
last one is called out.

---

## 4. Engineering discipline

These are the practices that make the numbers in section 07 trustworthy.

**Acceptance gates are tests, not a document.** Each module marks its release-blocking
criteria with a pytest marker tied to the specification section:

```python
markers = ["gate: release-blocking acceptance gate (spec §13)"]
```

87 such gates exist and all pass. `pytest -m gate` is the release check.

**No test opens a socket.** The rule is stated in M13 and holds across all six
modules: the LLM regression harness needs a network and a key, so it is a job
(`python -m ...jobs.suite`), never a pytest test. This is what makes the 685-test
suite runnable offline, in CI, on a marker's laptop, with no API key. M01 and M02
enforce it a step further — their degradation tests seed the dependency probe cache
directly instead of inferring "the upstream is down" from a closed port, so the tests
cannot quietly turn green-but-meaningless on a machine that happens to be running M04.

**Degradation is tested, not assumed.** Every module declares upstreams in
`module.json` with an `on_missing` sentence written for a student to read, probed at
request time and cached ~30 s. M15 has dedicated `test_degradation.py` and
`test_degraded_validation.py` suites.

**Additive schema repair on startup.** `SQLModel.metadata.create_all()` creates missing
tables but never alters an existing one, so adding a field leaves every developer's
database one column short and the next query dies — a broken page, on a working
machine, caused by pulling. `ai_core.schema_repair` compares model metadata against
the live database and issues `ALTER TABLE ... ADD COLUMN`. Additive only: it never
drops, renames, retypes or reorders, and a column that cannot be added safely is
reported and skipped rather than guessed at.

**Reproducible orchestration.** `start_company.bat` runs one module; `start_all.bat`
reads `depends_on`, finds sibling repositories checked out beside the current one, and
launches those it finds into the same terminal window. A sibling not on disk is
skipped silently, because that is the normal case and not an error. Running one then
the other is the fastest way to watch degradation switch on and off.

---

## 5. Known implementation debt

Carried forward into Q2 deliberately, and listed here rather than discovered later.

| Item | Detail |
|---|---|
| **Duplicated launcher scripts** | `control.ps1`, `launch.ps1`, `pane.ps1` (692 lines) now copied into **six** repositories. Ignoring line endings the diffs are 0–10 real lines. Two drifts have already been found and fixed by hand — M04's `launch.ps1`, and M05's copy which documented `start_eval.bat`, M13's launcher, because the files were copied from M13 and the strings never followed. The second one is the argument: a copied file drifts in its *prose* long before its logic, and prose is what a new contributor reads. Belongs in Platform_Core. |
| **`PORTS.txt` has forked** | M04's copy carries an `INTERNAL / OPS APPS — 83xx` section the others have never seen. Port allocation is a platform-wide namespace and two repositories already disagree about it. |
| **`schema.py` is a stale fork** | M15's local `schema.py` is a near-verbatim copy of `ai_core.schema_repair` — same four functions, same private helpers — and `app.py` imports the local one. Should be deleted in favour of the package. |
| **Design tokens dual-defined** | Core's components render with `bg-surface` / `text-ink` / `bg-brand`, and Platform_Core's `styles.css` plus each module's `theme.css` define them with *different values*. Whichever stylesheet loads last wins. Now four module stylesheets rather than two. |
| **`keys.py` duplicated** | Identical credential loader in M13 and M15. |
| **No gates in M01 or M02** | Both specifications define acceptance criteria (§13); neither module marks a single test with the `gate` marker, so `pytest -m gate` in those repositories collects nothing. The platform gate total is unchanged at 87 across six modules, which flatters the two newest. |
| **Two vocabularies for one state** | M02's API says `not_measured` (its specification §6.5); `ai_core.mastery` and M04 say `not_tested`. The same fact under two names, mapped in one place in M02's frontend. Whichever word wins should win platform-wide before a third module picks a side. |

**Resolved during the window, recorded because the mechanism matters more than the fix:**

| Item | How it surfaced |
|---|---|
| **`CORE_VERSION` stale** | Was `"0.3.0"` against manifests saying `0.4.0`. Fixed in Platform_Core v0.5.1; all four version surfaces now move in one commit. |
| **Frontend pin never actually applied** | M15's `package.json` declared Platform_Core `v0.4.0` while `package-lock.json` resolved `@ai/core` to the commit tagged **v0.2.0** — two releases behind, silently, because `npm install` does not re-resolve a lockfile entry that still satisfies the range. The declaration had been moved in an earlier commit and the lock had not. Both are now on v0.6.0, verified by reading `node_modules` rather than the manifest. This is the sharpest instance of the general failure this section is about: *a pin is not a fact until the artefact it produces is inspected.* |
| **Repository names not matching folder names** | `scripts/launch.ps1` derives a sibling module's folder from the last path segment of the `repo` URL in `module.json`, so a mismatch makes `start_all.bat` skip a module that is checked out and running — silently, since an absent sibling is the normal case. M02 and M01 shipped as `jd-parser-coverage` and `resume-ingestion` while three manifests named `JD_Parser` and `Resume_Ingestion`. Corrected; M15's own checkout folder is the last mismatch and carries a junction until it can be renamed. |

None of these affect correctness of the results in section 07; all are structural
tidiness that gets more expensive the longer nineteen repositories exist.
