"""M15 — Company Guider · likely-question ranking.

Spec: plan_in_depth/M15_Company_Guider.md §6.9, §17.9 (FR-15.10)

    likelihood = (0.35 · frequency_in_corpus
                + 0.25 · recency_weight        exp(-months/12)
                + 0.15 · source_trust
                + 0.15 · role_match) / 0.90

    score      = likelihood × (1 + 0.6 · gap_severity_for_this_candidate)

**The gap multiplies, it does not add** (§17.9). §6.9 wrote the personalisation
as a fifth `+ 0.10 · (1 + gap)` term, and an additive term gives the same
absolute lift to a question asked by every student and to one asked by nobody —
which is backwards. The whole point is that a gap matters *in proportion to how
likely the question is*: being weak on the topic they always ask is urgent,
being weak on a topic that came up once in 2023 is not.

Multiplying gets that for free, and it protects the property an additive term
could not: a near-zero likelihood stays near-zero however weak the student is,
so nothing irrelevant can be personalised onto the top of the page.

The four evidence weights keep §6.9's ratios exactly — dividing by their sum
rescales likelihood to 0..1 without touching their relative pull, so this is a
change of operator, not a retune of the evidence model.

Three rules this module holds, all easy to lose:

1. **Ranking orders, it never filters.** A question that scores last is still
   rendered, in its verification tray, with its provenance. Dropping it would be
   an editorial decision taken silently by a formula.
2. **Ranking never crosses a verification boundary.** Personalisation reorders
   questions *within* what the evidence already earned; the UI keeps one-source
   claims in the community tray no matter how well they score (AC-15.4). That
   segregation is what makes a strong gap boost safe.
3. **The score never reaches the student.** §6.4 forbids rendering confidence,
   trust weights and corroboration arithmetic, and a `0.72` beside a question is
   all three at once. What ships is an ordering, a `matches_gap` flag and a
   reason in words.
"""

from __future__ import annotations

import math
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from .models import BlockKind, Claim, ClaimSource, VerificationState
from .trust import trust_for

#: §6.9's evidence weights, ratios untouched. Their sum normalises `likelihood`
#: to 0..1, which is what lets the gap apply as a proportion rather than as an
#: absolute number whose meaning depends on the scale it lands on.
W_FREQUENCY = 0.35
W_RECENCY = 0.25
W_TRUST = 0.15
W_ROLE = 0.15
W_EVIDENCE_TOTAL = W_FREQUENCY + W_RECENCY + W_TRUST + W_ROLE

#: How far a maximally-weak topic can lift a question: up to 1.6x, so it leads
#: anything up to ~37% less likely than itself (1 - 1/1.6). Chosen to be decisive
#: among comparable questions and powerless among incomparable ones — a question
#: at a tenth the likelihood is still at a tenth of it after the boost.
#:
#: This is the knob. Raising it makes the page more personal and less about the
#: company; the safety floor is rule 2 in the module docstring, not this number.
GAP_BOOST = 0.6

#: Blocks that hold questions. `technical` is topic-level evidence ("round 2
#: covered arrays") rather than a question, and is ranked as topic frequency
#: elsewhere (§6.5).
QUESTION_BLOCKS = (BlockKind.questions_tech, BlockKind.questions_hr)

#: exp(-months/12): a report from a year ago carries about a third the weight of
#: one from this season.
RECENCY_HALF_LIFE_MONTHS = 12.0

#: At or above this, the gap is worth naming to the student as the reason.
GAP_IS_THE_REASON = 0.5

_DAYS_PER_MONTH = 30.4375


@dataclass(frozen=True)
class ScoredClaim:
    """One question, scored. `score` is internal — see the module docstring."""

    claim: Claim
    score: float
    matches_gap: bool
    reason: str
    topic: str | None


def _aware(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


def topics_of(claim: Claim) -> list[str]:
    """Every topic this question might be about, as the corpus recorded them.

    A list rather than a single value because the corpus does not know which
    one. Students tag the ROUND ("round 2 covered recursion and strings") and
    remember questions from it; nobody labels each question. Collapsing that to
    one topic would be picking for them, so both are kept and §6.9 takes the
    worst gap across them: if the student is weak on recursion and this round
    covered recursion, the question is worth surfacing.
    """
    if not claim.structured:
        return []
    topics = claim.structured.get("topics")
    if isinstance(topics, list) and topics:
        return [str(t) for t in topics if t]
    topic = claim.structured.get("topic")
    return [str(topic)] if topic else []


def topic_of(claim: Claim) -> str | None:
    """The single topic, when there is exactly one and it is unambiguous."""
    topics = topics_of(claim)
    return topics[0] if len(topics) == 1 else None


def recency_weight(freshest_at: datetime, now: datetime) -> float:
    """exp(-months/12), clamped at 1.0 for anything reported today or later."""
    months = max((now - _aware(freshest_at)).days, 0) / _DAYS_PER_MONTH
    return math.exp(-months / RECENCY_HALF_LIFE_MONTHS)


def source_trust(
    claim: Claim, sources: Sequence[ClaimSource], now: datetime
) -> float:
    """The best evidence behind this claim, not the average.

    A question reported by one student this season and copied by a web
    aggregator is as good as the student report; averaging it with the
    aggregator would punish the claim for evidence it did not need.
    """
    if not sources:
        return 0.0
    return max(
        trust_for(s.source_type, claim.block, _aware(s.retrieved_at), now) for s in sources
    )


def role_match(claim: Claim, variant_id: uuid.UUID | None) -> float:
    """How well this claim's drive matches the drive the student is sitting.

    TCS NQT and TCS Digital are different processes at the same company
    (§3.2.2), so a claim scoped to the *other* variant scores zero rather than
    being quietly treated as company-wide evidence.

    With no variant requested the scale inverts: we do not know which drive
    they are sitting, so company-wide evidence is the safer thing to surface.
    """
    if variant_id is None:
        return 1.0 if claim.drive_variant_id is None else 0.5
    if claim.drive_variant_id == variant_id:
        return 1.0
    if claim.drive_variant_id is None:
        return 0.5
    return 0.0


def gap_severity(topic: str | None, candidate_mastery: Mapping[str, float] | None) -> float:
    """`1 - mastery_p` for this topic, or 0 when we cannot know.

    The input is M04's `mastery_p` on [0, 1] — the scalar it publishes for
    exactly this purpose — and **not** its `theta`, which is a logit on
    [-4, 4]. `1 - theta` on a logit saturates this term over most of the real
    range and is meaningless in the middle of it.

    Zero rather than a guessed midpoint: with M04 down, or with this topic
    unmeasured, the term contributes the same constant to every question, so
    ranking degrades to the other four factors instead of to an arbitrary order
    that merely looks personalised (§10, Rule 2 — a missing input narrows
    scope, it never invents a score).
    """
    if candidate_mastery is None or topic is None:
        return 0.0
    mastery_p = candidate_mastery.get(topic)
    if mastery_p is None:
        return 0.0
    return max(0.0, min(1.0, 1.0 - float(mastery_p)))


def worst_gap(
    topics: Sequence[str], candidate_mastery: Mapping[str, float] | None
) -> tuple[float, str | None]:
    """The largest gap across the topics a question might be about, and which.

    The maximum rather than the mean: a question from a round that covered
    recursion and strings is worth surfacing if the student is weak on either,
    and averaging would let a strong topic hide a weak one. Returns the topic
    that produced it so §6.9 can name it — "your weakest topic — recursion" is
    actionable in a way "matches your gaps" is not.
    """
    best: tuple[float, str | None] = (0.0, None)
    for topic in topics:
        gap = gap_severity(topic, candidate_mastery)
        if gap > best[0]:
            best = (gap, topic)
    return best


def _reason(
    *,
    matches_gap: bool,
    topic: str | None,
    is_most_asked: bool,
    recency: float,
    corroboration: int,
) -> str:
    """Why this question is where it is, in words a student can act on.

    Never the score, never the weights (§6.4, §17.9).
    """
    if matches_gap and topic:
        return f"your weakest topic — {topic}"
    if is_most_asked and corroboration > 1:
        return f"asked in {corroboration} reports"
    if recency >= 0.75:
        return "reported this season"
    if corroboration > 1:
        return f"reported by {corroboration} students"
    return "reported by one student"


def rank_questions(
    claims: Sequence[Claim],
    sources_by_claim: Mapping[uuid.UUID, Sequence[ClaimSource]],
    *,
    candidate_mastery: Mapping[str, float] | None = None,
    variant_id: uuid.UUID | None = None,
    now: datetime | None = None,
) -> list[ScoredClaim]:
    """Rank this company's reported questions for one candidate (§6.9).

    `rejected` claims are excluded because they are never rendered at all
    (§6.4). Everything else is ordered, not filtered.
    """
    now = now or datetime.now(UTC)

    questions = [
        c
        for c in claims
        if c.block in QUESTION_BLOCKS and c.verification_state is not VerificationState.rejected
    ]
    if not questions:
        return []

    # Normalised within this company: `corroboration_count` is a raw count, and
    # 8 reports means something different at a company with 40 of them than at
    # one with 9.
    busiest = max((c.corroboration_count for c in questions), default=0)
    most_asked = busiest if busiest > 0 else None

    scored: list[ScoredClaim] = []
    for claim in questions:
        sources = sources_by_claim.get(claim.id, [])
        freshest = max(
            (_aware(s.retrieved_at) for s in sources),
            default=_aware(claim.last_confirmed_at),
        )

        topics = topics_of(claim)
        frequency = (claim.corroboration_count / busiest) if busiest else 0.0
        recency = recency_weight(freshest, now)
        trust = source_trust(claim, sources, now)
        role = role_match(claim, variant_id)
        gap, gap_topic = worst_gap(topics, candidate_mastery)
        # The topic we NAME is the one that earned the boost; failing that, the
        # single unambiguous one, if the round had only one.
        topic = gap_topic or topic_of(claim)

        # How likely this question is to come up at all: the company's evidence,
        # and nothing about who is reading. Normalised to 0..1 so the boost
        # below is a proportion of something meaningful.
        likelihood = (
            W_FREQUENCY * frequency + W_RECENCY * recency + W_TRUST * trust + W_ROLE * role
        ) / W_EVIDENCE_TOTAL

        # Then, and only then, who is reading. Multiplying keeps a question the
        # company barely asks at the bottom no matter how weak the student is.
        score = likelihood * (1.0 + GAP_BOOST * gap)

        matches_gap = gap >= GAP_IS_THE_REASON
        scored.append(
            ScoredClaim(
                claim=claim,
                score=score,
                matches_gap=matches_gap,
                topic=topic,
                reason=_reason(
                    matches_gap=matches_gap,
                    topic=topic,
                    is_most_asked=most_asked is not None
                    and claim.corroboration_count == most_asked,
                    recency=recency,
                    corroboration=claim.corroboration_count,
                ),
            )
        )

    # Ties broken by corroboration then recency, so the order is stable across
    # requests rather than dependent on row order — a page that reshuffles on
    # refresh reads as broken.
    scored.sort(key=lambda s: (-s.score, -s.claim.corroboration_count, s.claim.text))
    return scored
