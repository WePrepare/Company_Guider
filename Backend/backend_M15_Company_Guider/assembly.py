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
    RankedQuestion,
    RatingAggregate,
    RenderedClaim,
    RenderedExperience,
    RenderedTalkingPoint,
    Stance,
    StartHere,
    SubmittedRound,
    TalkingPoint,
    VerificationState,
)
from .ranking import rank_questions
from .submissions import awaiting_review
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


def _words(kind: str) -> str:
    """`written_test` -> "written test", `hr` -> "HR": a round kind as said aloud."""
    return " ".join(w.upper() if len(w) <= 2 else w for w in kind.split("_") if w)


def readable_text(claim: Claim) -> str:
    """The claim as a sentence for the page.

    `claim.text` is also the claim's IDENTITY: `service._upsert_claim` matches a
    second report to the first by it, which is what makes two reports a
    corroboration. So the stored wording stays exactly as every earlier report
    wrote it ("The process has 1 rounds: written_test."), and the page reads
    the structured half instead, which says the same thing in words
    (2026-10-13). A claim without that structure shows as stored.
    """
    data = claim.structured or {}
    rounds = data.get("rounds")
    if claim.block == BlockKind.process and isinstance(rounds, list) and rounds:
        kinds = [
            _words(str(r.get("kind", ""))) for r in rounds if isinstance(r, dict) and r.get("kind")
        ]
        if len(kinds) == len(rounds):
            count = len(kinds)
            return f"The process has {count} round{'' if count == 1 else 's'}: {', '.join(kinds)}."
    if data.get("round_kind") and data.get("topic") and claim.text.startswith("Round "):
        index = claim.text.split(" ", 2)[1]
        return f"Round {index} ({_words(str(data['round_kind']))}) covers {data['topic']}."
    return claim.text


def stale_now(claim: Claim, now: datetime) -> bool:
    """Out of date today, not on the day it was last checked.

    `Claim.is_stale` is only written when a company is re-verified, which happens when
    somebody adds or removes a report. A company nobody reported on again kept its facts
    marked current for ever, which is exactly the company whose facts have aged.
    """
    return claim.is_stale or is_stale(claim.block, claim.last_confirmed_at, now)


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
        text=readable_text(claim),
        structured=claim.structured,
        stance=claim.stance,
        verification_state=claim.verification_state,
        is_stale=stale_now(claim, now),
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
                drive_date=sub.drive_date,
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


def _usable(claims: Sequence[Claim | None], now: datetime) -> bool:
    """Every claim present, fresh and not rejected."""
    if any(c is None for c in claims):
        return False
    for claim in claims:
        if claim is None:
            return False
        if claim.is_stale or is_stale(claim.block, claim.last_confirmed_at, now):
            return False
        if claim.verification_state is VerificationState.rejected:
            return False
    return True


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

    Two rules layered on top of that, both enforced HERE as well as at write
    time, because this function is the last thing between a stored row and a
    student:

    - The "don't say" line has its own grounding and its own freshness. When
      that goes stale the line is dropped and the point survives — the advice
      about the company is still good; only the evidence that a particular
      answer landed badly has aged out.
    - Stance is recomputed rather than trusted. A point grounded entirely on
      the company describing itself is `company_stated` no matter what was
      persisted, so it can never be styled as a verified fact (AC-15.7).
    """
    out: list[RenderedTalkingPoint] = []
    for point in points:
        # `or []` is not defensive clutter: a JSON list column added to an
        # existing database holds NULL for rows written before it existed, and
        # iterating that is a 500 on a page rather than a missing field. The
        # page renders what it has; a row from an older schema is missing data,
        # not a reason to fail.
        grounding_ids = [uuid.UUID(str(cid)) for cid in (point.grounding_claim_ids or [])]
        if not grounding_ids:
            continue

        claims = [claims_by_id.get(cid) for cid in grounding_ids]
        if not _usable(claims, now):
            continue

        avoid_ids = [uuid.UUID(str(cid)) for cid in (point.avoid_grounding_claim_ids or [])]
        avoid_claims = [claims_by_id.get(cid) for cid in avoid_ids]
        keep_avoid = bool(point.avoid_text) and bool(avoid_ids) and _usable(avoid_claims, now)

        stance = (
            Stance.company_stated
            if all(c is not None and c.stance is Stance.company_stated for c in claims)
            else Stance.fact
        )

        prompt_claim = claims_by_id.get(point.prompt_claim_id) if point.prompt_claim_id else None

        out.append(
            RenderedTalkingPoint(
                id=point.id,
                prompt=point.prompt,
                suggested_angle=point.suggested_angle,
                grounding_claim_ids=grounding_ids,
                likely_followups=list(point.likely_followups),
                prompt_claim_id=point.prompt_claim_id,
                prompt_corroboration=prompt_claim.corroboration_count if prompt_claim else 0,
                stance=stance,
                avoid=point.avoid_text if keep_avoid else None,
                avoid_grounding_claim_ids=avoid_ids if keep_avoid else [],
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


def build_ranked_questions(
    claims: Sequence[Claim],
    sources_by_claim: Mapping[uuid.UUID, Sequence[ClaimSource]],
    candidate_mastery: Mapping[str, float] | None,
    variant_id: uuid.UUID | None,
    now: datetime,
) -> list[RankedQuestion]:
    """The reported questions, ordered by §6.9 and weighted by this student's gaps.

    Every scored claim survives into the output: ranking orders the questions,
    it never removes one. A question at the bottom of this list still renders in
    its verification tray with its provenance — the alternative is a formula
    quietly deciding what a student never sees (§17.9).
    """
    return [
        RankedQuestion(
            claim_id=scored.claim.id,
            block=scored.claim.block,
            text=scored.claim.text,
            topic=scored.topic,
            corroboration_count=scored.claim.corroboration_count,
            verification_state=scored.claim.verification_state,
            is_stale=stale_now(scored.claim, now),
            matches_gap=scored.matches_gap,
            reason=scored.reason,
        )
        for scored in rank_questions(
            claims,
            sources_by_claim,
            candidate_mastery=candidate_mastery,
            variant_id=variant_id,
            now=now,
        )
    ]


def build_preparation(
    claims: Sequence[Claim],
    candidate_mastery: Mapping[str, float] | None,
    report_count: int,
) -> PreparationCoverage | None:
    """The student profile run against this company's observed topic mix.

    The profile itself lives in M4 — this reads its mastery scalars and
    compares, it does not keep a second copy that would drift (§6.10). Returns
    None when M4 is unavailable or the corpus is too thin to compare against
    (EC-15.2).

    Values are M04's `mastery_p` on [0, 1], never its `theta`: theta is a logit
    on [-4, 4] where 0.0 means "exactly average", so a topic M04 has not
    measured must be ABSENT here rather than defaulted — a default of 0.0 is a
    confident claim about a student nobody has asked a question.
    """
    if candidate_mastery is None or report_count < PREPARATION_MIN_REPORTS:
        return None
    freq = topic_frequencies(claims)
    if not freq:
        return None

    per_topic = {
        topic: round(float(candidate_mastery[topic]), 4)
        for topic in freq
        if candidate_mastery.get(topic) is not None
    }
    if not per_topic:
        # M4 answered and has measured none of this company's topics. A row of
        # bars at 0.0 would read as "you are weak at all of it"; the honest
        # render is no block, and `degraded` already names what was missing.
        return None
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
        # Topics are stored as reported ("recursion"); a headline and a
        # sentence both start with a capital. The link keeps the label as is.
        named = gap[:1].upper() + gap[1:]
        return StartHere(
            headline=f"Your biggest gap for this company: {named}",
            detail=(
                f"{named} is the topic you're least ready for among those "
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
                "Pick the drive you are sitting and practise for it."
            ),
            # Not `/mock?company=`: a mock is planned from a DRIVE, and with only a
            # company it is a general interview under a button that promised this one.
            cta_label="Choose your drive",
            cta_target=f"/companies/{company.id}/prep",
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
    candidate_mastery: Mapping[str, float] | None = None,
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

    # A flagged report waits for a person: its words may name somebody, and its facts
    # are the ones that disagreed. Neither is on the page until it has been read.
    live_subs = [s for s in submissions if s.deleted_at is None and not awaiting_review(s)]
    report_count = len(live_subs)

    blocks = build_fact_blocks(claims, sources_by_claim, now)
    preparation = build_preparation(claims, candidate_mastery, report_count)
    claims_by_id = {c.id: c for c in claims}
    ranked = build_ranked_questions(
        claims, sources_by_claim, candidate_mastery, variant.id if variant else None, now
    )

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
        ranked_questions=ranked,
        start_here=build_start_here(company, preparation, blocks),
        preparation=preparation,
        assembled_at=now,
        data_sufficiency=data_sufficiency_for(report_count),
        report_count=report_count,
        degraded=list(degraded),
    )
