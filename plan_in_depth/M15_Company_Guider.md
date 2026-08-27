# M15 — Company Guider

> **Master plan reference:** §41 · **Phase:** 3 · **Owner:** E3 · **Depends on:** M2, M4 · **Feeds:** M2, M5, M6, M10, M16
> **Highest-risk failure in the platform: confident wrongness. The entire design is provenance-first.**
>
> **M15 is a provenance-first, living company intelligence layer that combines official company information with verified student experiences and converts that knowledge into personalised interview preparation.**

---

## 1. In one paragraph

Three days before a drive, a student wants to know: what does this company actually ask, how many rounds, what's the cutoff, what HR questions come up, and am I ready for their bar. Today they get this from a WhatsApp forward, a five-year-old blog, and a senior who half-remembers. We build the reliable version — and crucially, **not as a report generated on demand, but as a living company page** that persists, accumulates a new layer of evidence every placement season, and gets more useful the longer it exists. It draws on exactly two primary sources and never confuses them: **official company material** (what the company *says* — products, technology, recent work, locations, eligibility) and **our own students' post-drive submissions** (what actually *happened in the room* — rounds, questions, difficulty, outcomes). Every rendered fact carries a source, a retrieval date, and a corroboration count; anything with one source lives in a visually distinct community tray. The corpus is the network effect: seniors log their drive, juniors practise on real material, and the loop compounds.

**The core product principle:** don't give students everything the internet knows about a company. Give them the information that helps them succeed in *that specific drive*, show where it came from, show what students actually experienced, and turn the reliable parts into something they can practise.

---

## 2. Reverse-thinking: the user

### 2.1 The moment of use

It is 11 p.m., the drive is in 36 hours, and the student has one question: **"what do I do with the next 6 hours?"** Everything in this module serves that.

Which means: the page must be scannable in 90 seconds, the "likely questions" must be ranked by *their* gaps, and there must be a button that starts practising immediately. A beautiful, comprehensive company report that requires 20 minutes of reading has failed.

### 2.2 The trust problem, stated plainly

A student who follows our advice, walks into the drive, and finds the process completely different will never trust the platform again — and will tell forty people. So:

| Design choice | Why |
|---|---|
| Every fact shows its source and date | The student can judge for themselves |
| One-source facts are visually segregated | We never let a single rumour look like an established fact |
| Contested facts show both versions with counts | Reality is often contested; hiding that is the lie |
| Stale facts are greyed with their age | A 2021 cutoff is not wrong, it's old — say so |
| "We don't know" is a first-class answer | Far better than a plausible guess |
| Company claims are labelled **"Company says"**, never "verified" | Official material is authoritative about what the company *states*, not about whether it's true (§6.2) |
| Student experiences are shown verbatim, not only as extracted claims | *"I expected DSA and barely got any"* carries information no claim record survives |

### 2.3 The company page

```
┌───────────────────────────────────────────────────────────────────┐
│  Zoho Corporation · Software Developer                            │
│  Campus drive: 14 Aug (3 days)   ·   variant: [ Campus SDE ▾ ]    │
│                                                                   │
│  ⚡ START HERE                                                     │
│  Your biggest gap for this company: recursion & problem-solving   │
│  under time. Zoho's round 1 is a 3-hour written coding test —     │
│  no MCQs, no IDE. That's unusual and it's what filters people.    │
│  [ Practise this exact format → 45 min ]                          │
│                                                                   │
│  🧭 THE PROCESS                       confirmed · 11 reports      │
│  1. Written coding test    3 hr    pen and paper, 5 problems      │
│  2. Advanced programming   3 hr    on machine, C, no internet     │
│  3. Technical interview    45 min                                 │
│  4. HR interview           20 min                                 │
│  ⓘ Reported by 11 students · this campus · Aug 2024 – Jan 2025   │
│                                                                   │
│  💻 WHAT THEY ASK                                                 │
│  recursion              24 reports                                │
│  strings                18 reports                                │
│  patterns               16 reports                                │
│  arrays                 11 reports                                │
│  bit manipulation        3 reports                                │
│  ── counts, not percentages: n is small and we say so ──          │
│                                                                   │
│  💬 HR questions (confirmed, 8 reports)                           │
│  · "Why Zoho and not a bigger company?"          ← asked 7/8      │
│  · "Are you okay with a Chennai location?"       ← asked 8/8      │
│  · "Tell me about a time you learned something outside class"     │
│  [ see all 14 ]                                                   │
│                                                                   │
│  ── community-reported · 1 source each · treat with caution ──    │
│  · "They ask you to write code without any built-in functions"    │
│  · "The bond is 1 year"      ⚠ contested: 2 reports say no bond   │
│                                                                   │
│  👨‍🎓 STUDENT EXPERIENCES                            18 reports    │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ Anonymous · 2025 batch · Selected                           │ │
│  │ R1 Written → R2 Advanced → R3 Technical → R4 HR             │ │
│  │ "The written round was easier than I expected but time was  │ │
│  │  the whole game. I lost 20 minutes wanting to compile."     │ │
│  │ Helpful · 17                                    [ helpful ] │ │
│  └─────────────────────────────────────────────────────────────┘ │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ Anonymous · 2025 batch · Rejected at R2                     │ │
│  │ "Technical round was almost entirely my project. Barely     │ │
│  │  any DSA. I had over-prepared for the wrong thing."         │ │
│  │ Helpful · 9                                     [ helpful ] │ │
│  └─────────────────────────────────────────────────────────────┘ │
│  [ see all 18 ]                                                   │
│                                                                   │
│  🏢 COMPANY SAYS            official · zoho.com/blog · 6 days ago │
│  Building an in-house low-code platform and a privacy-first       │
│  office suite; engineering is largely Chennai and Tenkasi.        │
│                                                                   │
│  👨‍🎓 STUDENTS REPORT                                              │
│  Mentorship            ★★★★☆  4.1     (14 ratings)               │
│  Interviewer behaviour ★★★★½  4.4     (14 ratings)               │
│  12 of 18 experiences mention project-heavy technical rounds      │
│                                                                   │
│  🗣️ INTERVIEW TALKING POINTS                                      │
│  "Why Zoho and not a bigger company?"                             │
│    → build around: their in-house platform strategy [src]         │
│    → likely follow-up: "what interests you about low-code?"       │
│  "Why this role?"                                                 │
│  [ Practise these answers → ]                                     │
│                                                                   │
│  💰 COMPENSATION         reported · 6 sources · Jan 2025          │
│  6.5 LPA total · ~4.8 fixed · Chennai                             │
│                                                                   │
│  🎯 YOUR PREPARATION                                              │
│  DSA        ████████░░  recursion is the gap                      │
│  DBMS       █████░░░░░                                            │
│  Projects   █████████░                                            │
│  [ 3-day plan ]  [ Full mock in this format ]                     │
│                                                                   │
│  Last updated 2 days ago · [ Something wrong? ]                   │
└───────────────────────────────────────────────────────────────────┘
```

**"START HERE" is above everything else** because at 11 p.m. that's the only section that matters. The comprehensive detail is below it for the student who has a week.

**Note what this page does not contain: a single generated factual sentence.** Every fact above is a structured claim with a source, a date and a count. The only generated text on the page is the talking-points block, and that is coaching, not knowledge (§6.6). This is a deliberate V1 decision (§6.5), and it removes most of the module's fabrication surface at a stroke.

### 2.4 The submission form (the moat, and it must take 3 minutes)

```
  You gave the Zoho drive on 14 Aug. Two minutes?
  (Your batchmates get this next year. And you unlock the full
   Zoho pack right now.)

  How many rounds did you have?          [ 4 ▾ ]

  Round 1                                                    
  Type      [ Written test ▾ ]   Duration [ 3 hours ▾ ]
  Topics    [recursion] [strings] [patterns] [+ add]
  Questions you remember:
  ┌────────────────────────────────────────────────────┐
  │ Print a pattern of stars in a diamond shape        │
  │ Reverse words in a sentence without library funcs  │
  └────────────────────────────────────────────────────┘
  Difficulty  ○ easy  ● medium  ○ hard

  [ + Round 2 ]

  Outcome    ● Selected  ○ Rejected at R2  ○ Rejected at R3 …

  What surprised you?  (this is the part juniors actually read)
  ┌────────────────────────────────────────────────────┐
  │ Technical round was almost entirely my project.    │
  │ Barely any DSA. I had over-prepared for the wrong  │
  │ thing.                                             │
  └────────────────────────────────────────────────────┘

  One tip for juniors:
  ┌────────────────────────────────────────────────────┐
  │ Practise writing code on paper. I wasted 20 min    │
  │ because I kept wanting to run it.                  │
  └────────────────────────────────────────────────────┘

  Optional — 10 seconds, and it saves us guessing
  Interviewer behaviour   ○1 ○2 ○3 ●4 ○5
  Mentorship signals      ○1 ○2 ○3 ○4 ○5   [ skip ]
  Overall experience      ○1 ○2 ○3 ●4 ○5

  ☑ Post anonymously
  [ Submit ]
```

**Structured fields, not a free-text blob**, so it's machine-usable on submission. **Anonymous by default.** The incentive is immediate (unlock the pack) and social (your juniors). The placement cell nudging this as part of the post-drive routine is what makes it actually happen.

**The two additions matter more than they look:**

- **The narrative field ("what surprised you?")** is rendered verbatim on the company page with a helpfulness count. This is the Glassdoor/Quora value that pure claim extraction destroys — a student writing *"I over-prepared for the wrong thing"* is telling a junior something no structured field captures. We store both and never try to force the narrative into the schema (§3.2.3).
- **The optional Likert ratings** are what let us show *"Mentorship ★★★★☆ 4.1 (14 ratings)"* with a `GROUP BY` instead of running aspect-based sentiment extraction over free text. Four optional radio rows buy us an entire NLP subsystem's worth of output for nothing. They are always skippable and never block submission.

---

## 3. Reverse-thinking: the developer

### 3.1 The ten traps

**Trap 1 — Letting a model write the page from its training data.** It will produce a fluent, plausible, partly-fabricated description of a company's interview process. This is the single worst possible failure of this module. *Counter: **V1 generates no factual prose at all.** Fact blocks are structured claims rendered directly, with source, date and count. The one generative block is talking points, which is coaching rather than knowledge and is claim-grounded anyway (§6.5, §6.6).*

**Trap 2 — Scraping without regard for ToS.** A cease-and-desist to a student project is a bad day, and doing it in a published paper is worse. *Counter: robots.txt honoured, hand-curated official domains only, no login-walled content, rate-limited, and we store extracted structured facts with citations rather than page copies (§6.8).*

**Trap 3 — Treating all sources as equal.** A student's own post-drive report is worth more than a five-year-old aggregator page. *Counter: explicit source-trust weights and a promotion rule requiring independent corroboration (§6.4).*

**Trap 4 — Stale data presented as current.** Companies change their process every year. A 2021 pattern shown without a date is actively harmful. *Counter: per-block TTLs, visible retrieval dates, automatic staleness greying (§6.3).*

**Trap 5 — Ignoring contested facts.** Two students report different bond terms. Picking one is a coin flip presented as knowledge. *Counter: a `contested` state that shows both with counts (§6.4).*

**Trap 6 — Building a company-intel product instead of a prep product.** The page is a means; the practice session is the end. *Counter: every block ends in an action, and "START HERE" is the top of the page (§2.3). Concretely: we do **not** build an About / News / Blog / Careers tree — that is a worse copy of the company's own website. Every official fact we hold exists to answer an interview question.*

**Trap 7 — Submissions that are too much work.** A 15-minute form gets 4% completion and the corpus never bootstraps. *Counter: 3 minutes, structured, with immediate reward, and the placement cell in the loop (§6.7).*

**Trap 8 — Treating official material as independently true.** A careers page saying *"we invest heavily in mentorship"* is authoritative evidence about the company's **claim**, and near-zero evidence about the **reality**. Rendering it with a ✅ makes us the company's PR channel. *Counter: trust is a function of `source_type × block`, not of source alone (§6.2). Official material scores high on eligibility, locations and tech stack; low on culture and growth, where it is labelled "Company says" and shown beside "Students report".*

**Trap 9 — A stale talking point.** A student walking in and saying *"I'm excited about your recent work on X"* when X shipped three years ago or was discontinued is **worse off than saying nothing** — it actively signals shallow research. *Counter: talking points obey a harder freshness rule than facts. A stale fact is greyed; a talking point with any stale grounding claim is not rendered at all (§6.3, §6.6).*

**Trap 10 — Losing the operational layer during simplification.** Deletion, takedown, copyright handling, review queues and campus/variant scoping are invisible in the MVP UI, which makes them the first things cut. They are not extras; they are what makes a corpus of real students' reports something we are allowed to hold. *Counter: they are P0 in §4 and listed explicitly in §17's V1 scope.*

### 3.2 The non-obvious hard parts

1. **Cold start is brutal.** With zero submissions, the corpus is empty and the page is thin. Bootstrap plan: placement-cell archives (they have years of drive records) + a one-time push to recent graduates + official sources, which are available on day one for every company and require no corpus at all + an honest "we don't have much on this company yet" state. **Official material is the cold-start answer** — it fills the company/products/tech/talking-points half of the page before a single student has submitted anything.
2. **Company identity resolution.** "TCS", "Tata Consultancy Services", "TCS Digital", "TCS Ninja", "TCS NQT" — one company, several drives with completely different processes. Model `Company`, `DriveVariant` and `Drive` (variant × campus × season) separately from day one; retrofitting this is painful.
3. **Claim extraction from free text is lossy.** A student's tip ("practise on paper") is valuable but not a structured claim. Keep both: structured fields for machine use, free text for human reading, and never try to force the latter into the former. **This is why narratives are rendered verbatim** (§2.3) rather than being ground into claim records.
4. **Freshness has different half-lives per block.** Compensation changes yearly, process changes yearly, company snapshot changes monthly, HR questions barely change. One TTL for everything is wrong.
5. **Verification cost.** Running NLI + corroboration over hundreds of claims per company is not free. Batch it, cache aggressively, and only re-verify on new evidence. **In V1 the cost is far lower than it looks**, because NLI runs only on the official-extraction path — corpus claims arrive already structured and need counting, not entailment (§6.4).
6. **The two sources have inverted coverage.** Official content is rich for large companies and near-empty for the 200-person product company doing a campus drive next month. The student corpus is the opposite: it scales down to exactly the companies nobody can research. Neither source alone covers the company list; this is the argument for both, not a defect in either.

```
  Large, well-known company          Small / mid-size company
  Official  ████████████████████     Official  ████
  Corpus    ████████████             Corpus    ████████████████████
  → you can research this yourself   → only we can tell you this
```

7. **Official domain identity is its own trap.** Acquisitions, regional sites, `.in` vs `.com`, the consulting arm vs the product arm, and outright name collisions make automated domain discovery a reliable source of confidently wrong pages. Curate by hand (§6.8).

---

## 4. Functional requirements

| ID | Requirement | Priority | Ver |
|---|---|---|---|
| FR-15.1 | Model `Company`, `DriveVariant` and `Drive` (variant × campus × season) separately with alias resolution | P0 | V1 |
| FR-15.2 | Page blocks: company/products/tech, process, technical expectations, questions (tech + HR), culture, compensation, eligibility, experiences, talking points, preparation | P0 | V1 |
| FR-15.3 | Every rendered fact carries source, retrieval date, corroboration count, verification state | P0 | V1 |
| FR-15.4 | Four verification states: confirmed / reported / contested / stale — **staleness tracked independently of evidence strength** | P0 | V1 |
| FR-15.5 | **Fact blocks render structured claims with no generated prose** | P0 | V1 |
| FR-15.6 | Per-block TTLs with automatic staleness marking | P0 | V1 |
| FR-15.7 | Structured post-drive submission form, ≤ 3 minutes, anonymous by default | P0 | V1 |
| FR-15.8 | Submission verification: plausibility, dedup, cross-check against existing reports | P0 | V1 |
| FR-15.9 | Targeted validation of structured facts extracted from official sources against their source text | P0 | V1 |
| FR-15.10 | Likely-question ranking weighted by the student's own gaps | P0 | V1 |
| FR-15.11 | Preparation-coverage view (per-topic bars + weakest topic) | P0 | V1 |
| FR-15.12 | One-click actions: 3-day plan, format-matched mock, drill | P0 | V1 |
| FR-15.13 | robots.txt/ToS-respecting fetch of hand-curated official domains, rate-limited | P0 | V1 |
| FR-15.14 | "Something wrong?" correction path with review | P0 | V1 |
| FR-15.15 | Placement-cell archive ingestion | P1 | V1 |
| FR-15.16 | Honest empty state when we have little data | P0 | V1 |
| FR-15.17 | **Verbatim student experiences rendered as first-class objects with helpfulness voting** | P0 | V1 |
| FR-15.18 | Optional Likert experience ratings, aggregated by SQL (no sentiment extraction) | P0 | V1 |
| FR-15.19 | **Source trust resolved per `source_type × block`**, not per source type | P0 | V1 |
| FR-15.20 | Official culture/growth claims rendered as "Company says", never as verified fact | P0 | V1 |
| FR-15.21 | Hand-curated official source URLs per company; **no automated domain discovery** | P0 | V1 |
| FR-15.22 | Talking-points block: generated framing, every company fact grounded in a claim | P0 | V1 |
| FR-15.23 | Talking points suppressed entirely (not greyed) when any grounding claim is stale | P0 | V1 |
| FR-15.24 | Submission deletion with claim re-verification; takedown; copyright handling | P0 | V1 |
| FR-15.25 | Cold page p95 ≤ 45 s; cached ≤ 3 s | P0 | V1 |
| FR-15.26 | Readiness estimate against this company's observed bar | P2 | V2 |
| FR-15.27 | Generated factual prose with mandatory char-span fact links + NLI validation | P2 | V2 |
| FR-15.28 | Broad allowlisted web crawl beyond curated official sources | P2 | V2 |
| FR-15.29 | Year-over-year diff ("what changed") | P2 | V2 |
| FR-15.30 | Cross-campus corpus sharing | P2 | V2 |
| FR-15.31 | Open-licensed question ingestion, licence + attribution recorded per item, routed to M5 only | P1 | V1 |
| FR-15.32 | Open-licensed items never render in M15's company question block | P0 | V1 |

---

## 5. Data contracts

```python
# ─────────────────────────────────────────────────────────────
#  IDENTITY:  Company → DriveVariant → Drive
#  Getting this wrong is the one modelling mistake we cannot
#  cheaply undo. See §3.2.2.
# ─────────────────────────────────────────────────────────────

class Company(BaseModel):
    id: UUID
    canonical_name: str
    aliases: list[str]
    sector: str
    size_band: str
    hq: str
    official: OfficialSources | None

class OfficialSources(BaseModel):
    """HAND-CURATED, one-time, ~5 min per company. We deliberately do NOT
    do automated domain discovery — see §3.2.7 and §6.8."""
    official_domain: str
    careers_url: str | None
    engineering_blog_url: str | None
    newsroom_url: str | None
    life_at_url: str | None
    jd_urls: list[str]
    curated_by: str
    curated_at: date
    robots_last_checked_at: datetime | None

class DriveVariant(BaseModel):
    """TCS NQT and TCS Digital are DIFFERENT drives at the same company."""
    id: UUID
    company_id: UUID
    name: str                      # "NQT", "Digital", "Campus SDE"
    role_archetype: str
    typical_package_lpa: float | None
    typical_locations: list[str]
    bond_months: int | None

class Drive(BaseModel):
    """A specific RUN of a variant. TCS Digital at campus A in 2026 is not
    the same evidence as TCS Digital at campus B in 2024, and the page must
    never silently merge them."""
    id: UUID
    drive_variant_id: UUID
    campus: str
    season: str                    # "2026-odd"
    drive_date: date | None


# ─────────────────────────────────────────────────────────────
#  EVIDENCE
# ─────────────────────────────────────────────────────────────

BlockKind = Literal[
    # sourced primarily from OFFICIAL material
    "products","tech_stack","recent_work","locations","growth",
    # sourced primarily from the STUDENT CORPUS
    "process","technical","questions_tech","questions_hr","tips",
    # mixed, and rendered as "Company says" vs "Students report"
    "culture",
    # official + placement cell
    "eligibility",
    # cell archive + submissions only, NEVER web (§16.1)
    "compensation",
]

class Claim(BaseModel):
    id: UUID
    company_id: UUID
    drive_variant_id: UUID | None
    drive_id: UUID | None          # scoped to a run where the block is drive-specific
    block: BlockKind
    text: str                      # normalised claim statement
    structured: dict | None        # machine-usable form where applicable
    stance: Literal["fact","company_stated"]
    # "company_stated" = we are confident the company SAYS this; we assert
    # nothing about whether it is true. Renders as "Company says", never ✅.
    verification_state: Literal["confirmed","reported","contested","rejected"]
    is_stale: bool                 # tracked INDEPENDENTLY of the state above
    corroboration_count: int
    contradiction_count: int
    confidence: float              # internal only — never rendered (§6.5)
    first_seen_at: datetime
    last_confirmed_at: datetime
    ttl_days: int

class ClaimSource(BaseModel):
    claim_id: UUID
    source_type: Literal["student_submission","placement_archive","official","web"]
    submission_id: UUID | None
    url: str | None
    retrieved_at: datetime
    excerpt: str
    # NOTE: there is no flat `trust` field. Trust is resolved at read time as
    # trust_for(source_type, block, age) — see the matrix in §6.2.
    extraction_validated: bool | None   # official path only: did the extracted
                                        # structured fact survive re-check
                                        # against its source text? (§6.8)


# ─────────────────────────────────────────────────────────────
#  THE CORPUS
# ─────────────────────────────────────────────────────────────

class ExperienceSubmission(BaseModel):
    id: UUID
    candidate_id: UUID             # stored, but never rendered when anonymous
    company_id: UUID
    drive_variant_id: UUID | None
    drive_id: UUID | None
    drive_date: date
    campus: str
    anonymous: bool = True
    rounds: list[SubmittedRound]
    outcome: Literal["selected","rejected_r1","rejected_r2","rejected_r3",
                     "rejected_hr","withdrew","result_pending"]
    package_offered_lpa: float | None
    narrative: str | None          # "what surprised you?" — RENDERED VERBATIM
    tip: str | None                # also rendered verbatim
    ratings: ExperienceRating
    helpful_count: int = 0
    verification: SubmissionVerification
    submitted_at: datetime
    deleted_at: datetime | None    # soft delete; triggers claim re-verification

class ExperienceRating(BaseModel):
    """Four optional radios. This is why we never need aspect-based sentiment
    extraction over free text — aggregation is a GROUP BY. All nullable."""
    interviewer_behaviour: int | None   # 1–5
    mentorship: int | None
    work_life: int | None
    overall: int | None

class SubmittedRound(BaseModel):
    index: int
    kind: Literal["online_test","written_test","coding","technical","hr",
                  "gd","managerial","aptitude"]
    duration_min: int | None
    topics: list[str]
    remembered_questions: list[str]
    difficulty: Literal["easy","medium","hard"]
    notes: str | None

class SubmissionVerification(BaseModel):
    plausible: bool
    duplicate_of: UUID | None
    consistency_with_peers: float  # does this match other reports of the same drive?
    flags: list[str]
    reviewed_by_human: bool


# ─────────────────────────────────────────────────────────────
#  THE PAGE
# ─────────────────────────────────────────────────────────────

class CompanyPage(BaseModel):
    """A LIVING page, not a generated report. Persists, accumulates, and is
    addressable by URL so a senior can send it to a junior."""
    company_id: UUID
    drive_variant_id: UUID | None
    campus: str
    candidate_id: UUID             # personalisation only
    fact_blocks: dict[BlockKind, FactBlock]
    experiences: list[UUID]        # ordered by helpful_count, then recency
    talking_points: list[UUID]
    start_here: StartHere
    preparation: PreparationCoverage | None
    assembled_at: datetime
    data_sufficiency: Literal["rich","adequate","thin","none"]

class FactBlock(BaseModel):
    """V1: NO generated prose. Structured claims rendered directly, each with
    source, date and count. `prose` + `fact_links` are V2 only (FR-15.27)."""
    kind: BlockKind
    claims: list[UUID]
    freshest_source_at: datetime
    is_stale: bool

class TalkingPoint(BaseModel):
    """The ONLY generated block in V1. The LLM writes the framing; every
    company-specific fact inside it must trace to a claim."""
    id: UUID
    company_id: UUID
    drive_variant_id: UUID | None
    prompt: str                    # "Why this company?"
    suggested_angle: str           # GENERATED
    grounding_claims: list[UUID]   # non-empty if the angle names any company fact
    likely_followups: list[str]    # GENERATED
    freshest_grounding_at: datetime
    # HARD RULE (§6.6): if ANY grounding claim is stale, this is not rendered.
    # Not greyed. Not shown with a warning. Omitted.

class PreparationCoverage(BaseModel):
    """V1 stands in for the readiness model (FR-15.26). Coverage bars and a
    named weakest topic are easy to explain and hard to over-trust."""
    per_topic: dict[str, float]    # 0..1 coverage against this company's topic mix
    weakest: list[str]
    based_on_reports: int
```

---

## 6. The pipeline in minute detail

### 6.1 Assembly flow
```
(company, drive_variant, campus, candidate)
  → cache check per block (different TTLs)
  → for stale/missing blocks, in parallel:

      ┌── OFFICIAL PATH ─────────────┐   ┌── CORPUS PATH ──────────────┐
      │ curated URLs (§6.8)          │   │ our submissions, scoped to  │
      │ robots.txt check             │   │   variant + campus + season │
      │ rate-limited fetch           │   │ placement-cell archive      │
      │ targeted extraction          │   │ (already structured —       │
      │ extraction validation        │   │  no extraction needed)      │
      └──────────────┬───────────────┘   └──────────────┬──────────────┘
                     └────────────┬─────────────────────┘
                                  ↓
                          claim dedup + merge
                                  ↓
                        verification (§6.4)
                                  ↓
                ┌─────────────────┼─────────────────┐
                ↓                 ↓                 ↓
          FACT BLOCKS        EXPERIENCES      TALKING POINTS
        structured, no       verbatim +        generated,
        generated prose      helpfulness      claim-grounded
             (§6.5)            (§6.7)            (§6.6)
                └─────────────────┼─────────────────┘
                                  ↓
                    ranking + personalisation (§6.9)
                                  ↓
              render — unverified segregated, stale greyed,
              company-stated labelled, stale talking points omitted
```

**The two paths are never interchangeable.** Official material answers *what does this company say about itself*; the corpus answers *what happened to students in the room*. Merging them into one undifferentiated "source" is Trap 8.

### 6.2 Source trust is a function of `source_type × block`

The single most important change from the original design. Trust is **not** a per-source scalar — a careers page is excellent evidence about office locations and near-worthless evidence about interview difficulty.

```
trust_for(source_type, block, age) → float
```

| Block | Official | Cell archive | Student ≤12mo | Student 12–24mo | Web |
|---|---|---|---|---|---|
| `eligibility` | **0.95** | **1.00** | 0.55 | 0.35 | 0.30 |
| `locations` | **0.95** | 0.70 | 0.45 | 0.30 | 0.40 |
| `products` / `tech_stack` / `recent_work` | **0.95** | 0.50 | 0.40 | 0.25 | 0.40 |
| `compensation` | 0.70 | **1.00** | 0.85 | 0.50 | **never ingested** |
| `process` | 0.40 | **0.95** | **0.90** | 0.60 | 0.30 |
| `technical` (difficulty) | 0.10 | 0.60 | **0.90** | 0.60 | 0.25 |
| `questions_tech` / `questions_hr` | 0.10 | 0.70 | **0.95** | 0.65 | 0.35 |
| `tips` | — | 0.50 | **0.90** | 0.70 | 0.20 |
| `culture` | 0.30 † | 0.40 | **0.85** | 0.55 | 0.20 |
| `growth` | 0.30 † | 0.40 | **0.80** | 0.50 | 0.20 |

† **Official claims in `culture` and `growth` are always stored with `stance="company_stated"`.** They are strong evidence about what the company *asserts* and weak evidence about reality, so they can never render as a verified fact — only as "Company says", beside "Students report" (§8).

Two standing rules survive from the original design:
- **Web can never alone produce a `confirmed` claim**, in any block.
- **Web is never ingested into `compensation` at all** (§16.1).

### 6.2b The comparison that only we can show

Because the same block is fed by both paths, the culture block renders as a contrast rather than a verdict:

```
  CULTURE

  🏢 Company says                        official · life-at page · 6 d
     "Employees receive extensive mentorship and learning
      opportunities."

  👨‍🎓 Students report                                   14 experiences
     Mentorship            ★★★★☆ 4.1
     9 rate mentorship 4–5 · 3 rate it 1–2 · 2 neutral

     "Great technical learning, but my mentor changed twice
      in the first three months."              Helpful · 11
```

Neither side is presented as the truth. The student gets both and decides — which is more useful than a number we invented, and more honest than reprinting employer-brand copy under a ✅.

### 6.3 Per-block TTLs
| Block | TTL | On expiry | Why |
|---|---|---|---|
| `compensation` | 30 d | grey | Changes with hiring season |
| `process` | 90 d | grey | Changes yearly, sometimes mid-season |
| `recent_work` | 14 d | grey | News, funding, launches, layoffs |
| `products` / `tech_stack` | 90 d | grey | Drifts slowly |
| `locations` | 180 d | grey | Very stable |
| `technical` | 60 d | grey | Drifts with the process |
| `questions_hr` | 180 d | grey | Very stable |
| `questions_tech` | 120 d | grey | Follows the syllabus more than the company |
| `eligibility` | 30 d | grey | Set per-drive |
| `culture` / `growth` | 180 d | grey | Slow-moving, and shown as a contrast anyway |
| `tips` | never | — | Timeless, but always shown with a date |
| **talking points** | inherits | **omit** | See below |

**Staleness is tracked independently of evidence strength** (`Claim.is_stale` is a separate field from `verification_state`). A claim can be `confirmed` by eleven reports and still be stale; those are different questions and collapsing them loses the one that matters most three days before a drive.

**Talking points get a harder rule than facts.** A stale *fact* is greyed and shown with its age — the student can judge it. A stale *talking point* is **not rendered at all**. The asymmetry is deliberate: a student who reads a greyed 2022 cutoff knows to discount it, but a student who walks in and says *"I'm really interested in your recent work on X"* about a project that was discontinued two years ago is **actively worse off than if we had shown them nothing**. It signals shallow research, in the one round where the whole point is to look like you did your homework. Omission is the only safe failure here (§6.6).

### 6.4 Verification

**Keep the promotion rule. The UI stays simple; the backend stays rigorous.** Simplifying what the student *sees* is not an argument for simplifying what decides what they see — the corroboration requirement is the actual safety mechanism, and the four states are its output, not its substitute.

```python
def verify(claim, sources) -> tuple[VerificationState, bool]:
    # 1. Does each source actually support the claim?
    #    NLI runs ONLY on the official-extraction path. Corpus claims arrive
    #    already structured from form fields — asking whether a submission
    #    "entails" the field it literally is would be theatre (§3.2.5).
    for s in sources:
        if s.source_type in ("official", "web"):
            s.extraction_validated = validate_extraction(s.excerpt, claim.structured)
    supporting = [s for s in sources
                  if s.source_type in ("student_submission", "placement_archive")
                  or s.extraction_validated]
    if not supporting:
        return "rejected", False   # never rendered; logged for pipeline debugging

    # 2. Independence: two submissions from the same student, or two web pages
    #    copying each other, are ONE source.
    #    Corpus side: GROUP BY candidate_id — a SQL problem, not a MinHash one.
    #    Web side: MinHash on excerpts, because copy-paste aggregators are real.
    independent = dedupe_by_origin(supporting)

    # 3. Contradiction check
    contradicting = find_contradictions(all_sources, claim)
    if len(contradicting) >= 2 and len(independent) >= 2:
        state = "contested"

    # 4. Promotion rule — UNCHANGED, and non-negotiable
    elif any(s.source_type in ("official", "placement_archive")
             and is_authoritative_for(s.source_type, claim.block)   # §6.2
             for s in independent):
        state = "confirmed"
    elif len(independent) >= 2:
        state = "confirmed"
    else:
        state = "reported"

    # 5. Staleness is computed SEPARATELY and does not overwrite the state
    is_stale = age(claim.last_confirmed_at) > claim.ttl_days
    return state, is_stale
```

Note `is_authoritative_for` in the promotion rule: an official source promotes an `eligibility` claim on its own, but an official source **cannot** single-handedly confirm a `questions_hr` or `culture` claim, because §6.2 gives it near-zero trust there. This is what stops a careers page from confirming its own marketing.

**Rendering rules:**
| State | Rendering |
|---|---|
| `confirmed` | Normal, with source chips and a count |
| `reported` | In the segregated "community-reported · 1 source" tray, with a caution label |
| `contested` | Both versions side by side with counts: *"2 reports say 1-year bond, 2 say none"* |
| `rejected` | **Never rendered.** Logged only |
| *(orthogonal)* `is_stale` | Greyed, age badge, "help us update this" prompt — **or omitted entirely if it grounds a talking point** |
| *(orthogonal)* `stance="company_stated"` | "Company says" treatment, never a ✅, always beside "Students report" where corpus data exists |

**Never rendered to the student:** `confidence`, entailment scores, trust weights, corroboration arithmetic. The student sees `11 reports · Aug 24–Jan 25`. The floats are for us.

### 6.5 Fact blocks: V1 renders structured claims, with no generated prose

**This is the single biggest engineering simplification in the module, and it is a safety improvement rather than a compromise.**

The original design routed every fact block through:

```
claim → LLM prose → char spans → fact links → NLI entailment check
      → regenerate on failure → fall back to a bulleted list
```

That whole chain exists to make generated prose safe. But §10 already conceded the endpoint: *"a bulleted list of sourced facts is a perfectly good brief; fluent unsourced prose is not."* If the fallback is acceptable, and the fallback is also cheaper, faster, and has **zero** fabrication surface — then the fallback is the product.

**V1 renders claims directly:**

```
  🧭 THE PROCESS                          confirmed · 11 reports
  1. Written coding test    3 hr    pen and paper, 5 problems
  2. Advanced programming   3 hr    on machine, C, no internet
  3. Technical interview    45 min
  4. HR interview           20 min
  ⓘ 11 students · this campus · Aug 2024 – Jan 2025    [ sources ]
```

Structured **+** sourced **+** dated. No sentence on that block was written by a model, so no sentence on that block can be fabricated. The student loses nothing: nobody at 11 p.m. wanted a paragraph.

What this deletes from V1: prose generation, `fact_links`, char-span schema validation, the entailment post-check, the regenerate-once path, and the fallback branch — plus the latency and cost of all of it. What it keeps: everything that decides *which* claims are true enough to show.

Generated factual prose returns in V2 (FR-15.27) **only if** we find a block where students actually ask for it. Current expectation: we won't.

### 6.6 Talking points — the one place generation belongs

This is not a contradiction of §6.5. The distinction is what the failure mode costs:

| | Generated **facts** | Generated **coaching** |
|---|---|---|
| Example | *"The company has a strong mentorship culture."* | *"Build your answer around their in-house platform strategy."* |
| Worst case | Student believes something false and walks into the drive misinformed | Student reads a mediocre suggestion and ignores it |
| Verdict | **Never in V1** | **Ship it in V1** |

**The LLM generates the framing, never the knowledge.** Every company-specific fact appearing inside a talking point must trace to a `Claim` in `grounding_claims`. That is the fact-link idea at a tenth of the cost, because the unit is one claim per suggestion rather than character spans inside a paragraph.

```
  🗣️ INTERVIEW TALKING POINTS

  "Why Zoho and not a bigger company?"              asked 7/8 reports
    → Build around: their in-house low-code platform and refusal to
      take outside funding.        [ ⓘ zoho.com/blog · 6 days ago ]
    → Likely follow-up: "what interests you about low-code?"
    → Don't say: "because it's in Chennai" — 3 reports say this
      landed badly.                            [ ⓘ 3 student reports ]

  "Tell me about a project you're proud of."
    → They go deep on projects: 12 of 18 experiences describe a
      project-heavy technical round.           [ ⓘ 12 student reports ]

  [ Practise these answers → ]   (hands to M6 / M17)
```

Generation is permitted for: the suggested angle, likely follow-ups, and answer structure. Generation is **forbidden** for: any claim about what the company does, pays, builds, or asks.

**The hard freshness rule from §6.3 applies here and is worth restating:** if any grounding claim is stale, the talking point is omitted — not greyed, not warned, omitted. An out-of-date "recent work" reference is worse than silence.

### 6.7 The submission loop (the moat)

**Trigger points** (all of them, because one is never enough):
1. Push notification 4 hours after a drive the student registered for.
2. Placement cell's post-drive routine (they message the batch anyway).
3. In-app prompt on next login after a drive date.
4. Unlock gate: the full company pack requires either a submission or 3 completed mocks.

**Verification of submissions:**
```
plausibility   : round count 1–8, durations sane, date not in the future,
                 topics from a known vocabulary
duplicate      : same candidate + company + drive_date → update, not insert
consistency    : compare round structure against other reports of the SAME drive;
                 a lone outlier is flagged for review, not rejected
                 (they might be right — a process can change mid-drive)
spam           : rate limit; low-effort detection (all fields identical/empty)
```
Flagged submissions go to a review queue (placement cell or team), never auto-rejected.

**Rewards:** immediate pack unlock, contributor badge, and — the one that actually motivates — *"14 juniors have used your Zoho report."* Once helpfulness voting exists, this becomes concrete and much stronger: *"your report has been marked helpful 17 times."*

**Experiences are first-class objects, not just claim fodder.** Each submission yields three things and we keep all three:

| Output | Used for | Rendered as |
|---|---|---|
| Structured rounds/topics/difficulty | Claims, frequency counts, question ranking | Fact blocks (§6.5) |
| Narrative + tip (free text) | Nothing machine-readable — deliberately | **Verbatim**, with a helpfulness count |
| Likert ratings | Aggregate culture signal | `★★★★☆ 4.1 (14 ratings)` via `GROUP BY` |

The middle row is the Quora/Glassdoor value that pure claim extraction destroys. We take **only** the useful half of that model — useful experiences plus helpfulness — and explicitly do not build: follows, feeds, reputation systems, a social graph, threaded comments, recommendation feeds, or voting algorithms.

### 6.8 Official source ingestion (write this down; you will be asked)

**Curated, not discovered.** For each of the ~60–150 companies on the placement cell's visiting list, a human records the official URLs once — about five minutes per company:

```
Company
 ├── official_domain
 ├── careers_url
 ├── engineering_url
 ├── newsroom_url
 └── life_at_url
```

We deliberately do **not** build automated domain discovery. Company-name → domain resolution fails on acquisitions, regional sites, `.in` vs `.com`, the consulting arm vs the product arm, and plain name collisions — and every one of those failures produces a page that is confidently about the wrong company. A hand-curated list costs a few hours once and deletes the entire error class (§3.2.7).

```
robots.txt honoured, always, no exceptions — including on careers paths,
  where some large employers do disallow crawling
curated official domains only; no open-ended web crawl in V1
no login-walled content, ever
rate limit: 1 request per domain per 10 s, max 200 requests/day/domain
User-Agent identifies the project with a contact URL
store: extracted structured facts + a ≤300-char excerpt + URL + timestamp
       NOT full page copies
no personal data about interviewers or employees, ever
takedown/correction path published and honoured within 7 days
```

**Targeted extraction validation, not blanket NLI.** We do not run entailment over every sentence of a careers page. But when we extract a structured fact —

```
  source text → "Candidates must have a minimum of 60% throughout
                 with no active backlogs."
  extracted   → {min_percentage: 60, backlogs_allowed: 0}
```

— that extraction is re-checked against its source text before it becomes a claim. Cheap, targeted, and it catches the one failure that matters: an extractor inventing a number nobody wrote.

### 6.8b Open-licensed question sources — and the line they must not cross

Open community question banks are worth pulling in for volume. Two rules make them safe, and both are easy to get wrong.

**Rule 1 — "Open" must mean explicitly licensed for reuse, not merely visible.**

| Usable | Licence | Note |
|---|---|---|
| Stack Exchange network data dumps | CC BY-SA | Published *for* reuse; attribution + share-alike required |
| GitHub question repos **with a stated licence** | MIT / CC0 / CC BY | **Check per repo** — many popular "awesome interview questions" repos carry no licence file at all, which means all rights reserved |
| Openly licensed datasets (e.g. HuggingFace with a stated licence) | varies | Record the licence per item, not per source |
| Company-published sample papers | official | Frequently overlooked and completely safe |
| Openly licensed courseware (NPTEL, MIT OCW) | CC | Good for CS-fundamentals and technical prompts |

| Not usable | Why |
|---|---|
| GeeksforGeeks, InterviewBit, LeetCode, PrepInsta | Copyrighted and ToS-restricted. **Free to read ≠ free to reuse** |
| Quora, Reddit, Glassdoor, AmbitionBox | User-owned content, restrictive terms, no redistribution licence |

Every ingested item stores its `licence` and `attribution`, and attribution is rendered wherever the licence requires it. **Share-alike matters for a project we intend to publish about** — flag CC BY-SA items so the faculty advisor sees the obligation before the pilot, not after.

**Rule 2 — these questions go to M5. They never enter M15's "what they ask" block.**

This is the important line. A DBMS question from an open repo is *practice material*. It is **not evidence that this company asked it**, and the moment it renders under "What they ask" we have manufactured exactly the confident wrongness this module exists to prevent.

```
  open-licensed banks ──────────────────→  M5 Question Intelligence
                                                  │  indexed by topic
  student corpus ──→  M15 "what they ask"  ───────┤
                      (company provenance)        ↓
                                          "Practise this exact format"
                                          topic-matched items from M5
```

The corpus says **what** this company asks about — recursion, strings, patterns, from 11 reports. M5 supplies **items to practise** on those topics, drawn from openly licensed banks. Company provenance comes only from the corpus; practice volume comes only from the open banks; the two never merge in the UI. This is the same routing EC-15.10 already requires for copyrighted questions a student remembers: keep the topic and structure, hand it to M5, rewrite before it enters the bank.

### 6.9 Likely-question ranking
```
score = 0.35 · frequency_in_corpus
      + 0.25 · recency_weight          exp(-months/12)
      + 0.15 · source_trust
      + 0.15 · role_match
      + 0.10 · (1 + gap_severity_for_this_candidate)
```
The last term is what makes it *our* product: the questions you're least ready for surface first. A static list is a blog post; this is a study plan.

### 6.10 Preparation: the student profile run against the company

This is the block that turns company intelligence into a prep product — *"here is what this company asks, here is where you stand against it, here is what to do in the next three hours."*

**The student profile is not maintained here.** M4 (Skill Graph Memory) already owns per-topic θ, aptitude percentile and communication signal for every candidate; M15 **reads** it and compares it against this company's observed topic mix. Keeping a second copy of the profile inside M15 would guarantee the two drift apart, and the module is a consumer of the skill graph by design (see `Depends on: M2, M4` in the header).

```
company topic mix  ←  corpus (topic frequencies, reported difficulty)
candidate θ        ←  M4 skill graph
                        ↓
              per-topic coverage comparison
                        ↓
       coverage bars + named weakest topic + START HERE
                        ↓
              M16 (plan) · M6 (mock) · M10 (aptitude drill)
```

**V1 — preparation coverage.** Deliberately simple, and easy to explain to a student who asks how it was computed:

```
  🎯 YOUR PREPARATION            against 18 reports for this drive

  DSA          ████████░░   recursion is the gap
  DBMS         █████░░░░░
  OS           ████░░░░░░
  Projects     █████████░
  HR           ███████░░░

  Main weakness: Operating Systems
  [ 3-day plan ]   [ Full mock in this format ]
```

**V2 — the readiness estimate** (FR-15.26), carried over unchanged from the original design:

```
company_bar = observed difficulty distribution from corpus reports
              (topic mix × reported difficulty × selection rate where known)
readiness   = weighted comparison of the candidate's θ per topic against that bar
            + aptitude percentile vs reported cutoff
            + communication vs the round mix
shown with a confidence band; suppressed entirely when data_sufficiency == "thin"
```

**Why coverage first and a single readiness score later.** A number like *"62% ready"* is the most memorable thing on the page and the least defensible — it invites a student to stop preparing at 80% or panic at 40%, on the strength of a model fitted to eleven reports. Coverage bars carry the same information, name the actual gap, and cannot be over-trusted in the same way. When the corpus is large enough for the bar estimate to mean something, promote it — behind a confidence band, and still suppressed at `data_sufficiency == "thin"` (EC-15.2).

### 6.11 The honest empty state
```
  Acme Systems · Software Engineer

  We don't have much on this company yet — 1 report, from 2023.

  What we do know:  [ the single reported process, clearly labelled
                      community-reported · 1 source ]

  What we'd normally show: round structure, topic frequencies,
  HR questions, cutoffs.

  🏢 But we do have their official material:
     products · tech stack · recent work · locations · eligibility
     🗣️ and talking points for "why this company?"

  [ Practise a generic SDE mock instead ]
  [ Ask your seniors to submit — share this link ]
```
This is a *better* experience than a fabricated brief, and it recruits submissions.

**Note what the official path buys here.** Even with an empty corpus, roughly half the page is populated on day one — company, products, technology, locations, eligibility, and the talking points built on them. The student still can't learn the round structure from us, and we say so plainly. But they don't land on a blank page, and the "why this company?" preparation — the thing they'd otherwise spend an hour hunting for across a careers site — is ready. **Official material is the cold-start answer** (§3.2.1); the corpus is what makes the page irreplaceable by month six.

---

## 7. API surface

```
GET    /v1/companies?q=                       search with alias resolution
GET    /v1/companies/{id}/variants
GET    /v1/companies/{id}/page?variant=&campus=&for_candidate=
POST   /v1/companies/{id}/page/refresh        force re-assembly
GET    /v1/companies/{id}/claims?block=&state=
POST   /v1/claims/{id}/report                 "something wrong?"

POST   /v1/submissions                        experience submission
GET    /v1/submissions/mine
DELETE /v1/submissions/{id}                   soft delete → re-verify claims
GET    /v1/submissions/queue                  review queue (cell/team)
POST   /v1/submissions/{id}/review

GET    /v1/companies/{id}/experiences?sort=helpful|recent
POST   /v1/experiences/{id}/helpful           idempotent per candidate
GET    /v1/companies/{id}/ratings             Likert aggregates

GET    /v1/companies/{id}/talking-points?variant=
GET    /v1/companies/{id}/questions?ranked_for=
GET    /v1/companies/{id}/preparation?for_candidate=   coverage vs this drive

POST   /v1/companies/{id}/prep-plan           {days} → plan (hands to M16)
POST   /v1/companies/{id}/mock                → session configured to this format

# admin / curation
GET    /v1/admin/companies/{id}/official      curated source URLs
PUT    /v1/admin/companies/{id}/official
POST   /v1/admin/companies/{id}/official/fetch   robots-checked refresh
POST   /v1/admin/takedown                     company correction / removal

# V2
GET    /v1/companies/{id}/diff?year=
GET    /v1/companies/{id}/readiness?for_candidate=
```

---

## 8. UI specification

**Page structure — everything is oriented toward the interview.** We explicitly do *not* build an About / News / Blog / Careers / Culture tree, because that is a worse copy of the company's own website (Trap 6):

```
  COMPANY PAGE
  │
  ├── ⚡ What you need to know          START HERE, above everything
  ├── 🧭 Interview process              corpus
  ├── 💻 What they ask                  corpus · raw counts
  ├── 👨‍🎓 Student experiences           corpus · verbatim + helpful
  ├── 🏢 Company says / 👨‍🎓 Students report   official ↔ corpus contrast
  ├── 🗣️ What you can talk about        talking points, generated + grounded
  │     ├── recent projects
  │     ├── products & technology
  │     ├── culture signals
  │     └── likely HR questions
  └── 🎯 Your preparation               M4 profile × this company's bar
```

**Components:** `CompanySearch` · `VariantSelector` · `StartHereCard` · `ProcessTimeline` · `TopicFrequencyBars` · `QuestionList` (ranked, gap-highlighted) · `SourceChip` (hover → source + date + count) · `CommunityTray` (visually distinct) · `ContestedFact` (side-by-side) · `StaleBanner` · **`ExperienceCard`** (verbatim narrative + outcome + helpful button) · **`CompanySaysVsStudentsReport`** (two-column contrast) · **`RatingAggregate`** (stars + n) · **`TalkingPointCard`** (angle + grounding chip + follow-ups + practise CTA) · **`PreparationBars`** · `SubmissionForm` · `EmptyState` · `ReportProblemDialog`

**Visual language for verification state [this is the module's core UI contract]:**

| State | Treatment |
|---|---|
| `confirmed` | Normal text, small source chip: `11 reports · Aug 24–Jan 25` |
| `reported` | Inside a bordered tray with a header: *"community-reported · 1 source each · treat with caution"* |
| `contested` | Two-column comparison with counts and an explicit "reports disagree" label |
| `is_stale` *(orthogonal)* | 60% opacity, age badge `from 2022`, and an update prompt |
| `stance = company_stated` | 🏢 **"Company says"** header, quoted, with the source and date. **Never a ✅.** Rendered beside 👨‍🎓 "Students report" wherever corpus data exists for the same block |
| stale **talking point** | **Absent.** Not greyed, not warned — the card does not render (§6.3) |

**Frequencies are raw counts, never percentages.** `Arrays — 24 reports`, not `Arrays — 70%`. At n = 11 a percentage fabricates a precision we do not have, and students read `70%` as a property of the company rather than of our sample.

**Source chips are hoverable/tappable everywhere** and open a panel listing every source with its date and type. A student who wants to check can always check.

**Accessibility:** verification state conveyed by text and structure, never by colour or border alone; the community tray and the "Company says" block each have real headings in the document outline; source panels are keyboard-reachable; star ratings carry a text equivalent (`4.1 out of 5, 14 ratings`); the helpful button is a real toggle button with an accessible name and pressed state.

**Mobile:** START HERE fills the first screen; everything else is collapsed sections. Experience cards truncate to three lines with "read more". The submission form is thumb-optimised with large chips for topics, and the Likert rows are tap targets, not sliders.

---

## 9. Edge cases

| ID | Case | Behaviour |
|---|---|---|
| EC-15.1 | Zero data on a company | Honest empty state + generic prep + submission recruitment |
| EC-15.2 | One report only | Everything in the community tray; no readiness estimate |
| EC-15.3 | Reports disagree on round count | Contested rendering with both counts |
| EC-15.4 | Company changed its process this year | Recency weighting surfaces new reports; diff block highlights the change |
| EC-15.5 | Two drive variants confused (NQT vs Digital) | Variant selector shown prominently; claims scoped per variant |
| EC-15.6 | Student submits a fabricated report | Consistency check flags it; review queue; repeat offenders lose submission rights |
| EC-15.7 | Web source is a copy of another web source | Origin dedup via MinHash → counts as one |
| EC-15.8 | Compensation reported as a range across sources | Show the range with counts, not an average |
| EC-15.9 | Company sends a correction/takedown | Honoured within 7 days; claim removed; logged |
| EC-15.10 | Student reports a question that's copyrighted material | Store the topic and structure, rewrite before entering the bank (M5) |
| EC-15.11 | Drive is tomorrow, brief is stale | Show it with a prominent age banner + "this may have changed" |
| EC-15.12 | Placement cell archive contradicts student reports | Archive wins on process facts; both shown for questions |
| EC-15.13 | Anonymous submitter later wants it deleted | Deletable; claims re-verified without it (may drop from confirmed to reported); their narrative and ratings are removed from the page and from all aggregates |
| EC-15.14 | Fetch blocked by robots.txt | Skipped silently; page assembled from other sources |
| EC-15.15 | Same student submits for 6 companies in a day | Allowed; rate-limited; consistency-checked |
| EC-15.16 | Official page says one thing, students report another (culture) | **Not a conflict — this is the feature.** Rendered as "Company says" beside "Students report" (§6.2b) |
| EC-15.17 | Talking point's grounding claim goes stale | Card omitted entirely, silently. No "this may be out of date" variant (§6.3) |
| EC-15.18 | Company has no engineering blog or newsroom | Official blocks thin; page leans on corpus. Common for small companies and expected (§3.2.6) |
| EC-15.19 | Curated official URL 404s or the company rebrands | Fetch fails → block held at last known value with its age; flagged in the curation queue for a human |
| EC-15.20 | Two companies with near-identical names | Hand curation is the guard; alias table records the disambiguation and the page shows domain + HQ in the header |
| EC-15.21 | Student submits only ratings, no narrative or rounds | Accepted; ratings still aggregate. Never block a partial submission — a rating is worth more than an abandoned form |
| EC-15.22 | Narrative contains a named interviewer or another student | Flagged pre-publication; names stripped or the card is held for review. **No personal data about interviewers, ever** (§6.8) |
| EC-15.23 | Narrative is defamatory or abusive about the company | Held for review; not auto-published. Verbatim rendering makes this a publication decision, not a data decision |
| EC-15.24 | Helpfulness voting brigaded | One vote per candidate, idempotent; ordering falls back to recency if a card's votes are anomalous |
| EC-15.25 | Corpus for a drive spans two campuses with different processes | Claims are scoped to `Drive` (variant × campus × season); the page shows the student's own campus first and labels the rest |
| EC-15.26 | An open-licensed question happens to match one a student reported | They remain separate records. The corpus record carries the company provenance; the open item stays practice material in M5 (§6.8b) |
| EC-15.27 | A GitHub question repo has no licence file | **Not ingested.** No licence means all rights reserved; "it's public on GitHub" is not a licence |
| EC-15.28 | Ingested CC BY-SA content creates a share-alike obligation | Flagged at ingestion; faculty advisor reviews the list before the pilot |

---

## 10. Failure modes & fallbacks

| Failure | Fallback | User sees |
|---|---|---|
| Official fetch unavailable | Corpus + archive only | Thinner company/products/recent-work blocks; talking points may be omitted |
| Extraction validation down | Official claims held at their previous state; **new official claims are NOT promoted** | Nothing new appears as confirmed |
| Talking-point generation fails | Block omitted | No talking-points section — the fact blocks are unaffected |
| Any grounding claim stale | That card omitted | Fewer talking points, silently (§6.3) |
| M4 profile unavailable | Preparation block omitted; page still renders | "Preparation view unavailable" — the company facts are all still there |
| Preparation computation fails | Block omitted | Same |
| Whole page assembly fails | Cached previous version with an age banner | "Showing you our last version from 4 days ago" |

**Failing closed is the right default for this module.** When verification is unavailable we *freeze* promotion rather than defaulting to trust — nothing new becomes `confirmed`. And note that V1's biggest fabrication risk simply does not appear in this table: with no generated factual prose (§6.5), there is no "prose generation failed" row and no fact-link validation to fall back from. **The failure mode was designed out rather than caught.**

---

## 11. Performance & cost budget

| Operation | p95 | Cost |
|---|---|---|
| Cached page | 2 s | ~0 |
| Cold assembly (corpus + archive only) | **8 s** | **₹0.5** |
| Cold assembly incl. official fetch | **22 s** | **₹3** |
| Talking-point generation (per company, cached) | 6 s | ₹2 |
| Extraction validation (official path only, per fact) | — | ₹0.10 |
| Submission processing | 6 s | ₹0.8 |
| Question ranking | 300 ms | ~0 |
| Experience list + rating aggregates | 120 ms | ~0 |
| Preparation coverage (reads M4) | 400 ms | ~0 |

**Cold assembly got roughly 3× cheaper and 2× faster than the original budget**, for one reason: dropping generated factual prose (§6.5) removes the largest LLM call in the module, along with its entailment post-check and its regenerate-on-failure path. What remains on the generative side is one cached talking-points call per company — not per student.

Pages are cached per `(company, variant, campus)` with per-block TTLs; personalisation (ranking, preparation) is computed per request against M4 and is cheap. At 40 students viewing one company page, marginal cost is near zero. Experience lists and rating aggregates are plain indexed queries.

---

## 12. Test plan

**Unit** — verification state machine across 30 source configurations · origin dedup · TTL/staleness *(asserting `is_stale` is independent of `verification_state`)* · question ranking monotonicity in gap severity · alias resolution on 60 real company name variants · `trust_for(source_type, block, age)` returns the §6.2 matrix for every cell.

**No-generated-facts assertion [GATE]** — assemble 100 company pages; assert **every string rendered in a fact block traces to a `Claim.text` or `Claim.structured` value**, with no model-authored text anywhere in the block. This replaces the old fact-link validation gate and is a far stronger and far cheaper property: instead of checking that generated prose is well-linked, we assert that no generated prose exists.

**Talking-point grounding [GATE]** — for 100 generated talking points, assert every company-specific fact in `suggested_angle` resolves to a claim in `grounding_claims`, and assert that **no talking point renders when any grounding claim is stale**. Seed the fixture with deliberately stale claims and confirm omission, not a warning.

**Official ≠ verified [GATE]** — assert that no claim with `stance="company_stated"` is ever rendered with confirmed styling, and that an official source alone cannot promote a `culture`, `growth`, `questions_hr` or `questions_tech` claim to `confirmed`.

**Fabrication audit [the important one]** — a team member manually audits 200 randomly sampled rendered facts against their cited sources. **Target: < 1% unsupported.** Run this before the pilot and again before any public release. With V1 rendering no generated factual prose, the realistic failure mode shifts from *invention* to *mis-extraction from an official page* — audit the official path hardest.

**Submission pipeline** — 40 synthetic submissions incl. duplicates, outliers, spam, ratings-only, and narratives containing personal names; assert correct routing (EC-15.21, EC-15.22).

**Deletion** — submit → confirm a claim reaches `confirmed` on two reports → delete one → assert the claim drops to `reported`, and the deleted narrative and its ratings disappear from the page and from all aggregates.

**Fetch compliance** — automated check that robots.txt is fetched and honoured (including on careers paths), that only curated official domains are contacted, and that rate limits are respected. Runs in CI.

**Manual QA** (15 min): open a rich company → verify every source chip resolves → confirm topic frequencies read as counts, not percentages → open the culture block and confirm "Company says" is visually distinct from "Students report" → open a thin company → confirm the honest empty state still shows official material and talking points → submit an experience → confirm the narrative renders verbatim, appears as `reported`, and promotes to `confirmed` when a second is added → mark it helpful → report a wrong fact → confirm it enters review.

---

## 13. Metrics & acceptance gates

| ID | Metric | Target |
|---|---|---|
| AC-15.1 **[GATE]** | Rendered facts with a resolvable source + date | 100% |
| AC-15.2 **[GATE]** | Unsupported facts in the 200-fact manual audit | < 1% |
| AC-15.3 **[GATE]** | robots.txt / curated-domain compliance | 100%, CI-checked |
| AC-15.4 **[GATE]** | One-source facts rendered outside the community tray | 0 |
| AC-15.5 **[GATE]** | Model-authored text appearing inside a fact block | **0** |
| AC-15.6 **[GATE]** | Talking points rendered with a stale grounding claim | **0** |
| AC-15.7 **[GATE]** | `company_stated` claims rendered with confirmed styling | **0** |
| AC-15.8 **[GATE]** | Open-licensed items rendered in a company question block | **0** |
| AC-15.9 **[GATE]** | Ingested open items missing a recorded licence | **0** |
| AC-15.10 | Submission completion time (median) | ≤ 3 min |
| AC-15.11 | Submission rate among students who sat a drive | ≥ 35% |
| AC-15.12 | Submissions including the optional narrative | ≥ 60% |
| AC-15.13 | Submissions including at least one Likert rating | ≥ 70% |
| AC-15.14 | Corpus size by end of Phase 3 | ≥ 400 submissions |
| AC-15.15 | Companies with curated official sources | ≥ 100 before pilot |
| AC-15.16 | Companies with `data_sufficiency ≥ adequate` | ≥ 40 by pilot end |
| AC-15.17 | Students who start a practice session from a page | ≥ 50% |
| AC-15.18 | Students who open the talking-points block before a drive | ≥ 40% |
| AC-15.19 | Reported-wrong-fact rate | < 2% of viewed facts |
| AC-15.20 | Cold page p95 | ≤ 25 s |

**AC-15.11 is the number that determines whether the moat exists.** Everything else is engineering; submission rate is a product and relationship problem, and it needs the placement cell.

**AC-15.15 is the one you can hit before the pilot even starts.** Curating official sources for 100 companies is a few afternoons of unglamorous work with no dependency on students, the corpus, or any model — and it's what stops a new company page from being blank. Do it early; it is the highest-certainty work in the module.

**A note on projected corpus growth.** Be careful with the arithmetic in any writeup: a plan that assumes 500 students → 400 experiences is assuming an 80% submission rate, which is not a defensible number and will be challenged. AC-15.11 targets 35%, which is already ambitious. The moat still works comfortably at 25% — one 300-student drive yields ~75 submissions, and AC-15.14's target of 400 needs only five or six such drives. **Present the conservative number; the conclusion survives it, and the credibility is worth more than the bigger figure.**

---

## 14. Build order

| Day | Task |
|---|---|
| 1 | Company / DriveVariant / **Drive (variant × campus × season)** model, alias table, search |
| 2 | Claim + source schema; **`trust_for(source_type, block, age)` matrix**; verification state machine with `is_stale` tracked separately |
| 3 | **Submission form** (build this first — the corpus needs to start filling immediately), incl. narrative + Likert rows |
| 4 | Submission verification: plausibility, dedup, consistency; deletion path with claim re-verification |
| 5 | **Experience objects: verbatim rendering, helpfulness voting, rating aggregates** |
| 6 | Placement-cell archive import tooling |
| 7 | Corroboration + origin dedup (SQL for corpus, MinHash for the official/web path only) |
| 8 | Per-block TTL + staleness, incl. the hard talking-point rule |
| 9 | **Curated official-source table + admin UI** (start the curation backlog in parallel — it's person-hours, not engineering) |
| 10 | Official fetch service: robots, rate limits, targeted extraction + extraction validation, CI compliance check |
| 11 | Fact-block rendering: source chips, community tray, contested rendering, **"Company says" vs "Students report"** |
| 12 | Talking points: generation, claim grounding, staleness suppression, practise CTA |
| 13 | Question ranking with gap personalisation; open-licensed bank ingestion handed to M5 |
| 14 | Preparation coverage (reads M4), START HERE, one-click actions into M6/M10/M16 |
| 15 | Empty states, fabrication audit, gate tests |

**Day 9 is the one to start early.** Curating official URLs for 100+ companies is unglamorous human work with zero engineering dependencies — hand it to whoever has spare afternoons in week one, and it will be finished by the time the fetch service exists.

---

## 15. V1 / V2 scope

The module's default failure is scope creep dressed as rigour. This split is the commitment.

**V1 — build this**

| | |
|---|---|
| Identity | Company · DriveVariant · Drive (variant × campus × season) |
| Sources | Curated official material · student corpus · placement-cell archive |
| Evidence | Four states · promotion rule · corroboration · independence · contradiction · per-block TTL · staleness tracked separately |
| Trust | `source_type × block` matrix · "Company says" for company-stated claims |
| Rendering | **Structured fact blocks, no generated prose** · raw counts · source chips · community tray · contested side-by-side |
| Corpus | Submission form ≤ 3 min · verbatim narratives · helpfulness voting · Likert ratings · review queue |
| Generation | **Talking points only** — claim-grounded, suppressed when stale |
| Personalisation | Question ranking by gap · preparation coverage (reads M4) · START HERE · handoffs to M6/M10/M16 |
| Questions | Open-licensed ingestion → M5 only, licence recorded per item |
| Operational | Deletion · takedown · copyright handling · correction path · anonymity · rate limiting · honest empty state |

**V2 — only after V1 is working and used**

generated factual prose + char-span fact links + NLI validation · broad allowlisted web crawl beyond curated official sources · sophisticated semantic dedup · the full readiness model with confidence bands · year-over-year diff ("what changed") · cross-campus corpus sharing · deeper company intelligence

**The honest test for promoting anything from V2 to V1:** a student, three days from a drive, at 11 p.m., asked for it. Not a reviewer, and not us.

---

## 16. Open decisions

1. **Do we show compensation at all?** It's the first thing students look at and the most contested data. Recommendation: **yes, from cell archives and submissions only, never from the web**, always as a range with counts.
2. **Should the placement cell moderate submissions?** They know which reports are credible. Recommendation: **offer it, don't require it** — if it becomes a bottleneck, the corpus stops growing. Auto-promote on 2 independent consistent reports; cell review only for flagged ones.
3. **Unlock gate: is it coercive?** Requiring a submission to see the full pack could pressure students. Proposal: **submission OR 3 completed mocks** unlocks it, so nobody is forced to contribute, and the basic page is always free.
4. **Cross-campus corpus sharing.** The corpus is much more valuable across colleges, and much more sensitive. Year-2 question; needs institutional agreements. Design the schema so it's possible (`Drive.campus` is already a field).
5. **What happens when a company asks us to remove their data?** We honour it. Write the policy now, publish the contact, and tell the faculty advisor before the pilot rather than during an incident.
6. **Do verbatim narratives need pre-publication review?** Rendering student prose verbatim makes every card a publication decision, not just a data one (EC-15.22, EC-15.23). Recommendation: **automated screening for personal names and abuse, publish immediately if clean, review queue if flagged.** A moderation step on every card will not survive contact with a placement season.
7. **Should helpfulness votes affect claim confidence?** Tempting and wrong. A narrative can be helpful *because* it is an outlier — a warning that the process changed. Recommendation: **helpfulness orders experience cards and nothing else.** It must never feed the promotion rule.
8. **How aggressively do we refresh `recent_work`?** A 14-day TTL across 150 companies is a lot of fetches for a block that is mostly used by the talking-points generator. Recommendation: **refresh lazily on page view, plus a scheduled sweep for companies with an upcoming drive.** Freshness matters where a drive is imminent and nowhere else.
9. **Share-alike obligations from CC BY-SA ingestion.** Stack Exchange content is the largest clean question source available, and its licence propagates. Recommendation: **ingest it, record it, isolate it in M5, and get the faculty advisor's sign-off before the pilot** — this is a publication question as much as an engineering one (§6.8b).

---

## 17. Build amendments

Recorded here because this repo's rule is that the spec changes first. Each entry names the section it amends and why the behaviour differs from what Â§1â€“16 described. Nothing below relaxes a rule; two of them tighten one.

### 17.1 Â§6.6 â€” the talking-point prompt is evidence, not generation

Â§6.6 showed the model producing whole talking points, question included. It no longer produces the question.

A talking point is built on a `questions_hr` / `questions_tech` **claim**, named by `TalkingPoint.prompt_claim_id`, and `prompt` is copied verbatim from it. The model chooses *which* reported question to build on and authors only `suggested_angle`, `likely_followups` and `avoid_text`.

The reason is the one Â§6.5 already makes about fact blocks: what a company asks is knowledge, and knowledge comes from the corpus. A model returning a plausible variant of a real question would have authored a fact about this company's process while appearing to obey every other rule. It also makes the block strictly better â€” the question now renders with its own provenance ("asked in 7 reports"), which the original design could not do.

**Generation is bounded by two layers, in this order:**

1. **The response schema.** `prompt_claim_id` and every entry of `grounding_claim_ids` are constrained to a JSON-Schema `enum` of exactly the ids offered in that request. A hallucinated id cannot be returned, rather than being caught afterwards. This degrades to a strong hint on providers that do not enforce schemas (Â§17.5), which is why it is not the only layer.
2. **Five deterministic screens** in `talking_points.validate_proposal`, applied before anything is stored. A point failing any of them is dropped whole, with the reason recorded â€” nothing is repaired, because a suggestion we had to correct is a suggestion we did not need:

| Screen | Rejects |
|---|---|
| prompt offered | a `prompt_claim_id` outside the offered set |
| grounded | an empty or unoffered `grounding_claim_ids` |
| fresh | grounding that went stale between selection and write |
| **ungrounded term** | any digit or mid-sentence proper noun in generated text that appears in no grounding claim |
| stance | *(reclassifies, never rejects â€” see below)* |

The fourth is the load-bearing one. It is the fact-link idea at the granularity Â§6.6 asks for, and it catches the only failure that matters here: a plausible number or product name the model supplied itself.

**Additions to the data contract** (Â§5), all additive: `TalkingPoint.{prompt_claim_id, avoid_text, avoid_grounding_claim_ids, stance, generated_by, generated_at}` and `RenderedTalkingPoint.{prompt_claim_id, prompt_corroboration, stance, avoid, avoid_grounding_claim_ids}`.

**Stance propagation.** A point grounded *entirely* on `company_stated` claims inherits that stance and renders as "Company says", never with confirmed styling. This closes a gap in the original design: AC-15.7 protected fact blocks from official material being styled as verified, but a talking point built on the same material had no such protection.

**`freshest_grounding_at` is the OLDEST grounding confirmation.** The field name is kept for schema stability. Staleness is decided by the weakest link, because that is the fact that makes the point unsafe to say out loud.

**Selection round-robins across blocks.** Ranking alone gives a bad menu: a four-round drive produces a dozen identically-ranked `technical` claims that crowd out the single `products` and `culture` claim entirely, and the model then writes four variations on "revise arrays". Every block with anything gets its best claim before any block gets its second.

### 17.2 Â§6.8 â€” the validator is two stages, and the second one must cite

Â§6.8 specified "extraction re-checked against its source text". The implementation splits that in two, cheap first, and the ordering is the design:

1. **Deterministic, before any model call.** Every value in the extracted JSON must appear in the source under normalisation â€” number words ("sixty percent") included, and phrase-backed fields like `backlogs_allowed: 0` matched against a trigger table because "no active backlogs" contains no digit. A number that is not on the page fails here, costs nothing, and never reaches a model. This alone catches the failure Â§6.8 names.
2. **Entailment with a citation we verify.** The validator must return `evidence`: an exact span of the source. We then check that it really is a substring. If it is not, validation fails regardless of what the model answered.

That inversion is the point. We are not trusting the validator's judgement; we require a citation and check it ourselves. Model capability is therefore deliberately not load-bearing, which is what makes the cheap tier correct here rather than a compromise.

**The extractor returns structured fields only and never writes a sentence.** `Claim.text` on the official path is rendered from those fields by a template in `ingest/extract.py`. AC-15.5 â€” no model-authored text in a fact block â€” therefore holds structurally on the official path exactly as it does on the corpus path: there is no prose to police because there is no prose. Every string field must additionally be a span of the source, so a string that reaches a student is the company's own wording, quoted.

**Degraded validation.** With no model access, stage 1 still runs and an extraction stands on it, with the excerpt drawn from the source. Blocking ingestion entirely and waving it through are both worse than running the weaker-but-real check and saying so.

**New tables** (Â§5): `m15_fetch_log` (every outbound request, including the refusals â€” the rate limit and quota are computed from these rows, so a fetch that was not logged did not happen), `m15_takedown` (with `blocks_refetch`, because deleting rows alone would be undone by the next nightly run), `m15_model_call` and `m15_generation_run`.

### 17.3 Â§7 â€” new endpoints

```
POST /v1/admin/companies/{id}/talking-points/generate    returns the run record
GET  /v1/admin/fetch-log?domain=                         every request, incl. refusals
GET  /v1/admin/model-calls                               tokens and cost per call
```

`GET/PUT /v1/admin/companies/{id}/official`, `POST /v1/admin/companies/{id}/official/fetch` and `POST /v1/admin/takedown` are as specified in Â§7 and are now implemented.

### 17.4 Â§8 â€” the UI is a rail and six routes

Â§8 described one company page. It is now six, because every screen except search is *about* one company and a single scrolling page made the student scroll past five sections to reach the one they came for.

```
/companies                      search, with report counts before you click
/companies/:id                  overview: START HERE, stat rail, process
/companies/:id/questions        topics by count, questions with provenance
/companies/:id/prep             coverage vs this drive, talking points
/companies/:id/experiences      the corpus, verbatim
/companies/:id/submit           the submission form
/companies/:id/sources          curated official sources + request log
```

A persistent rail holds the company and its sections; `âŒ˜K` searches companies from anywhere. A section the data cannot support is **dimmed with a reason** rather than hidden â€” a hidden link teaches nothing, a dimmed one that says "needs three reports" teaches what the product is waiting for.

The provenance components stay imported from `@ai/core`: what a sourced fact looks like is a platform contract and a nineteenth copy is how it drifts. Layout and chrome are module-local, so the design can move without a version bump in another repo.

### 17.5 Â§11 â€” provider and tier

Tier assignment is a config value, not a code change (master plan Â§47.1 routing rule 4). Resolution order is Anthropic â†’ NVIDIA NIM â†’ Groq â†’ nothing, and with two OpenAI-compatible providers configured they **split by job** rather than one winning: generation to the strongest model available, extraction and validation to the cheap fast one. A provider that fails at transport level fails over to the other, with a warning â€” a silent failover is how you do not notice a provider has been dead for a week.

Two constraints worth writing down because they are invisible until they bite:

- **Schema enforcement varies by model.** `llama-3.3-70b-versatile` and `llama-3.1-8b-instant` reject `response_format: json_schema`; `openai/gpt-oss-120b` enforces it. On a model without enforcement, Â§17.1's first layer degrades from structural to advisory and the five screens carry the whole load. They do â€” but a wall is better than a net, so generation is pointed at a model that enforces.
- **`max_tokens` counts toward the per-minute token limit whether or not it is used.** An optimistic ceiling is not headroom; it is a 413 that reads as "the request was too large" when the request was tiny.

**No model access is a degradation, not a failure.** `CompanyPage.degraded` carries an `LLM` entry with the same shape as a missing upstream module, and the explanation says that the facts on the page never came from a model â€” otherwise a student reads "model unavailable" and doubts everything above it.

### 17.6 Â§12/Â§13 â€” new gates

Twenty-two release gates were added to the thirteen in Â§13.

| Gate | Asserts |
|---|---|
| AC-15.6b | Sweep 100 adversarial proposals; no ungrounded term, invented id or model-authored question survives |
| AC-15.6d | A talking point's question is always a claim, copied |
| AC-15.6e | A stored point is still suppressed when its grounding later ages out |
| AC-15.7b | A point grounded only on `company_stated` claims renders as an attribution |
| AC-15.8aâ€“h | robots.txt first and honoured on careers paths Â· curated domains only Â· no login-walled content Â· 1 req/domain/10s Â· 200/day/domain Â· User-Agent with a contact URL or no fetch Â· excerpt â‰¤300 chars and no page copies Â· no personal data Â· takedown purges and blocks re-fetch |
| AC-15.9a | An invented number is rejected before any model is called |
| AC-15.9b | A validator that cannot quote the source fails, whatever it answered |
| AC-15.9c | A failed validation never renders |

### 17.7 Schema repair on startup

`create_all()` creates missing tables and never alters an existing one, so every field added to a model left every existing database one column short and the next query died. The service now diffs its models against the live database on startup and adds what is missing, backfilling existing rows.

**Additive only** â€” never a drop, rename or retype, because those lose data and this repo's contract is additive anyway: `GET /v1/companies/{id}/page` is read by five modules. Postgres gets Alembic; this is the SQLite development path.

A service that cannot boot against its own older data is not a service you can deploy, and "re-seed" is not a migration strategy.

### 17.8 Credentials

`required_keys.txt` (committed, dummy values, one line per key saying what it buys) and `keys.txt` (real, gitignored) live at the repo root so every module reads the same file. Values already in the environment win, so CI and deployment need no file.

Providers that hand out **per-key** rate limits make a pool of keys a pool of quota, so comma-separated keys are round-robined. It is deliberately not smarter than that: a key that starts failing is a problem to see in the logs, not to route around silently.

### 17.9 §6.9 — how the five ranking terms resolve against real rows

§6.9 gives the scoring formula and leaves every term undefined against the schema. Each is now resolved as follows, and the choices are recorded because three of them are judgement calls rather than readings of the formula:

| Term | Weight | Resolved as |
|---|---|---|
| `frequency_in_corpus` | 0.35 | `corroboration_count` over the largest count in the same block set, so it is 0–1 within *this* company rather than across companies |
| `recency_weight` | 0.25 | `exp(-months/12)` on the **freshest** source of the claim |
| `source_trust` | 0.15 | the **highest** `trust_for(source_type, block, age)` among the claim's sources — a claim is as good as its best evidence, not its average |
| `role_match` | 0.15 | exact variant match `1.0` · company-wide claim `0.5` · claim belonging to a *different* variant `0.0`. With no variant requested the scale inverts: company-wide scores `1.0` and variant-scoped `0.5`, because we do not know which drive the student is sitting |
| `gap_severity` | ×0.6 | `1 - θ(topic)` from M04, applied as a **multiplier, not a fifth added term** — see §17.9b. **With no M04 the multiplier is 1.0 for every question**, so ranking degrades to the evidence score rather than to an arbitrary order |

### 17.9b §6.9 — the gap multiplies, it does not add

§6.9 wrote personalisation as a fifth additive term, `+ 0.10 · (1 + gap_severity)`. Implemented literally, that term cannot do the job the same section claims for it: with frequency weighted at 0.35, the gap can only reorder questions whose report counts land within ~29% of each other, so *"the questions you're least ready for surface first"* was true only among questions of near-identical frequency.

The fix is the operator, not the weight. **An additive term gives the same absolute lift to a question every student is asked and to one asked once in 2023** — which is backwards, because a gap matters *in proportion to how likely the question is*. Being weak on the topic they always ask is urgent; being weak on a topic that came up once two years ago is not.

```
likelihood = (0.35·frequency + 0.25·recency + 0.15·trust + 0.15·role) / 0.90
score      = likelihood × (1 + 0.6 · gap_severity)
```

The four evidence weights keep §6.9's ratios exactly; dividing by their sum rescales `likelihood` to 0–1 without touching their relative pull. **This is a change of operator, not a retune of the evidence model** — which matters, because the evidence model is the part with a defence behind it.

Raising the gap weight instead was the tempting fix and the wrong one: it would surface questions the company barely asks to a student who happens to be weak on them, which is worse advice than the frequency list it replaced. Multiplying is immune to that by construction — a question at a tenth the likelihood is still at a tenth of it after the boost.

**Why 0.6 is safe to make decisive.** A maximally-weak topic lifts a question up to 1.6×, enough to lead anything up to ~37% less likely than itself. That is a strong boost, and it is safe because **ranking never crosses a verification boundary**: the UI keeps one-source claims in the community tray however well they score (AC-15.4), so the pathological case — a single unconfirmed report personalised to the top of the page — is closed by the tray, not by the weight. Evidence decides which section a question appears in; personalisation only orders within it.


**A ranked question exposes an ordering and a reason, never a score.** §6.4 forbids rendering confidence, trust weights and corroboration arithmetic; a `0.72` next to a question is all three at once. `RankedQuestion.reason` carries a phrase — *"your weakest topic"*, *"asked most often"*, *"reported recently"* — and `matches_gap` carries the personalisation the student is allowed to see. The floats stay in the module.

**Ranking never filters.** It orders. A question that ranks last is still rendered, in its verification tray, with its provenance — dropping a low-scoring question would be a silent editorial decision made by a formula.

**Additions to the data contract** (§5), additive: `CompanyPage.ranked_questions: list[RankedQuestion]`, and `RankedQuestion` itself. `fact_blocks` is unchanged: the blocks stay the render contract five modules already read, and ranking rides beside them.

### 17.9c §6.8 — a validator that never answered is not a validator that said no

§17.2 says degraded validation stands on stage 1 "with no model access". The implementation read that as *no key configured*, and treated every other stage-2 failure — a 429, a timeout, a dead provider — as a refusal: `extraction_validated=False`, claim `rejected`, never rendered.

That made **a rate-limited key strictly worse than no key at all.** The identical fact, extracted from the identical page, reached the student when no provider was configured and vanished when one happened to be throttled. A quota exhausted at 11 p.m. is not evidence about a careers page.

Availability failures now take the degraded path, and it is bounded on both sides:

- **The fact survives**, because stage 1 — every value verifiably present in the source — is the check §6.8 actually names, and it really did pass. The excerpt is still a real span of the page.
- **The fact cannot be promoted.** `ClaimSource.validation_degraded` (additive) stops it reaching `confirmed`, which is §10's existing rule that promotion freezes while validation is unavailable rather than defaulting to trust. It renders as `reported`, with its source and date.

**AC-15.9b is unchanged and is the line this must not cross:** a validator that *answers* and cannot quote the source still fails, whatever it answered. The distinction is between "we could not check it as hard as usual" and "we checked it and it failed" — the first is a smaller claim, the second is not a claim at all.

### 17.9d §6.8 — the rate limit paces the caller; it does not silently spend URLs

`fetch()` refuses a request that arrives inside the 10-second per-domain interval, which is right for one request and wrong for a list of them. `ingest_company` passed a single timestamp to every URL, so after the first success every later URL on that domain read "0 seconds since the last fetch" and was refused as `rate_limited`. **A company with four curated pages yielded one**, and the refusals looked like compliance working rather than a caller that never waited.

The pipeline now waits out the remaining interval and advances the timestamp with it (`pace=True`, on in the job, off in tests where there is no real server to be polite to). The limit is unchanged — it is enforced in exactly one place, as before.

### 17.9e §11 — `max_tokens` is a reservation, not a ceiling

Extraction asked for `max_tokens=4096` to produce a handful of small structured fields. Providers count the reservation toward the per-minute token limit whether or not it is used (§17.5), so on a 6000 TPM tier one extraction reserved most of the minute and the validation call behind it always 429'd — which, before §17.9c, silently deleted the fact.

Extraction now reserves 1024, the same lesson `talking_points.MAX_OUTPUT_TOKENS` already records. Measured on the configured provider, per-key budgets are **independent** (two keys drained separately), so §17.8's key pool really is a quota pool and the two levers compose.

### 17.10 §6.2b — the culture contrast is a page section, not only a claim property

The stance machinery landed in the backend (§6.2, AC-15.7) with no screen rendering `culture` or `growth`, which made "Company says beside Students report" true of the data and invisible to the student. The overview now renders the contrast through `CompanySaysVsStudentsReport` from `@ai/core`, pairing official `company_stated` claims with the Likert aggregates and any student-sourced claim in the same block.

**Both halves render even when one is empty**, with a sentence saying which side has nothing on record. Dropping the empty half would quietly turn the contrast back into a verdict — a lone "Company says" panel with no counterweight is exactly the employer-brand reprint Trap 8 describes.

### 17.11 §6.10 — the handoff CTA names the module it needs

`StartHere.cta_target` was computed by the backend and ignored by the UI, so every "Practise this" button on the page was inert. The buttons are now real links to that target.

M06, M10 and M16 own those routes and are `feeds`, not `depends_on` — M15 never calls them (§module.json). Inside the platform shell the link resolves. Running standalone it cannot, so the standalone router answers the handoff routes with a page naming the module that would serve it, in the same shape a missing upstream uses. A dead button teaches a student the product is broken; a sentence teaches them which piece is not running (Rule 1).

