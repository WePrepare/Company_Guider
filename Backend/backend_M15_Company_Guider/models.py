"""M15 — Company Guider · data contracts.

Spec: plan_in_depth/M15_Company_Guider.md §5 (Data contracts)

Identity chain is Company -> DriveVariant -> Drive. Getting this wrong is the
one modelling mistake the spec calls out as not cheaply undoable (§3.2.2), so
`Drive` (variant x campus x season) exists from the first commit.
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from enum import StrEnum

from ai_core.dependencies import DegradedFeature
from pydantic import BaseModel
from pydantic import Field as PydanticField
from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(UTC)


# ─────────────────────────────────────────────────────────────
#  ENUMS
# ─────────────────────────────────────────────────────────────


class SourceType(StrEnum):
    student_submission = "student_submission"
    placement_archive = "placement_archive"
    official = "official"
    web = "web"


class BlockKind(StrEnum):
    # sourced primarily from OFFICIAL material
    products = "products"
    tech_stack = "tech_stack"
    recent_work = "recent_work"
    locations = "locations"
    growth = "growth"
    # sourced primarily from the STUDENT CORPUS
    process = "process"
    technical = "technical"
    questions_tech = "questions_tech"
    questions_hr = "questions_hr"
    tips = "tips"
    # mixed, rendered as "Company says" vs "Students report"
    culture = "culture"
    # official + placement cell
    eligibility = "eligibility"
    # cell archive + submissions only, NEVER web (§16.1)
    compensation = "compensation"


class Stance(StrEnum):
    """`company_stated` means: we are confident the company SAYS this, and we
    assert nothing about whether it is true. Never renders as a verified fact."""

    fact = "fact"
    company_stated = "company_stated"


class VerificationState(StrEnum):
    confirmed = "confirmed"
    reported = "reported"
    contested = "contested"
    rejected = "rejected"


class RoundKind(StrEnum):
    online_test = "online_test"
    written_test = "written_test"
    coding = "coding"
    technical = "technical"
    hr = "hr"
    gd = "gd"
    managerial = "managerial"
    aptitude = "aptitude"


class Outcome(StrEnum):
    selected = "selected"
    rejected_r1 = "rejected_r1"
    rejected_r2 = "rejected_r2"
    rejected_r3 = "rejected_r3"
    rejected_hr = "rejected_hr"
    withdrew = "withdrew"
    result_pending = "result_pending"


class Difficulty(StrEnum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


class DataSufficiency(StrEnum):
    rich = "rich"
    adequate = "adequate"
    thin = "thin"
    none = "none"


# ─────────────────────────────────────────────────────────────
#  IDENTITY
# ─────────────────────────────────────────────────────────────


class Company(SQLModel, table=True):
    __tablename__ = "m15_company"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    canonical_name: str = Field(index=True)
    aliases: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    sector: str = ""
    size_band: str = ""
    hq: str = ""


class CompanyListItem(BaseModel):
    """A row in the company list, with the evidence volume behind it.

    Every field of `Company` plus `report_count`, and the count is the reason
    this model exists. The list endpoint returned the bare table row, so the
    search screen could not tell a company with eleven post-drive reports from
    one the placement cell added yesterday with none — and a student who taps a
    company with no reports, reads an empty page and leaves has learnt that the
    product is thin. The one thing this module knows that nothing else does is
    how much evidence it holds on each company BEFORE you click; not sending it
    made the list page's stated reason for existing unimplementable.

    A response model rather than a column on `Company`: the count is derived
    from `m15_experience_submission` and storing it would be a denormalisation
    that goes stale on every soft delete (EC-15.13).
    """

    id: uuid.UUID
    canonical_name: str
    aliases: list[str] = PydanticField(default_factory=list)
    sector: str = ""
    size_band: str = ""
    hq: str = ""
    #: Live submissions only — soft-deleted ones are excluded, exactly as in
    #: `assemble_page`, so the list and the page can never disagree.
    report_count: int = 0


class OfficialSources(SQLModel, table=True):
    """HAND-CURATED, one-time, ~5 min per company.

    We deliberately do NOT do automated domain discovery — company-name to
    domain resolution fails on acquisitions, regional sites, .in vs .com and
    name collisions, and every failure produces a page confidently about the
    wrong company (§3.2.7, §6.8).
    """

    __tablename__ = "m15_official_sources"

    company_id: uuid.UUID = Field(foreign_key="m15_company.id", primary_key=True)
    official_domain: str
    careers_url: str | None = None
    engineering_blog_url: str | None = None
    newsroom_url: str | None = None
    life_at_url: str | None = None
    jd_urls: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    curated_by: str = ""
    curated_at: date | None = None
    robots_last_checked_at: datetime | None = None


class DriveVariant(SQLModel, table=True):
    """TCS NQT and TCS Digital are DIFFERENT drives at the same company."""

    __tablename__ = "m15_drive_variant"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    company_id: uuid.UUID = Field(foreign_key="m15_company.id", index=True)
    name: str
    role_archetype: str = ""
    typical_package_lpa: float | None = None
    typical_locations: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    bond_months: int | None = None


class Drive(SQLModel, table=True):
    """A specific RUN of a variant.

    TCS Digital at campus A in 2026 is not the same evidence as TCS Digital at
    campus B in 2024, and the page must never silently merge them.
    """

    __tablename__ = "m15_drive"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    drive_variant_id: uuid.UUID = Field(foreign_key="m15_drive_variant.id", index=True)
    campus: str = Field(index=True)
    season: str = ""
    drive_date: date | None = None


# ─────────────────────────────────────────────────────────────
#  EVIDENCE
# ─────────────────────────────────────────────────────────────


class Claim(SQLModel, table=True):
    __tablename__ = "m15_claim"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    company_id: uuid.UUID = Field(foreign_key="m15_company.id", index=True)
    drive_variant_id: uuid.UUID | None = Field(default=None, foreign_key="m15_drive_variant.id")
    drive_id: uuid.UUID | None = Field(default=None, foreign_key="m15_drive.id")
    block: BlockKind = Field(index=True)
    text: str
    structured: dict | None = Field(default=None, sa_column=Column(JSON))
    stance: Stance = Stance.fact

    verification_state: VerificationState = VerificationState.reported
    #: Tracked INDEPENDENTLY of verification_state. A claim can be confirmed by
    #: eleven reports and still be stale; collapsing the two loses the question
    #: that matters most three days before a drive (§6.3, §6.4).
    is_stale: bool = False

    corroboration_count: int = 0
    contradiction_count: int = 0
    #: Internal only — never rendered to a student (§6.4).
    confidence: float = 0.0

    first_seen_at: datetime = Field(default_factory=_utcnow)
    last_confirmed_at: datetime = Field(default_factory=_utcnow)
    ttl_days: int = 90


class ClaimSource(SQLModel, table=True):
    """NOTE: there is no flat `trust` field.

    Trust is resolved at read time as ``trust_for(source_type, block, age)``
    against the matrix in §6.2, because a careers page is excellent evidence
    about office locations and near-worthless evidence about interview
    difficulty.
    """

    __tablename__ = "m15_claim_source"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    claim_id: uuid.UUID = Field(foreign_key="m15_claim.id", index=True)
    source_type: SourceType
    submission_id: uuid.UUID | None = Field(default=None, index=True)
    url: str | None = None
    retrieved_at: datetime = Field(default_factory=_utcnow)
    excerpt: str = ""
    #: Official/web path only: did the extracted structured fact survive
    #: re-check against its source text? (§6.8)
    extraction_validated: bool | None = None
    #: True when only stage 1 could run — the entailment validator was
    #: unreachable, not merely unconvinced. The source still supports its claim,
    #: but it may not promote one to `confirmed`: §10 freezes promotion while
    #: validation is unavailable rather than defaulting to trust.
    validation_degraded: bool = False
    #: Origin key for independence. Two submissions from the same student, or
    #: two web pages copying each other, are ONE source (§6.4).
    origin_key: str = ""


# ─────────────────────────────────────────────────────────────
#  THE CORPUS
# ─────────────────────────────────────────────────────────────


class ExperienceSubmission(SQLModel, table=True):
    __tablename__ = "m15_experience_submission"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    #: Stored, but never rendered when anonymous.
    candidate_id: uuid.UUID = Field(index=True)
    company_id: uuid.UUID = Field(foreign_key="m15_company.id", index=True)
    drive_variant_id: uuid.UUID | None = Field(default=None, foreign_key="m15_drive_variant.id")
    drive_id: uuid.UUID | None = Field(default=None, foreign_key="m15_drive.id", index=True)
    drive_date: date
    campus: str = ""
    anonymous: bool = True

    outcome: Outcome = Outcome.result_pending
    package_offered_lpa: float | None = None
    #: "What surprised you?" — RENDERED VERBATIM (§2.4, §6.7).
    narrative: str | None = None
    #: Also rendered verbatim.
    tip: str | None = None

    #: Optional Likert rows. This is why we never need aspect-based sentiment
    #: extraction over free text — aggregation is a GROUP BY (§6.7).
    rating_interviewer_behaviour: int | None = None
    rating_mentorship: int | None = None
    rating_work_life: int | None = None
    rating_overall: int | None = None

    helpful_count: int = 0

    verification_plausible: bool = True
    verification_duplicate_of: uuid.UUID | None = None
    verification_consistency: float = 1.0
    verification_flags: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    verification_reviewed_by_human: bool = False

    submitted_at: datetime = Field(default_factory=_utcnow)
    #: Soft delete; triggers claim re-verification (EC-15.13).
    deleted_at: datetime | None = None


class SubmittedRound(SQLModel, table=True):
    __tablename__ = "m15_submitted_round"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    submission_id: uuid.UUID = Field(foreign_key="m15_experience_submission.id", index=True)
    index: int
    kind: RoundKind
    duration_min: int | None = None
    topics: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    remembered_questions: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    difficulty: Difficulty = Difficulty.medium
    notes: str | None = None


class FetchLog(SQLModel, table=True):
    """Every outbound request to an official source (§6.8).

    Not a debug log — the enforcement mechanism. The rate limit (1 request per
    domain per 10s) and the daily quota (200/domain) are both computed from
    these rows, so a fetch that was never logged is a fetch that never happened
    as far as the limiter is concerned. That is deliberate: it makes "did we
    actually honour the limits" answerable with a query rather than a promise.
    """

    __tablename__ = "m15_fetch_log"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    domain: str = Field(index=True)
    url: str = ""
    #: HTTP status, or 0 when we never got that far (robots, quota, timeout).
    status: int = 0
    ok: bool = False
    #: Why not, when not: `robots_disallow`, `rate_limited`, `quota_exhausted`,
    #: `off_domain`, `login_wall`, `too_large`, or the transport error.
    reason: str = ""
    bytes_read: int = 0
    fetched_at: datetime = Field(default_factory=_utcnow, index=True)


class Takedown(SQLModel, table=True):
    """A correction or removal request, and when it was honoured (§6.8).

    The spec publishes a 7-day SLA. A promise with no row behind it is not a
    promise, so the request, the action and the gap between them are all
    stored and queryable.
    """

    __tablename__ = "m15_takedown"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    company_id: uuid.UUID | None = Field(default=None, foreign_key="m15_company.id", index=True)
    #: Either a specific URL, or blank to mean "everything from this domain".
    url: str = ""
    domain: str = ""
    requester: str = ""
    reason: str = ""
    received_at: datetime = Field(default_factory=_utcnow, index=True)
    actioned_at: datetime | None = None
    #: How many claim sources were purged when it was actioned.
    sources_purged: int = 0
    #: Blocks re-fetching. A takedown that only deleted rows would be undone by
    #: the next nightly run.
    blocks_refetch: bool = True


class ModelCall(SQLModel, table=True):
    """One language-model call, its tokens and its bill (master plan §46.1).

    Kept because §11 sets a per-operation budget in rupees, and a budget you
    cannot measure is a wish. `cached_in` is here specifically so a prompt
    cache that stops working is *visible* rather than merely expensive —
    caching fails silently, by design of the API.
    """

    __tablename__ = "m15_model_call"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    job: str = Field(index=True)
    model: str = ""
    company_id: uuid.UUID | None = Field(default=None, index=True)
    ok: bool = True
    reason: str = ""
    tokens_in: int = 0
    tokens_out: int = 0
    cached_in: int = 0
    cache_write: int = 0
    cost_inr: float = 0.0
    latency_ms: int = 0
    created_at: datetime = Field(default_factory=_utcnow, index=True)


class GenerationRun(SQLModel, table=True):
    """What a generation job proposed, and what survived validation.

    Every dropped suggestion is recorded with the screen that dropped it. The
    module demands provenance for facts; a generator that cannot say why it
    rejected its own output would be held to a lower standard than the corpus.
    """

    __tablename__ = "m15_generation_run"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    kind: str = Field(index=True)
    company_id: uuid.UUID | None = Field(default=None, index=True)
    drive_variant_id: uuid.UUID | None = None
    model: str = ""
    ok: bool = True
    #: Why nothing was generated at all — no key, refusal, thin corpus.
    reason: str = ""
    offered: int = 0
    proposed: int = 0
    accepted: int = 0
    #: [{"screen": "number_not_in_grounding", "detail": "..."}]
    rejections: list[dict] = Field(default_factory=list, sa_column=Column(JSON))
    started_at: datetime = Field(default_factory=_utcnow)
    finished_at: datetime | None = None


class ExperienceHelpfulVote(SQLModel, table=True):
    """One vote per candidate, idempotent (EC-15.24)."""

    __tablename__ = "m15_experience_helpful_vote"

    submission_id: uuid.UUID = Field(foreign_key="m15_experience_submission.id", primary_key=True)
    candidate_id: uuid.UUID = Field(primary_key=True)
    voted_at: datetime = Field(default_factory=_utcnow)


class TalkingPoint(SQLModel, table=True):
    """The ONLY generated block in V1.

    The LLM writes the framing; every company-specific fact inside it must
    trace to a claim in ``grounding_claim_ids`` (§6.6).

    Note what is NOT generated: ``prompt``. The question a talking point is
    built around is copied from a `questions_hr` / `questions_tech` claim and
    identified by ``prompt_claim_id``, so it renders with its own provenance —
    "asked 7 of 8 reports" — rather than being a plausible question a model
    supplied. Generation is confined to ``suggested_angle``,
    ``likely_followups`` and ``avoid_text``: framing, never knowledge.
    """

    __tablename__ = "m15_talking_point"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    company_id: uuid.UUID = Field(foreign_key="m15_company.id", index=True)
    drive_variant_id: uuid.UUID | None = Field(default=None, foreign_key="m15_drive_variant.id")
    #: COPIED VERBATIM from the claim named by `prompt_claim_id`. Never model text.
    prompt: str
    #: The question claim this point is built on. Null only for the small
    #: catalogue of universal prompts ("Tell me about yourself"), which name no
    #: company and therefore need no company provenance.
    prompt_claim_id: uuid.UUID | None = Field(default=None, foreign_key="m15_claim.id")
    #: GENERATED.
    suggested_angle: str
    #: Non-empty if the angle names any company fact.
    grounding_claim_ids: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    #: GENERATED.
    likely_followups: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    #: GENERATED. "Don't say X" — grounded like everything else, because the
    #: reason it landed badly is itself a reported fact.
    avoid_text: str | None = None
    avoid_grounding_claim_ids: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    #: `company_stated` when EVERY grounding claim is the company talking about
    #: itself. Such a point renders as "Company says", never as a verified fact
    #: (§6.2b, AC-15.7).
    stance: Stance = Stance.fact

    #: The timestamp that decides staleness: the OLDEST grounding confirmation,
    #: because the weakest link is what makes the point unsafe to say out loud.
    #: (Field name kept for schema stability; semantics are per §6.6.)
    freshest_grounding_at: datetime = Field(default_factory=_utcnow)

    #: Which model wrote the framing, and when. Generation gets the same
    #: provenance discipline the facts get.
    generated_by: str = ""
    generated_at: datetime = Field(default_factory=_utcnow)


class ReportReason(StrEnum):
    """Why a student says a fact is wrong.

    A free-text box alone would make every report a reading task; a dropdown
    alone would lose the one detail that makes a report actionable. Both, and
    the reason drives what happens next: `outdated` is a staleness signal,
    `never_happened` is a corroboration signal, and they are not the same
    correction.
    """

    outdated = "outdated"
    never_happened = "never_happened"
    wrong_detail = "wrong_detail"
    not_this_company = "not_this_company"
    other = "other"


class ClaimReport(SQLModel, table=True):
    """FR-15.14 — "Something wrong?", and the review that follows it.

    A report is NOT a vote and does not move a claim on its own. One student
    saying "they don't ask DSA" against eight reports that say otherwise is
    evidence about that student's round, not about the company, and letting a
    single report demote a corroborated claim would hand any one person an
    edit button on everybody else's page.

    What it does do is queue a human look, and record that the student was
    heard. §17.9's rule applies here too: the fix for a wrong fact is more
    evidence, not fewer facts.
    """

    __tablename__ = "m15_claim_report"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    claim_id: uuid.UUID = Field(foreign_key="m15_claim.id", index=True)
    company_id: uuid.UUID = Field(foreign_key="m15_company.id", index=True)
    #: Nullable: the correction path is open to anyone reading the page, and
    #: requiring identity would suppress exactly the reports worth having.
    candidate_id: uuid.UUID | None = Field(default=None, index=True)
    reason: ReportReason = ReportReason.other
    note: str = ""
    created_at: datetime = Field(default_factory=_utcnow, index=True)

    reviewed_at: datetime | None = None
    reviewed_by: str = ""
    #: What the reviewer did, in the words the student is shown.
    resolution: str = ""
    upheld: bool | None = None


# ─────────────────────────────────────────────────────────────
#  API / COMPUTED CONTRACTS  (not persisted)
# ─────────────────────────────────────────────────────────────


class ExperienceRating(BaseModel):
    interviewer_behaviour: int | None = PydanticField(default=None, ge=1, le=5)
    mentorship: int | None = PydanticField(default=None, ge=1, le=5)
    work_life: int | None = PydanticField(default=None, ge=1, le=5)
    overall: int | None = PydanticField(default=None, ge=1, le=5)


class SubmittedRoundIn(BaseModel):
    index: int
    kind: RoundKind
    duration_min: int | None = None
    topics: list[str] = PydanticField(default_factory=list)
    remembered_questions: list[str] = PydanticField(default_factory=list)
    difficulty: Difficulty = Difficulty.medium
    notes: str | None = None


class ExperienceSubmissionIn(BaseModel):
    candidate_id: uuid.UUID
    company_id: uuid.UUID
    drive_variant_id: uuid.UUID | None = None
    drive_id: uuid.UUID | None = None
    drive_date: date
    campus: str = ""
    anonymous: bool = True
    rounds: list[SubmittedRoundIn] = PydanticField(default_factory=list)
    outcome: Outcome = Outcome.result_pending
    package_offered_lpa: float | None = None
    narrative: str | None = None
    tip: str | None = None
    ratings: ExperienceRating = PydanticField(default_factory=ExperienceRating)


class OfficialSourcesIn(BaseModel):
    """The five URLs a human records once, in about five minutes (§6.8).

    Curated, never discovered. Company-name to domain resolution fails on
    acquisitions, regional sites, `.in` vs `.com` and the consulting arm vs the
    product arm — and every one of those failures produces a page confidently
    about the wrong company.
    """

    official_domain: str
    careers_url: str | None = None
    engineering_blog_url: str | None = None
    newsroom_url: str | None = None
    life_at_url: str | None = None
    jd_urls: list[str] = PydanticField(default_factory=list)
    curated_by: str = ""


class TakedownIn(BaseModel):
    """A correction or removal request. Honoured within 7 days (§6.8)."""

    company_id: uuid.UUID | None = None
    url: str = ""
    domain: str = ""
    requester: str = ""
    reason: str = ""
    #: Purge immediately rather than queueing for the next review.
    action_now: bool = True


class IngestReportOut(BaseModel):
    """What one official-source run did, for the curation screen."""

    company_id: uuid.UUID
    urls_attempted: int = 0
    urls_fetched: int = 0
    facts_extracted: int = 0
    facts_validated: int = 0
    claims_written: int = 0
    notes: list[str] = PydanticField(default_factory=list)


class SubmissionVerification(BaseModel):
    plausible: bool
    duplicate_of: uuid.UUID | None = None
    consistency_with_peers: float = 1.0
    flags: list[str] = PydanticField(default_factory=list)
    reviewed_by_human: bool = False


class RenderedClaim(BaseModel):
    """A claim as it reaches the UI. Note the absence of `confidence`.

    The student sees `11 reports · Aug 24–Jan 25`; the floats are for us (§6.4).
    """

    claim_id: uuid.UUID
    block: BlockKind
    text: str
    structured: dict | None = None
    stance: Stance
    verification_state: VerificationState
    is_stale: bool
    corroboration_count: int
    contradiction_count: int
    freshest_source_at: datetime
    age_days: int
    sources: list[dict] = PydanticField(default_factory=list)


class FactBlock(BaseModel):
    """V1: NO generated prose.

    Structured claims rendered directly, each with source, date and count.
    `prose` + `fact_links` are V2 only (FR-15.27).
    """

    kind: BlockKind
    claims: list[RenderedClaim] = PydanticField(default_factory=list)
    freshest_source_at: datetime | None = None
    is_stale: bool = False


class RenderedExperience(BaseModel):
    submission_id: uuid.UUID
    #: Absent when the submitter chose anonymity.
    candidate_id: uuid.UUID | None = None
    outcome: Outcome
    round_summary: list[str] = PydanticField(default_factory=list)
    narrative: str | None = None
    tip: str | None = None
    helpful_count: int = 0
    submitted_at: datetime
    #: The day of the drive it describes, which can be long before it was written.
    drive_date: date | None = None


class RatingAggregate(BaseModel):
    aspect: str
    mean: float
    count: int


class RenderedTalkingPoint(BaseModel):
    """A talking point as it reaches the UI.

    Additive fields only: `GET /v1/companies/{id}/page` is a contract five
    modules read, so nothing here is ever renamed or removed.
    """

    id: uuid.UUID
    prompt: str
    suggested_angle: str
    grounding_claim_ids: list[uuid.UUID] = PydanticField(default_factory=list)
    likely_followups: list[str] = PydanticField(default_factory=list)

    #: Provenance for the QUESTION itself. The UI renders "asked 7 of 8
    #: reports" from these, which is why the prompt is a claim and not a
    #: sentence a model wrote.
    prompt_claim_id: uuid.UUID | None = None
    prompt_corroboration: int = 0

    #: `company_stated` when every grounding claim is the company describing
    #: itself. The UI must render such a point as "Company says" and must never
    #: give it confirmed styling (AC-15.7).
    stance: Stance = Stance.fact

    avoid: str | None = None
    avoid_grounding_claim_ids: list[uuid.UUID] = PydanticField(default_factory=list)


class RankedQuestion(BaseModel):
    """One reported question, in the order §6.9 puts it in.

    Note what is absent: the score, and every term that produced it. §6.4 keeps
    confidence, trust weights and corroboration arithmetic off the page, and a
    `0.72` beside a question is all three at once. What ships is the ordering,
    `matches_gap`, and `reason` — a phrase the student can act on (§17.9).

    The claim itself still renders from `fact_blocks` with its full provenance;
    this carries the ordering, not a second copy of the evidence.
    """

    claim_id: uuid.UUID
    block: BlockKind
    text: str
    topic: str | None = None
    corroboration_count: int = 0
    verification_state: VerificationState
    is_stale: bool
    #: True when this question's topic is one the candidate is weakest on. The
    #: personalisation the student is allowed to see.
    matches_gap: bool = False
    #: Why it sits here, in words: "your weakest topic — recursion".
    reason: str = ""


class PreparationCoverage(BaseModel):
    """V1 stands in for the readiness model (FR-15.26).

    Coverage bars and a named weakest topic are easy to explain and hard to
    over-trust (§6.10).
    """

    per_topic: dict[str, float] = PydanticField(default_factory=dict)
    weakest: list[str] = PydanticField(default_factory=list)
    based_on_reports: int = 0


class StartHere(BaseModel):
    headline: str
    detail: str
    cta_label: str
    cta_target: str


class CompanyPage(BaseModel):
    """A LIVING page, not a generated report (§1, §6.1)."""

    company_id: uuid.UUID
    company_name: str
    drive_variant_id: uuid.UUID | None = None
    campus: str = ""
    candidate_id: uuid.UUID | None = None
    fact_blocks: dict[BlockKind, FactBlock] = PydanticField(default_factory=dict)
    experiences: list[RenderedExperience] = PydanticField(default_factory=list)
    ratings: list[RatingAggregate] = PydanticField(default_factory=list)
    talking_points: list[RenderedTalkingPoint] = PydanticField(default_factory=list)
    #: The question blocks in §6.9's order, gap-weighted for this candidate.
    #: Rides beside `fact_blocks` rather than reordering them: the blocks are
    #: the contract five modules already read.
    ranked_questions: list[RankedQuestion] = PydanticField(default_factory=list)
    start_here: StartHere | None = None
    preparation: PreparationCoverage | None = None
    assembled_at: datetime = PydanticField(default_factory=_utcnow)
    data_sufficiency: DataSufficiency = DataSufficiency.none
    report_count: int = 0

    #: Features switched off because an upstream module is not running.
    #:
    #: Never an empty gap in the UI: the page names what is missing and which
    #: module it needs. A missing dependency narrows the SCOPE of the page,
    #: never its quality, and never silently (§10, Rule 2).
    degraded: list[DegradedFeature] = PydanticField(default_factory=list)
