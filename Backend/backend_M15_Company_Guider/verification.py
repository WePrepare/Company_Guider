"""M15 — Company Guider · verification engine.

Spec: plan_in_depth/M15_Company_Guider.md §6.4

The promotion rule is the module's actual safety mechanism. The four states are
its *output*, not a substitute for it: simplifying what the student sees is not
an argument for simplifying what decides what they see.

Three properties this module must never lose:

1. **Staleness is computed separately from evidence strength.** A claim can be
   confirmed by eleven reports and still be stale.
2. **Web can never alone produce a `confirmed` claim, in any block.**
3. **A `company_stated` claim can never be `confirmed` at all** — it is an
   attribution, not a verified fact.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from urllib.parse import urlparse

from .models import BlockKind, Claim, ClaimSource, SourceType, Stance, VerificationState
from .trust import is_authoritative_for, is_ingestible, is_stale, trust_for

#: A claim needs this many independent supporting origins to be promoted on
#: corroboration alone (§6.4 step 4).
INDEPENDENT_CORROBORATION_REQUIRED = 2

#: Independent contradicting origins needed before a claim becomes `contested`
#: rather than simply outvoted (§6.4 step 3).
CONTRADICTION_REQUIRED = 2

#: Fields where only ONE value can be true for a given drive.
#:
#: Everything else is ADDITIVE and must never be read as disagreement: "round 1
#: covers recursion" and "round 1 covers strings" are both true, and two
#: remembered questions are not rivals. Getting this wrong floods the page with
#: false "reports disagree" banners, which teaches students to ignore the one
#: signal that should stop them.
#:
#: `compensation` is deliberately absent: a spread of reported packages is a
#: range to display with counts, not a contest (EC-15.8).
SINGULAR_FIELDS: dict[BlockKind, frozenset[str]] = {
    BlockKind.process: frozenset({"round_count"}),
    BlockKind.eligibility: frozenset(
        {"min_percentage", "min_cgpa", "max_backlogs", "backlogs_allowed", "bond_months"}
    ),
}


@dataclass
class VerificationResult:
    state: VerificationState
    is_stale: bool
    corroboration_count: int = 0
    contradiction_count: int = 0
    #: Internal only — never rendered to a student (§6.4).
    confidence: float = 0.0
    independent_origins: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)


def origin_key_for(source: ClaimSource) -> str:
    """Identity used for independence.

    Two submissions from the same student, or two web pages copying each other,
    are ONE source (§6.4 step 2). The corpus side is a plain group-by on the
    submitter; MinHash is only needed on the official/web path, where
    copy-paste aggregators are real.

    Publisher, not page: four pages on ``careers.acme.com`` are the same
    publisher saying the same thing four times, which is not corroboration.
    """
    if source.origin_key:
        return source.origin_key
    if source.source_type is SourceType.student_submission and source.submission_id:
        return f"submission:{source.submission_id}"
    if source.url:
        host = urlparse(source.url).netloc.lower()
        return f"host:{host}" if host else f"url:{source.url}"
    return f"source:{source.id}"


def dedupe_by_origin(sources: Iterable[ClaimSource]) -> list[ClaimSource]:
    """Keep one source per origin, preferring the most recently retrieved."""
    best: dict[str, ClaimSource] = {}
    for s in sources:
        key = origin_key_for(s)
        current = best.get(key)
        if current is None or _aware(s.retrieved_at) > _aware(current.retrieved_at):
            best[key] = s
    return list(best.values())


def _aware(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


def supports(source: ClaimSource, block: BlockKind) -> bool:
    """Does this source actually support its claim?

    Corpus and archive material arrives already structured from form fields, so
    asking whether a submission "entails" the field it literally *is* would be
    theatre (§3.2.5). Official and web claims are extracted from prose, so they
    must have survived extraction validation (§6.8).
    """
    if not is_ingestible(source.source_type, block):
        return False
    if source.source_type in (SourceType.student_submission, SourceType.placement_archive):
        return True
    return bool(source.extraction_validated)


def find_contradictions(claim: Claim, peers: Sequence[Claim]) -> list[Claim]:
    """Peers that assert a different value for the same *singular* field.

    V1 detects contradiction structurally rather than with NLI: two reports of
    the same drive disagreeing on round count or bond length is the realistic
    case, and it is exactly detectable. Free-text disagreement is left to the
    review queue.
    """
    singular = SINGULAR_FIELDS.get(claim.block)
    if not singular or not claim.structured:
        return []

    mine = {k: v for k, v in claim.structured.items() if k in singular}
    if not mine:
        return []

    out: list[Claim] = []
    for peer in peers:
        if peer.id == claim.id or peer.block is not claim.block:
            continue
        if peer.drive_variant_id != claim.drive_variant_id:
            continue
        if peer.drive_id != claim.drive_id:
            continue
        if not peer.structured:
            continue
        shared = mine.keys() & peer.structured.keys()
        if shared and any(mine[k] != peer.structured[k] for k in shared):
            out.append(peer)
    return out


def verify(
    claim: Claim,
    sources: Sequence[ClaimSource],
    contradicting_sources: Sequence[ClaimSource] = (),
    now: datetime | None = None,
) -> VerificationResult:
    """Resolve a claim's verification state and staleness.

    Returns both, separately and always — staleness never overwrites the state.
    """
    now = now or datetime.now(UTC)
    stale = is_stale(claim.block, claim.last_confirmed_at, now)

    # 1. Which sources actually support the claim?
    supporting = [s for s in sources if supports(s, claim.block)]
    if not supporting:
        return VerificationResult(
            state=VerificationState.rejected,
            is_stale=stale,
            reasons=["no supporting source survived validation"],
        )

    # 2. Independence.
    independent = dedupe_by_origin(supporting)
    origins = sorted(origin_key_for(s) for s in independent)
    independent_contradicting = dedupe_by_origin(
        s for s in contradicting_sources if supports(s, claim.block)
    )

    confidence = max(
        (trust_for(s.source_type, claim.block, s.retrieved_at, now) for s in independent),
        default=0.0,
    )

    result = VerificationResult(
        state=VerificationState.reported,
        is_stale=stale,
        corroboration_count=len(independent),
        contradiction_count=len(independent_contradicting),
        confidence=round(confidence, 4),
        independent_origins=origins,
    )

    # 3. Contradiction. Reality is often contested; hiding that is the lie.
    if (
        len(independent_contradicting) >= CONTRADICTION_REQUIRED
        and len(independent) >= INDEPENDENT_CORROBORATION_REQUIRED
    ):
        result.state = VerificationState.contested
        result.reasons.append(
            f"{len(independent)} independent reports contradicted by "
            f"{len(independent_contradicting)}"
        )
        return result

    # 3b. A `company_stated` claim is an ATTRIBUTION, not a verified fact.
    #
    # "Confirmed" means we have established that something is true. We have
    # established no such thing about "we invest heavily in mentorship" — only
    # that the company says it, which is what companies do. Corroboration
    # cannot bridge that gap: several official pages agreeing is the same
    # publisher repeating itself.
    #
    # So this caps at `reported` and renders as "Company says", never a check
    # mark (§6.2b, §8, Trap 8, AC-15.7).
    if claim.stance is Stance.company_stated:
        result.reasons.append("company_stated claims are attributions, never confirmed")
        return result

    # 4. Promotion rule.
    #
    # A source whose validation was DEGRADED cannot promote. It passed the
    # deterministic check — every value it asserts really is on the page — so it
    # supports its claim and the claim renders as `reported` with its source and
    # date. What it did not get is the entailment check, and §10 is explicit
    # that when validation is unavailable we freeze promotion rather than
    # defaulting to trust: nothing new becomes `confirmed`.
    #
    # This is the difference between "we could not check it as hard as usual"
    # and "we checked it and it failed". The first is a smaller claim; the
    # second is not a claim at all.
    fully_validated = [s for s in independent if not s.validation_degraded]
    authoritative = [
        s for s in fully_validated if is_authoritative_for(s.source_type, claim.block)
    ]
    if authoritative:
        result.state = VerificationState.confirmed
        result.reasons.append(
            f"authoritative source ({authoritative[0].source_type.value}) for "
            f"block {claim.block.value}"
        )
        return result

    # Web can never alone produce a confirmed claim, in any block (§6.2).
    non_web = [s for s in fully_validated if s.source_type is not SourceType.web]
    if len(fully_validated) >= INDEPENDENT_CORROBORATION_REQUIRED and not non_web:
        result.reasons.append("web-only corroboration cannot confirm")
        return result

    if len(fully_validated) >= INDEPENDENT_CORROBORATION_REQUIRED:
        result.state = VerificationState.confirmed
        result.reasons.append(f"{len(fully_validated)} independent supporting origins")
        return result

    if len(independent) > len(fully_validated):
        result.reasons.append("promotion frozen: validation was degraded for some sources")
        return result

    result.reasons.append("single independent source")
    return result


def apply(claim: Claim, result: VerificationResult) -> Claim:
    """Write a verification result back onto a claim."""
    claim.verification_state = result.state
    claim.is_stale = result.is_stale
    claim.corroboration_count = result.corroboration_count
    claim.contradiction_count = result.contradiction_count
    claim.confidence = result.confidence
    return claim
