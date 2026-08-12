"""M15 — Company Guider · source trust and freshness policy.

Spec: plan_in_depth/M15_Company_Guider.md §6.2 (trust) and §6.3 (TTLs)

The central idea: **trust is a function of `source_type x block`, not of
source alone.** A careers page is excellent evidence about office locations and
near-worthless evidence about interview difficulty. Collapsing that into one
per-source scalar is Trap 8 — it turns us into the company's PR channel.
"""

from __future__ import annotations

from datetime import UTC, datetime

from .models import BlockKind, SourceType, Stance

#: Trust bands for student submissions, by age of the report.
STUDENT_RECENT_MONTHS = 12
STUDENT_AGEING_MONTHS = 24

#: A source at or above this trust for a given block may promote a claim to
#: `confirmed` on its own (§6.4). Deliberately high: it admits official material
#: on eligibility/locations/products and the cell archive on process, and
#: excludes official material on culture, growth and questions — which is what
#: stops a careers page from confirming its own marketing.
AUTHORITATIVE_THRESHOLD = 0.90

#: (block) -> (official, placement_archive, student <=12mo, student 12-24mo, web)
#: `None` means the source is never ingested into that block at all.
_TRUST: dict[BlockKind, tuple[float, float, float, float, float | None]] = {
    BlockKind.eligibility: (0.95, 1.00, 0.55, 0.35, 0.30),
    BlockKind.locations: (0.95, 0.70, 0.45, 0.30, 0.40),
    BlockKind.products: (0.95, 0.50, 0.40, 0.25, 0.40),
    BlockKind.tech_stack: (0.95, 0.50, 0.40, 0.25, 0.40),
    BlockKind.recent_work: (0.95, 0.50, 0.40, 0.25, 0.40),
    # Web is NEVER ingested into compensation (§16.1).
    BlockKind.compensation: (0.70, 1.00, 0.85, 0.50, None),
    BlockKind.process: (0.40, 0.95, 0.90, 0.60, 0.30),
    BlockKind.technical: (0.10, 0.60, 0.90, 0.60, 0.25),
    BlockKind.questions_tech: (0.10, 0.70, 0.95, 0.65, 0.35),
    BlockKind.questions_hr: (0.10, 0.70, 0.95, 0.65, 0.35),
    BlockKind.tips: (0.00, 0.50, 0.90, 0.70, 0.20),
    # Official culture/growth claims are stored with stance=company_stated and
    # can never render as verified fact — see stance_for().
    BlockKind.culture: (0.30, 0.40, 0.85, 0.55, 0.20),
    BlockKind.growth: (0.30, 0.40, 0.80, 0.50, 0.20),
}

#: Blocks where official material describes what the company *claims* rather
#: than an externally checkable fact (§6.2 footnote, Trap 8).
COMPANY_STATED_BLOCKS = frozenset({BlockKind.culture, BlockKind.growth})

#: Per-block TTL in days. `None` means never goes stale (§6.3).
_TTL_DAYS: dict[BlockKind, int | None] = {
    BlockKind.compensation: 30,
    BlockKind.process: 90,
    BlockKind.recent_work: 14,
    BlockKind.products: 90,
    BlockKind.tech_stack: 90,
    BlockKind.locations: 180,
    BlockKind.technical: 60,
    BlockKind.questions_hr: 180,
    BlockKind.questions_tech: 120,
    BlockKind.eligibility: 30,
    BlockKind.culture: 180,
    BlockKind.growth: 180,
    BlockKind.tips: None,
}

#: Applied to student submissions older than STUDENT_AGEING_MONTHS. The spec's
#: §6.2 matrix stops at the 12-24 month band; this decay is an implementation
#: choice, not a spec value. Raise it in the spec if it ever matters.
_STALE_STUDENT_DECAY = 0.5


def _months_between(then: datetime, now: datetime) -> float:
    if then.tzinfo is None:
        then = then.replace(tzinfo=UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    return max((now - then).days, 0) / 30.4375


def is_ingestible(source_type: SourceType, block: BlockKind) -> bool:
    """False where a source type must never enter a block at all.

    Currently only web x compensation (§6.2, §16.1).
    """
    row = _TRUST.get(block)
    if row is None:
        return False
    if source_type is SourceType.web:
        return row[4] is not None
    return True


def trust_for(
    source_type: SourceType,
    block: BlockKind,
    retrieved_at: datetime | None = None,
    now: datetime | None = None,
) -> float:
    """Resolve trust for one source in one block, decayed by age.

    Age only affects student submissions — the §6.2 matrix bands them at
    <=12 months and 12-24 months. Official and archive material carries its own
    freshness signal through the TTL machinery instead (§6.3).
    """
    row = _TRUST.get(block)
    if row is None:
        return 0.0
    official, archive, student_recent, student_ageing, web = row

    if source_type is SourceType.official:
        return official
    if source_type is SourceType.placement_archive:
        return archive
    if source_type is SourceType.web:
        return web if web is not None else 0.0

    # student_submission — banded by age
    if retrieved_at is None:
        return student_recent
    months = _months_between(retrieved_at, now or datetime.now(UTC))
    if months <= STUDENT_RECENT_MONTHS:
        return student_recent
    if months <= STUDENT_AGEING_MONTHS:
        return student_ageing
    return round(student_ageing * _STALE_STUDENT_DECAY, 4)


def is_authoritative_for(source_type: SourceType, block: BlockKind) -> bool:
    """May this source type promote a claim in this block on its own? (§6.4)

    Only official material and the placement-cell archive are ever eligible,
    and then only where §6.2 gives them a high score for that specific block.
    """
    if source_type not in (SourceType.official, SourceType.placement_archive):
        return False
    return trust_for(source_type, block) >= AUTHORITATIVE_THRESHOLD


def stance_for(source_type: SourceType, block: BlockKind) -> Stance:
    """Official culture/growth material is `company_stated`, never `fact`.

    It is strong evidence about what the company *asserts* and weak evidence
    about reality, so it can never render as a verified fact — only as
    "Company says", beside "Students report" (§6.2b, Trap 8).
    """
    if source_type is SourceType.official and block in COMPANY_STATED_BLOCKS:
        return Stance.company_stated
    return Stance.fact


def ttl_days_for(block: BlockKind) -> int | None:
    """Per-block TTL. `None` means the block never goes stale (tips)."""
    return _TTL_DAYS.get(block, 90)


def is_stale(block: BlockKind, last_confirmed_at: datetime, now: datetime | None = None) -> bool:
    """Staleness is computed SEPARATELY from verification state (§6.4).

    A claim can be confirmed by eleven reports and still be stale.
    """
    ttl = ttl_days_for(block)
    if ttl is None:
        return False
    now = now or datetime.now(UTC)
    if last_confirmed_at.tzinfo is None:
        last_confirmed_at = last_confirmed_at.replace(tzinfo=UTC)
    return (now - last_confirmed_at).days > ttl
