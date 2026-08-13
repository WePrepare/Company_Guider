"""M15 — Company Guider · page assembly.

Spec: plan_in_depth/M15_Company_Guider.md §6.5 (fact blocks), §6.6 (talking
points), §6.10 (preparation), §6.11 (empty state)

Two invariants this module exists to hold, both covered by [GATE] tests:

1. **No model-authored text appears in a fact block.** Every string in a fact
   block is a ``Claim.text`` or ``Claim.structured`` value. V1 generates no
   factual prose at all, so the failure mode is designed out rather than caught.
2. **A talking point with any stale grounding claim is not rendered.** Not
   greyed, not warned — omitted. A student saying "I'm excited about your recent
   work on X" about a discontinued project is worse off than saying nothing.
"""

from __future__ import annotations

import uuid
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime

from ai_core.dependencies import DegradedFeature

from .models import (
    BlockKind,
    Claim,
    ClaimSource,
    Company,
    CompanyPage,
    DataSufficiency,
    DriveVariant,
    ExperienceSubmission,
    FactBlock,
    PreparationCoverage,
    RatingAggregate,
    RenderedClaim,
    RenderedExperience,
    RenderedTalkingPoint,
    StartHere,
    SubmittedRound,
    TalkingPoint,
    VerificationState,
)
from .trust import is_stale

#: Report-count thresholds for `data_sufficiency` (§5, EC-15.1, EC-15.2).
SUFFICIENCY_THIN = 1
SUFFICIENCY_ADEQUATE = 3
SUFFICIENCY_RICH = 10

#: Below this, no preparation estimate is shown at all (EC-15.2).
PREPARATION_MIN_REPORTS = 3

_RATING_ASPECTS = {
    "interviewer_behaviour": "rating_interviewer_behaviour",
    "mentorship": "rating_mentorship",
    "work_life": "rating_work_life",
    "overall": "rating_overall",
}


def _aware(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


def render_claim(
    claim: Claim,
    sources: Sequence[ClaimSource],
    now: datetime,
) -> RenderedClaim:
    """Render one claim for the UI.

    Note what is absent: `confidence`, entailment scores, trust weights. The
    student sees `11 reports · Aug 24–Jan 25`; the floats are for us (§6.4).
    """
    freshest = max(
        (_aware(s.retrieved_at) for s in sources),
        default=_aware(claim.last_confirmed_at),
    )
    return RenderedClaim(
        claim_id=claim.id,
        block=claim.block,
        text=claim.text,
        structured=claim.structured,
        stance=claim.stance,
        verification_state=claim.verification_state,
        is_stale=claim.is_stale,
        corroboration_count=claim.corroboration_count,
        contradiction_count=claim.contradiction_count,
        freshest_source_at=freshest,
        age_days=(now - freshest).days,
        sources=[
            {
                "source_type": s.source_type.value,
                "url": s.url,
                "retrieved_at": _aware(s.retrieved_at).isoformat(),
                "excerpt": s.excerpt,
            }
            for s in sources
        ],
    )


def build_fact_blocks(
    claims: Sequence[Claim],
    sources_by_claim: Mapping[uuid.UUID, Sequence[ClaimSource]],
    now: datetime,
) -> dict[BlockKind, FactBlock]:
    """Group verified claims into blocks. `rejected` is NEVER rendered (§6.4)."""
    grouped: dict[BlockKind, list[RenderedClaim]] = defaultdict(list)
    for claim in claims:
        if claim.verification_state is VerificationState.rejected:
            continue
        grouped[claim.block].append(render_claim(claim, sources_by_claim.get(claim.id, []), now))

    blocks: dict[BlockKind, FactBlock] = {}
    for block, rendered in grouped.items():
        # confirmed first, then reported/contested; stale sinks within its group
        rendered.sort(
            key=lambda c: (
                c.verification_state is not VerificationState.confirmed,
                c.is_stale,
                -c.corroboration_count,
            )
        )
        freshest = max((c.freshest_source_at for c in rendered), default=None)
        blocks[block] = FactBlock(
            kind=block,
            claims=rendered,
            freshest_source_at=freshest,
            is_stale=all(c.is_stale for c in rendered) if rendered else False,
        )
    return blocks


def render_experiences(
    submissions: Sequence[ExperienceSubmission],
    rounds_by_submission: Mapping[uuid.UUID, Sequence[SubmittedRound]],
) -> list[RenderedExperience]:
    """Verbatim, ordered by helpfulness then recency (§6.7).

    Helpfulness orders these cards and **nothing else** — it must never feed the
    promotion rule, because a narrative can be helpful precisely *because* it is
    an outlier warning that the process changed (§16.7).
    """
    live = [s for s in submissions if s.deleted_at is None]
    live.sort(key=lambda s: (-s.helpful_count, -_aware(s.submitted_at).timestamp()))
    out: list[RenderedExperience] = []
    for sub in live:
        rounds = sorted(rounds_by_submission.get(sub.id, []), key=lambda r: r.index)
        out.append(
            RenderedExperience(
                submission_id=sub.id,
                candidate_id=None if sub.anonymous else sub.candidate_id,
                outcome=sub.outcome,
                round_summary=[f"R{r.index} {r.kind.value}" for r in rounds],
                narrative=sub.narrative,
                tip=sub.tip,
                helpful_count=sub.helpful_count,
                submitted_at=_aware(sub.submitted_at),
            )
        )
    return out


def aggregate_ratings(submissions: Sequence[ExperienceSubmission]) -> list[RatingAggregate]:
    """Likert aggregation — a GROUP BY, not sentiment extraction (§6.7)."""
    out: list[RatingAggregate] = []
    live = [s for s in submissions if s.deleted_at is None]
    for aspect, attr in _RATING_ASPECTS.items():
        values = [getattr(s, attr) for s in live if getattr(s, attr) is not None]
        if values:
            out.append(
                RatingAggregate(
                    aspect=aspect, mean=round(sum(values) / len(values), 2), count=len(values)
                )
            )
    return out


def render_talking_points(
    points: Sequence[TalkingPoint],
    claims_by_id: Mapping[uuid.UUID, Claim],
    now: datetime,
) -> list[RenderedTalkingPoint]:
    """Suppress any point whose grounding has gone stale.

    Omitted entirely — not greyed, not warned. A stale fact is something the
    student can discount; a stale talking point actively signals shallow
    research in the one round where the point is to look prepared (§6.3, §6.6).

    A point that names company facts but grounds none of them is also dropped:
    ungrounded generated facts are exactly what this module exists to prevent.
    """
    out: list[RenderedTalkingPoint] = []
    for point in points:
        grounding_ids = [uuid.UUID(str(cid)) for cid in point.grounding_claim_ids]
        if not grounding_ids:
            continue

        claims = [claims_by_id.get(cid) for cid in grounding_ids]
        if any(c is None for c in claims):
            continue
        if any(
            c.is_stale or is_stale(c.block, c.last_confirmed_at, now)
            for c in claims
            if c is not None
        ):
            continue
        if any(c.verification_state is VerificationState.rejected for c in claims if c):
            continue

        out.append(
            RenderedTalkingPoint(
                id=point.id,
                prompt=point.prompt,
                suggested_angle=point.suggested_angle,
                grounding_claim_ids=grounding_ids,
                likely_followups=list(point.likely_followups),
            )
        )
    return out


def topic_frequencies(claims: Sequence[Claim]) -> Counter[str]:
    """Raw counts, never percentages.

    At n = 11 a percentage fabricates precision we do not have, and students
    read `70%` as a property of the company rather than of our sample (§8).
    """
    counts: Counter[str] = Counter()
    for claim in claims:
        if claim.block is BlockKind.technical and claim.structured:
            topic = claim.structured.get("topic")
            if topic:
                counts[str(topic)] += claim.corroboration_count or 1
    return counts


def build_preparation(
    claims: Sequence[Claim],
    candidate_theta: Mapping[str, float] | None,
    report_count: int,
) -> PreparationCoverage | None:
    """The student profile run against this company's observed topic mix.

    The profile itself lives in M4 — this reads theta and compares, it does not
    keep a second copy that would drift (§6.10). Returns None when M4 is
    unavailable or the corpus is too thin to compare against (EC-15.2).
    """
    if candidate_theta is None or report_count < PREPARATION_MIN_REPORTS:
        return None
    freq = topic_frequencies(claims)
    if not freq:
        return None

    per_topic = {topic: round(float(candidate_theta.get(topic, 0.0)), 4) for topic in freq}
    weakest = sorted(per_topic, key=lambda t: (per_topic[t], -freq[t]))[:3]
    return PreparationCoverage(per_topic=per_topic, weakest=weakest, based_on_reports=report_count)


def data_sufficiency_for(report_count: int) -> DataSufficiency:
    if report_count >= SUFFICIENCY_RICH:
        return DataSufficiency.rich
    if report_count >= SUFFICIENCY_ADEQUATE:
        return DataSufficiency.adequate
    if report_count >= SUFFICIENCY_THIN:
        return DataSufficiency.thin
    return DataSufficiency.none


def build_start_here(
    company: Company,
    preparation: PreparationCoverage | None,
    blocks: Mapping[BlockKind, FactBlock],
) -> StartHere:
    """The only section that matters at 11 p.m. three days out (§2.1)."""
    if preparation and preparation.weakest:
        gap = preparation.weakest[0]
        return StartHere(
            headline=f"Your biggest gap for this company: {gap}",
            detail=(
                f"{gap} is the topic you're least ready for among those "
                f"{company.canonical_name} actually asks about."
            ),
            cta_label="Practise this now",
            cta_target=f"/practice?company={company.id}&topic={gap}",
        )
    if BlockKind.process in blocks:
        return StartHere(
            headline="Know the format before you walk in",
            detail=(
                f"We have the reported round structure for {company.canonical_name}. "
                "Practise in that exact format."
            ),
            cta_label="Practise this format",
            cta_target=f"/mock?company={company.id}",
        )
    return StartHere(
        headline=f"We don't have much on {company.canonical_name} yet",
        detail=(
            "Practise a generic mock for this role instead, and ask your seniors "
            "to submit their experience."
        ),
        cta_label="Practise a generic mock",
        cta_target="/mock",
    )


def assemble_page(
    company: Company,
    claims: Sequence[Claim],
    sources_by_claim: Mapping[uuid.UUID, Sequence[ClaimSource]],
    submissions: Sequence[ExperienceSubmission] = (),
    rounds_by_submission: Mapping[uuid.UUID, Sequence[SubmittedRound]] | None = None,
    talking_points: Sequence[TalkingPoint] = (),
    variant: DriveVariant | None = None,
    campus: str = "",
    candidate_id: uuid.UUID | None = None,
    candidate_theta: Mapping[str, float] | None = None,
    degraded: Sequence[DegradedFeature] = (),
    now: datetime | None = None,
) -> CompanyPage:
    """Assemble the living company page (§6.1).

    `degraded` lists features switched off because an upstream module is down.
    It rides on the page so the UI can say what is missing rather than render
    an unexplained gap.
    """
    now = now or datetime.now(UTC)
    rounds_by_submission = rounds_by_submission or {}

    live_subs = [s for s in submissions if s.deleted_at is None]
    report_count = len(live_subs)

    blocks = build_fact_blocks(claims, sources_by_claim, now)
    preparation = build_preparation(claims, candidate_theta, report_count)
    claims_by_id = {c.id: c for c in claims}

    return CompanyPage(
        company_id=company.id,
        company_name=company.canonical_name,
        drive_variant_id=variant.id if variant else None,
        campus=campus,
        candidate_id=candidate_id,
        fact_blocks=blocks,
        experiences=render_experiences(live_subs, rounds_by_submission),
        ratings=aggregate_ratings(live_subs),
        talking_points=render_talking_points(talking_points, claims_by_id, now),
        start_here=build_start_here(company, preparation, blocks),
        preparation=preparation,
        assembled_at=now,
        data_sufficiency=data_sufficiency_for(report_count),
        report_count=report_count,
        degraded=list(degraded),
    )
