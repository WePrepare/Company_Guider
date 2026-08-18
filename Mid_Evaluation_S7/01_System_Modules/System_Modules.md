# 01 — System Modules

**Quarter 1 of 4 · Mid-Evaluation S7**

---

## 1. The decomposition

The platform is specified as **nineteen modules**. The agents in the architecture
diagram are *runtime services*; the modules are the *units of implementation*, and the
mapping between them is many-to-one. This distinction matters for the evaluation: a
module is what one person owns, tests and releases, whereas an agent is what the
student experiences.

| # | Module | Architectural component | Purpose |
|---|---|---|---|
| M01 | Resume Ingestion & Claim Extraction | Master Orchestrator (Context Builder) | Converts an uploaded resume into structured, defensible claims — each with a subject concept, extracted quantifiers and a ladder of probe questions — rather than a keyword list or an ATS score. |
| M02 | JD Parser & Coverage Planner | Master Orchestrator (Context Builder) | Turns a pasted job description into a weighted requirement set and a coverage plan allocating the interview's question budget across those requirements. |
| M03 | GitHub Analyzer & Authorship Forensics | Master Orchestrator (Context Builder) | Snapshots a linked repository, estimates how much the student actually authored, and extracts embedded engineering decisions into questions only the real author can answer. |
| **M04** | **Candidate Skill Graph & Memory Core** | Master Orchestrator (Profile Diff) + Vector DB | Maintains the concept graph and, per student, an uncertainty-aware belief about mastery that decays over time. Every module reads it before acting and writes evidence-linked observations after. |
| **M05** | **Question Intelligence** | Shared service (all assessment agents) | Owns the question bank, generates items grounded in the student's own material, calibrates item difficulty from real response data using IRT, and selects each next question adaptively. |
| M06 | Mock Interview Engine | AI Interviewer Agent | Plans and runs a multi-round interview from a JD — persona selection, time budgeting, probing until understanding breaks, replanning mid-session. |
| M07 | Live Coding Surface & Auto-Judge | DSA Agent | Real editor and sandboxed runtime; executes submissions against hidden tests, measures complexity empirically and from the AST, records the coding trace. |
| M08 | System Design Canvas | AI Interviewer Agent | Typed diagramming canvas whose output is an exact graph rather than an image, allowing deterministic trade-off probes. |
| M09 | ML / Research Viva | AI Interviewer Agent | Interrogates the student's own ML project the way a thesis examiner would. |
| M10 | Aptitude & Online-Assessment Engine | DSA Agent | Reproduces Indian campus OA patterns — sectional cutoffs, negative marking, one-way navigation, a hard clock. |
| M11 | Voice & Conversation Engine | AI Interviewer / GD Agent | Full-duplex spoken loop: capture, endpointing, streaming transcription, streaming synthesis, barge-in within 350 ms. |
| M12 | Multimodal Analysis Suite | Evaluation Pipeline | Four channels of delivery measurement, each quality-gated and operationally defined. Measures observable behaviour only. |
| **M13** | **Evaluation Engine** | Evaluation Pipeline | Rubric-anchored scores in which every dimension must cite a verbatim span of the answer or be rejected. Blind, ensembled, adjudicated, calibrated. |
| M14 | Group Discussion Arena | GD Agent | GD in three configurations — AI panel, the student's own friends, hybrid rooms — scoring contribution versus domination. |
| **M15** | **Company Guider** | Company Pulse Agent | Per-company briefs from verified submissions, placement-cell archives and official sources. Every fact carries a source, retrieval date and corroboration count. |
| M16 | Counselor, Study Plan & Readiness Forecast | Master Orchestrator (Intervention Engine) | Detects plateaus and regressions, walks the prerequisite graph to the real bottleneck, issues at most three grounded actions. |
| M17 | Communication Coach | Evaluation Pipeline | Converts delivery signals into drills built from the student's own recordings. Coaches structure and intelligibility, never accent. |
| M18 | Integrity & Anti-Impersonation | Evaluation Pipeline | Treats collapse under probing as the primary integrity signal. Nothing auto-fails; every flag is evidence-linked and appealable. |
| M19 | Reports, Evidence Ledger & Dashboards | Response assembly / Object Store | Renders student, placement-cell and research views from a single append-only evidence ledger. |

**Bold = implemented in Quarter 1.**

---

## 2. What was built this quarter, and why these four

Phase 1 of the roadmap is called **"The Spine"**, and its goal is stated as: *a scored
answer that a human rater agrees with, and a candidate object worth writing to.*
That sentence selects the modules.

| Module | Why it is in the spine |
|---|---|
| **M04 — Skill Graph & Memory** | The candidate object worth writing to. It is the root of the dependency graph: eighteen modules read it and it reads none of them. Nothing else can be validated until there is somewhere to write an observation. |
| **M13 — Evaluation Engine** | A scored answer a human agrees with — the other half of the same sentence. It is also the module the whole research contribution rests on. |
| **M05 — Question Intelligence** | The link between them. It produces the item, carries the IRT parameters that make an observation interpretable, and closes the loop M04 → M05 → M13 → M04. |
| **Platform_Core** | Not a module — the shared foundation the other three depend on. Extracted rather than planned, once the same contract had been written twice. |
| **M15 — Company Guider** | The exception. A Phase-3 module built first, deliberately: it is the only module useful to a student on day one with no other module running, which made it the right vehicle for proving the degradation contract end to end. |

### The dependency shape

```
                 Platform_Core   (versioned package, pinned by tag)
                        |
      +-----------------+-----------------+------------------+
      |                 |                 |                  |
    M04               M05               M13                M15
 Skill Graph     Question Intel.    Evaluation        Company Guider
  (root)              |  ^              |                   |
     ^----------------+  +--------------+                   |
     |   theta / mastery                |  observations     | optional
     +----------------------------------+-------------------+  theta read
```

M04 has an **empty** `depends_on` list, and that is the design: it is the root, so
there is no upstream whose outage becomes its outage.

---

## 3. The three platform-wide rules every module implements

These are not aspirations; each is enforced in code and covered by release-blocking
gate tests in every module that ships.

**Rule 1 — Every fact shows its source.** No rendered claim without provenance:
source, retrieval date, corroboration count. In M15 this is the verification state
machine; in M13 it is the mandatory evidence span; in M04 it is the evidence drawer
behind every mastery number.

**Rule 2 — A missing input narrows the SCOPE of what we show, never the quality, and
never silently.** A module must not crash because an upstream is down. It drops the
feature that needed it, *names the missing module to the student*, and renders
everything else. Implemented once in `ai_core.dependencies` and rendered by the
`DependencyAlert` / `DegradedSection` components.

**Rule 3 — "Not measured" is never zero.** A state with no evidence renders as absent,
not as 0.0. Encoded in `ai_core.mastery`: `mastery_p` is `None` when there is nothing
to claim, and the type system makes rendering a number for `not_tested` impossible.

---

## 4. Module status at Q1 close

| Module | Repository | Status | LOC | Tests | Gates |
|---|---|---|---|---|---|
| Platform_Core | `MNEMOS-PREP/Platform_Core` (public) | v0.6.0 released | 2,105 py + 1,165 ts | 56 | — |
| M01 Resume Ingestion | `MNEMOS-PREP/resume-ingestion` | Skill extraction only | 593 py + 1,202 ts | 9 | 0 |
| M02 JD Parser | `MNEMOS-PREP/jd-parser-coverage` | Skill extraction + gap | 802 py + 1,446 ts | 13 | 0 |
| M04 Skill Graph | `MNEMOS-PREP/Memory` | Working | 7,177 py | 137 | 16 |
| M05 Question Intelligence | `MNEMOS-PREP/Question_Intelligence` | Spine complete | 3,614 py | 75 | 11 |
| M13 Evaluation Engine | `MNEMOS-PREP/Evaluation_Engine` | Working + UI | 7,766 py + 3,721 ts | 135 | 25 |
| M15 Company Guider | `MNEMOS-PREP/Company_Guider` | V1 API closed | 12,665 py + 3,550 ts | 260 | 35 |
| M03, M06–M12, M14, M16–M19 | — | Specified, not started | — | — | — |

**Totals: 34,722 lines of Python, 11,084 of TypeScript, 685 tests passing, 87 release-blocking acceptance gates.**

**M01 and M02 are counted honestly and they are the thinnest rows in the table.** Both
landed at the end of the window as Phase-1 ingestion spines: each has a backend, a
two-screen frontend, a launcher and a `/v1/deps` surface, and each implements a
*fraction* of its specification — M02 meets 2 of its 16 functional requirements, M01
meets 1 of 20. Neither declares a release-blocking gate yet, which is why the gate
total is unchanged at 87 despite two more repositories. Each repository's README states
its own shortfall requirement-by-requirement rather than leaving the LOC figure to
imply completeness.

What they do carry is the platform's trust discipline, and that was the point of
building them before the deep extraction work: every `concept_id` they publish records
whether M04's ontology confirmed it or an offline fallback table guessed it, and M02's
coverage endpoint returns `null` rather than `0.0` when nothing has been measured.

Every one of the thirteen unbuilt modules has a complete written specification in
`plan_in_depth/` — functional requirements, acceptance criteria, edge cases, test plan
and build order. "Not started" means no code, not no design.

---

## 5. Why nineteen repositories rather than one

Each module is an independently cloneable, installable, runnable repository. A
developer working on M15 does not need the other eighteen checked out. Shared code is
a **versioned dependency pinned by tag**, never a copied folder:

```
Frontend   "@ai/core": "github:MNEMOS-PREP/Platform_Core#v0.6.0"
Backend    ai-core @ git+https://github.com/MNEMOS-PREP/Platform_Core@v0.6.0#subdirectory=python
```

The reason is stated in the package itself: if each module owned a copy of the
provenance components they would drift, and *"every fact shows its source"* would
quietly stop being true in whichever module fell behind — **while that module's own
tests kept passing.** Pinning by tag makes divergence a deliberate, visible act, and
lets each module upgrade on its own schedule rather than on someone else's.

### What Platform_Core owns at v0.6.0

| Layer | Contents |
|---|---|
| Frontend `@ai/core` | `SourceChip`, `VerificationBadge`, `CommunityTray`, `ContestedFact`, `StaleBadge`, `CompanySaysVsStudentsReport`, `DependencyAlert`, `DegradedSection`, `DependencyTable`, `MasteryBar`, `NotYetTested`, plus chrome and the API client |
| Backend `ai_core` | `config`, `db`, `modules_meta` (the 19-module registry), `dependencies`, `evidence` (`EvidenceRef` + resolution), `concepts`, `mastery` (the five states), `timeutil`, `schema_repair`, `versions` (`VersionStamp`) |

Two of these — `EvidenceRef` and `VersionStamp` — were promoted into the shared
package *after* two modules had independently written incompatible copies. That is
recorded in the package source as the reason the contract exists, and it is the
clearest Q1 evidence that the module boundary discipline is working as intended.
