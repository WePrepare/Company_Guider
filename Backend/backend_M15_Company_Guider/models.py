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
    """

    __tablename__ = "m15_talking_point"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    company_id: uuid.UUID = Field(foreign_key="m15_company.id", index=True)
    drive_variant_id: uuid.UUID | None = Field(default=None, foreign_key="m15_drive_variant.id")
    prompt: str
    #: GENERATED.
    suggested_angle: str
    #: Non-empty if the angle names any company fact.
    grounding_claim_ids: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    #: GENERATED.
    likely_followups: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    freshest_grounding_at: datetime = Field(default_factory=_utcnow)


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


class RatingAggregate(BaseModel):
    aspect: str
    mean: float
    count: int


class RenderedTalkingPoint(BaseModel):
    id: uuid.UUID
    prompt: str
    suggested_angle: str
    grounding_claim_ids: list[uuid.UUID] = PydanticField(default_factory=list)
    likely_followups: list[str] = PydanticField(default_factory=list)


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
