# M15 — TODO · Company Guider


> **Completion: 100%** — 26 of 26 functional requirements met. Every requirement has shipped code and a test: the last four (drive variants, ratings aggregation, claim reports, preparation coverage) were pinned on 2026-12-02, and the drive-variant test found a defect, now fixed — a variant's page dropped the company's own facts. Everything above runs on a seeded demo set plus imported public drive postings (since 2026-10-14), not the placement cell's own data.
>
> _Method: `(met + ½ × partial) ÷ total`, audited against shipped code, 2026-08-28; re-checked 2026-10-04 and 2026-10-17: unchanged; re-checked 2026-12-02: the four untested requirements have tests (92% → 100%). One measure applied the same way to all nineteen modules so they compare; it counts requirements, not screens or gates._

Running list for **M15 Company Guider**.
Spec: [M15_Company_Guider.md](M15_Company_Guider.md)

> **Read this first when starting a session on M15.** It is the running state
> of the module: what is done, what is next, and what is deliberately deferred.
> Update it as things land — a stale list is worse than no list, because the
> next session trusts it.

- **Phase:** 3 · **Owner:** E3 · **Ports:** API `8115`, web `5215`
- **Repo:** `Company_Guider`

Legend: ✅ done · 🟡 partly done · ⬜ not started

### 2026-10-05/16 — real drive postings, plain words, one search

- ✅ **`Backend/import_drives.py`** (`95c6e44`, abhinav): imports real drive
  postings as companies and drive variants, idempotently. Run on this
  machine's dev db on 2026-10-14: +57 companies, +79 variants. The same commit
  fixed a 204 route that newer FastAPI rejected.
  ⬜ **What it imported needs a pass** (the user's call): drive names are the
  postings' raw titles, and 54 of the 83 variants carry no role archetype.
- ✅ **The process in words** (`baa8dec`): "The process has 1 round: written
  test", read from the claim's structured half — the stored text is the
  claim's corroboration key and stays exactly as reports wrote it.
  Snake-case sectors are shown in words, and the gap topic is capitalised
  where it starts a sentence.
- ✅ **Hosted in the shell, the search palette is the shell's** (`f8ea9be`):
  Ctrl+K opened two palettes; the hosted AppShell drops its own and the
  shell's lists the company's sections. Overlays fade in.
- ✅ **No module ids or spec references on a student's or officer's page**
  (`38267d3`): "the requirement set M02 builds" became "the requirements its
  job-description page lists"; "needs M04" reads "needs your skill graph";
  the review queue's labels are Experiences and Corrections, not §6.7 and
  FR-15.14; Operations names services. Counts of one are singular ("asked in
  1 report"); the coverage and talking-points notes say what a student needs
  instead of arguing the design. "Running locally? port 8115" renders in
  development builds only.
- ✅ The setup guide's "same code" table moved to 5 Oct, and step 7 says to use
  Edge for the interviewer's voice (`ddb9106`).
- No requirement moves. Counted 2026-10-17 with the other modules stopped:
  **272 passed**, **35** gates. Two degradation tests expect M02 and M04 to be
  down and fail while they run.

### 2026-10-04 — plain words, and the staff landing

- ✅ PageHeader on the search screen; the company page's header at the
  platform's title size; "student reports" instead of "the corpus" wherever
  a student reads it.
- ✅ `useDriveVariants` and `DriveVariant` exported for the shell's welcome step
  and settings, which pick the drive a student is sitting.
- ✅ The review-queue and claim-report hooks exported, so a placement officer's
  first page counts what is waiting.
- ✅ Frontend on Platform_Core v0.13.0.

### 2026-10-03 — "Practise this format" practises this format

- ✅ **The button plans from the drive.** It linked `/mock?company=`, which
  M06 never read, under a callout promising "this company's reported round
  format" opening on the student's weakest topic — a general interview every
  time. It is now one button per drive (`/variants`), each sending the drive
  to M06, which asks M02 for that drive's requirement set (`/jds/from-drive`)
  and plans from it. With no reported drive, the page says so and offers the
  JD screen. The callout states what the plan is built from, and the weakest
  topic as a fact, not as a promise about the first question.
- ✅ **`keys.py` reads the `keys.txt` beside the repos** (and `AI_KEYS_FILE`).
  `test_keys_location.py`.

### 2026-10-03 — Platform_Core v0.12.0: the placement cell's routes

- ✅ **Staff routes take `require_role(placement_officer, admin)`**: the
  review queue and review, claim reports and their resolve, curating and
  fetching official sources, generating talking points, takedowns, the cost
  log and page refresh. `assert_staff_only` finds all of them from the OpenAPI
  document. **Reading** the official sources and the fetch log stays open: that
  is the student's "where this came from" view, and transparency was the
  screen's own argument for existing.
- ✅ **Found: the review queue de-anonymised its submitters.** The model says
  of `candidate_id`: "stored, but never rendered when anonymous". The queue
  sent the whole row, author included, to the reviewer's browser. It now
  sends `null` for an anonymous submission (`QueuedSubmission`).
- ✅ **M04's theta call sends the platform secret** from `ai_core.service`
  (always: M04's service routes are never open now).
- ✅ **Frontend on the platform session.** `lib/staff.ts` is the signed-in
  role, not a `?staff=1` flag; standalone, `?as=placement_officer` signs in
  as staff. A company page names `for_candidate` only for a student, so a
  placement officer gets the page rather than a 403.

### 2026-10-02 — an ask from M06

- ⬜ **Link "practise for this company's role" to `/mock?jd={id}`.** M06's
  setup honours `?jd=` since its day 13 and tailors the session, through M02,
  to that posting's requirements.

### 2026-10-02 — who may ask

- ✅ **Platform_Core v0.6.0 → v0.11.0** (backend; frontend v0.7.1 → v0.11.0).
- ✅ **`candidate_guard` on the router.** It reads a student named in the
  path, or in the query as `candidate_id`, `for_candidate` or `ranked_for`.
  Writes that name a student in the body — handoffs, the helpful vote, claim
  reports, submissions — check that student. A submission is deleted only by
  the student who wrote it. `tests/test_guard.py` covers it, and removing the
  guard fails it.
- ✅ **M04 is told which student a page is for.** Its theta route now
  answers only for the student named (M04's own guard reads the query since
  v0.11.0). M15 sent only the service secret, so the preparation block would
  have vanished the day M04 was locked down.
- ✅ **The frontend says who is asking** (`setIdentityHeaders`), reading M01's
  shared candidate id first so the shell presents one student.
- ✅ **The `/admin/*`, `/submissions/queue` and `/submissions/{id}/review`
  routes checked nobody** — fixed 2026-10-03, see above.

---

## 0. Ideas and scouting

Things worth building that did not come from the spec — usually from reading
somebody else's implementation. **New ideas go at the top of this section.**

The rule we keep arriving at: borrow a **technique**, not a **component**. The
platform's contracts — character offsets, per-fact provenance, permanent
evidence — are more demanding than general-purpose tools assume, so integration
usually costs more than reimplementing the one idea we actually wanted.

## Scouting verdict: company-research-agent — **do not adopt**

[guy-hartstein/company-research-agent](https://github.com/guy-hartstein/company-research-agent)
(Python/FastAPI + LangGraph + React, Apache-2.0). Multi-agent pipeline that
researches a company via Tavily and writes a markdown report with Gemini and
GPT.

Not because it is bad. Because it is, close to line by line, the architecture
this module's spec was written to reject.

| What it does | What the M15 spec says |
|---|---|
| Generates a synthesised narrative report | **Trap 1**: *"Letting a model write the page from its training data ... the single worst possible failure of this module."* V1 generates **no factual prose at all** |
| On-demand report | *"not as a report generated on demand, but as a **living company page**"* |
| No per-fact source URLs | **FR-15.3 (P0)**: every fact carries source, retrieval date, corroboration count |
| Tavily-driven web discovery | **FR-15.21 (P0)**: hand-curated official URLs, *"no automated domain discovery"* |
| One relevance score (0.4) filters everything | **FR-15.19 / Trap 3**: trust is `source_type x block`, not one number |
| Broad web crawl is the engine | **FR-15.28**: broad allowlisted crawl is **P2, deferred to V2** |

Line 125 of the spec settles it: *"Note what this page does not contain: a
single generated factual sentence."*  That tool's entire output is generated
factual sentences.

It would also add four API keys (Tavily, Gemini, OpenAI, Google Maps) to a
platform whose suite currently runs offline with none.

### ⬜ Worth taking: the node decomposition

`CompanyAnalyzer / IndustryAnalyzer / FinancialAnalyst / NewsScanner` ->
`Collector -> Curator -> Briefing -> Editor`. Separating **gather** from
**curate** from **render** is the right shape, and it maps onto brief assembly
cleanly — we would render structured claims where they render prose.

### ⬜ Worth taking: async job plus polling

Worth noting M01 deliberately **rejected** this: a parse takes 300ms and a queue
would buy nothing. M15 is the opposite case — assembling a page from archives,
submissions and official sources is genuinely slow. This is where the pattern
earns itself.

### ⬜ One legitimate narrow use

FR-15.21 requires hand-curated official source URLs. A tool that **proposes
candidate URLs for a human to approve** is not automated discovery; it is a
research aid for whoever does the curating. Off the student-facing path
entirely, and it does not touch the provenance contract.

---

## 1. Where the module stands

| | |
|---|---|
| Status | **Built, and audited against the spec on 2026-08-28; re-checked 2026-10-04 and 2026-10-17, unchanged.** |
| Backend tests passing | **272** |
| Release gates (`-m gate`) | **35** |
| Frontend | **12 screens** |
| FR coverage | **22 of 26 met, 4 partially** — see the completion line above |

*Counted 2026-10-17 by running the suite, not by reading this file. This row
said "Not started" until 2026-08-28, written before the module was and left
standing after 260 tests, 30 routes and 12 screens had landed — the exact
failure the header warns about.*

---

## 2. Next

1. ✅ ~~The four partial requirements~~ — done 2026-12-02.
   `tests/test_variants_ratings_preparation.py` (12 tests) pins FR-15.1, FR-15.11
   and FR-15.18; claim reports were already pinned by `test_corrections.py`.
   **Fixed on the way (FR-15.1):** `service._claims_for` read only a variant's own
   claims, so choosing a role hid the company-wide facts and `role_match`'s 0.5
   (§6.9) never applied. A variant's page now reads its claims and talking points
   plus the company-wide ones, never another variant's. Experience reports stay
   strictly per variant (a report with no variant is not company-wide content).
   Suite 284 passed. Ruff: the new and changed files are clean; 11 older errors
   remain elsewhere (`jobs/news.py` and others).
2. **Real placement-cell data.** `import_drives.py` brings in real postings
   (2026-10-14), and they need a pass: raw titles, 54 of 83 variants with no
   role archetype. Question coverage still waits on the placement cell's archive.

---

## 3. Deferred — inter-module

Not gaps in M15. Each needs a module that is not built or not wired yet, and
each is listed so it is not mistaken for an oversight.

_To fill in._
