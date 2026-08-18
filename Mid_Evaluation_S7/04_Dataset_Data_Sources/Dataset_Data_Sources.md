# 04 — Dataset / Data Sources

**Quarter 1 of 4 · Mid-Evaluation S7**

> **This is the weakest section of the mid-evaluation, and the weakness is
> structural rather than accidental.** Q1 built the *instruments* that collect data —
> schemas, validators, import paths, annotation guidelines, consent design. It
> collected almost no data, because the two things that gate collection (ethics
> clearance and a placement-cell agreement) are external dependencies that have not
> closed. Everything below states target versus actual rather than target alone.

---

## 1. The six planned datasets

| ID | Dataset | Contents | Y1 target | **Actual at Q1** | Purpose |
|---|---|---|---|---|---|
| **D1** | Rated Q&A | question, answer (text + audio), rubric scores from 3 raters, evidence spans | ≥ 800 items | **0** | Calibration, Claim 1, `IIB-Bench` release |
| **D2** | Item response matrix | candidate × item × outcome | ≥ 8,000 responses | **0 real** (simulated only) | IRT calibration, Claim 2 |
| **D3** | Multimodal aligned | audio + video features + transcript + human delivery ratings | ≥ 300 sessions | **0** | Fusion model, Claim 4 |
| **D4** | Experience corpus | verified post-drive student submissions | ≥ 400 submissions | **0 real** (seeded demo only) | Company Guider, question freshness |
| **D5** | Outcome labels | candidate → drive → stage reached → result | ≥ 200 labelled | **0** | Predictive validity — the moat |
| **D6** | Regression / adversarial suite | frozen cases with expected behaviour | ~250 cases | **9** | CI gate |

All datasets are to be versioned with **DVC**; the released subset promoted to a
HuggingFace Dataset with a Gebru-style datasheet (motivation, composition, collection
process, preprocessing, uses, distribution, maintenance).

---

## 2. What *does* exist — the authored assets

These are hand-built knowledge artifacts rather than collected data, and they are real
deliverables of Q1.

### 2.1 The concept ontology — 120 concepts

`Memory/packages/knowledge/ontology/concepts.yaml`, 1,159 lines.

Phase-1 scope is DSA + CS core + communication. The year-end target is 450, and growth
is an **append to this file, not a migration**. The domains `ml`, `system_design`,
`aptitude` and `tooling` are declared with no concepts yet, deliberately: at 180
concepts the granularity check fails by construction because M05 cannot seed 3+
calibrated items per concept that fast, and a thin correct ontology beats a large
wrong one.

**How it was built, and why that matters for the viva:**

1. University syllabi for DSA, OS, DBMS, CN, OOP — our own institution's.
2. Company topic tags from public LeetCode / GfG company lists (topic names only, never content).
3. Communication constructs from the M12/M17 feature list.

> *"It was NOT produced by asking a model for 120 concepts. That returns a plausible
> list with wrong prerequisites and inconsistent granularity, and every downstream
> number inherits the mess."*

**Sizing rule:** a concept is right-sized if a 60-minute session can meaningfully test
4–8 of them and a student would recognise the name. "DSA" is too coarse to act on;
"Kadane's algorithm" never accumulates enough observations to estimate anything from.

**Review status is `reviewed: false`.** Phase-1 exit is gated on a faculty member
walking the prerequisite edges once, edge by edge, in the ontology browser. Until that
flag flips, `GET /v1/concepts` reports the file as a defensible draft rather than
implying an authority it does not have. **This faculty review has not happened and is a
Q2 dependency.**

### 2.2 The seed item bank — 12 items

`Question_Intelligence/.../bank/dsa_verbal.yaml`, 343 lines, 12 items:

```
hashing_average_lookup      recursion_base_case       complexity_amortised
hashing_collision_strategies recursion_vs_iteration   complexity_big_o_meaning
hashing_bad_hash_function   recursion_memoisation     sorting_stability
joins_inner_vs_left         trees_bst_worst_case      graphs_bfs_vs_dfs
```

Against a Phase-1 target of **1,200**. The file states its own status honestly: this
is not the Phase-1 bank, it is *the shape* — enough to exercise selection, the cold
start and the round-trip into M13, plus a worked example of the house style for
whoever authors the rest.

The authoring rules are themselves a contribution, learned from M13's rubric work:

- `difficulty_band` is a judgement about the **concept's depth**, not about how long
  the answer takes. An item that is hard because the phrasing is opaque is a badly
  written item.
- Key points are **NLI-checkable statements, not topics**. "Explains what happens on a
  collision" can be entailed or not; "collisions" cannot.
- The reference answer is *a* good answer, not *the* answer, and the evaluator is told
  so explicitly.
- The first concept listed is primary and becomes mastery in M04; at most two
  secondary.

Plus an 8-item **fallback playlist** (target 10 per round type; `dsa_verbal` is the
only round type authored, and the remaining five have none).

### 2.3 The rubric — 1 of 6 round types

`Evaluation_Engine/.../rubrics/dsa_verbal.yaml`, 105 lines, version `1.0.0`.

Dimensions are weighted, exactly one is `concept_bearing: true` (it is the one that
becomes mastery in M04), and a published hint-penalty ladder is applied **once**, here,
and never re-applied downstream:

```
hints:  0 → 1.00   1 → 0.95   2 → 0.85   3 → 0.70   4 → 0.50   5 → 0.30
```

**Every anchor describes observable behaviour, not a quality adjective.** "Good
understanding" is not an anchor; "Explains the mechanism but misses the worst case"
is. The stated test: if you cannot decide between two levels by pointing at something
the candidate said, the anchor is wrong — revise it rather than asking raters to try
harder.

### 2.4 The adversarial fixture set — 9 cases

`Evaluation_Engine/.../fixtures/dsa_verbal.json`, 196 lines. Doubles as the M05
stand-in and the seed of the regression suite. Cases target the failures an evaluator
most commonly gets wrong: `terse_but_complete`, `verbose_but_empty`,
`confidently_wrong`, `jargon_salad`.

Each case carries `expected_band` as an inclusive `[min, max]` on the 0–4 scale and a
`band_source` field. All nine currently read `hand_set_from_anchors`, and the file
explains why that field exists:

> *"BANDS COME FROM HUMAN CONSENSUS, NEVER FROM A MODEL'S OUTPUT. Snapshotting today's
> scores as the expected band freezes today's bias as tomorrow's ground truth, and
> every real improvement then reads as a regression."*

They are to be replaced wholesale by adjudicated three-rater consensus when annotation
lands.

### 2.5 The curated company source list — 66 companies

`Backend/curation/official_sources.csv`. Hand-curated, one row per company, with
canonical name, aliases, sector, size band, HQ, official domain, and the careers /
engineering-blog / newsroom / life-at URLs. Covers the Indian campus recruiting set —
TCS, Infosys, Wipro, HCLTech, Tech Mahindra, Cognizant, Accenture, Capgemini,
LTIMindtree, Mphasis, Zoho and 55 more.

This is the **allowlist**, and it is the entire crawl surface. There is no open-ended
web crawl in V1, by design.

---

## 3. Data sources by provenance class

The platform draws on four classes, and the trust model treats them differently.
**Trust is a function of `source_type × block`, not of source alone** — a careers page
is excellent evidence about office locations and near-worthless evidence about
interview difficulty. Collapsing that into one per-source scalar would turn the
platform into the company's PR channel.

| Class | Source | Status | Trust characteristics |
|---|---|---|---|
| **Official** | Company careers pages, engineering blogs, newsrooms — 66 curated domains | Pipeline built, allowlist authored | High for facts about the company; **can never alone produce a `confirmed` claim in any block**. A `company_stated` claim can never be `confirmed` at all — it is an attribution, not a verified fact |
| **Student submissions** | Post-drive experience reports: structured rounds, verbatim narrative, Likert ratings | Loop built and tested; **0 real submissions** | Trust banded by age: recent ≤ 12 months, ageing ≤ 24 months |
| **Placement-cell archive** | Years of institutional drive records | Import path built and tested; **no data-sharing agreement signed** | Administrative fact. Wins over students on *process* facts; both shown for questions, because the cell was not in the room |
| **Human raters** | 3 raters per item on the calibration set | Protocol written; **no raters recruited** | The ground truth for Claim 1 |

**Independence is per publisher, not per page.** `origin_key` is `host:<netloc>`, so
four pages on `careers.acme.com` are one source saying the same thing four times.
They cannot corroborate each other into `confirmed` — which is what stops a company
confirming its own marketing.

---

## 4. The annotation protocol (written, not executed)

1. Written guidelines with anchored examples per dimension.
2. Rater training on 30 gold items.
3. Agreement check — **proceed only at α ≥ 0.7**.
4. Double-blind annotation with a 20 % overlap sample for continuous IRR monitoring.
5. Adjudication session for disagreements greater than one level.
6. MFRM severity correction at analysis time.

Raters are paid or credited and named in the acknowledgements. **The guidelines
document ships with the dataset** — that is a large part of why a benchmark gets used.

---

## 5. Privacy, consent and compliance (DPDP Act 2023)

Designed in full; **implemented as product features: not yet**.

- **Lawful basis & notice** — clear, itemised consent per processing purpose
  (practice, institutional reporting, research/dataset release, media retention);
  never one blanket checkbox. Versioned and revocable; revocation triggers deletion
  within 30 days and exclusion from future dataset builds.
- **Purpose limitation** — research use requires research consent specifically;
  institutional dashboards see aggregates by default and individual evidence only with
  a logged access reason.
- **Data minimisation** — video defaults to *feature extraction only, no frame
  storage*. Full video requires separate explicit consent.
- **Anonymisation pipeline** — PII scrubbing (names, roll numbers, colleges), voice
  de-identification preserving the measured features, manual review of a sample before
  release.
- **Rights** — access, correction, erasure and grievance-officer contact implemented as
  actual product features, not policy prose.
- **Security** — encryption at rest and in transit, least-privilege service accounts,
  audit logging on all individual-record access, secrets in a manager.

One rights-related endpoint already exists in M04 (`GET /v1/candidates/{id}/export`),
so the export half of the erasure story is real; the rest is design.

---

## 6. Q2 data plan — what has to happen, in order

| # | Action | Blocks | Owner |
|---|---|---|---|
| 1 | **Obtain IRB / institute ethics clearance** | D1, D3, D5 — everything human-subject | E1 |
| 2 | **Sign the placement-cell data-sharing MoU** | D4 archive import, D5 outcome labels | E3 |
| 3 | Recruit and train ≥ 3 raters; run the 30-item gold agreement check | D1, Claim 1 | E1 |
| 4 | Author the item bank from 12 → 1,200; faculty review of the ontology edges | D2, Claim 2 live half | E3 |
| 5 | Author rubrics for the remaining 5 round types | D1 breadth | E1 |
| 6 | Grow the regression suite from 9 → ~250 frozen cases | D6, CI gate | E1 |

**Items 1 and 2 are not engineering tasks and are the schedule's critical path.** They
should be started before any further code is written.
