"""Trust matrix and freshness policy — spec §6.2, §6.3."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from backend_M15_Company_Guider.models import BlockKind, SourceType, Stance
from backend_M15_Company_Guider.trust import (
    COMPANY_STATED_BLOCKS,
    is_authoritative_for,
    is_ingestible,
    is_stale,
    stance_for,
    trust_for,
    ttl_days_for,
)

NOW = datetime(2026, 8, 13, tzinfo=UTC)


def test_trust_matrix_matches_spec_table():
    """Every cell of the §6.2 table."""
    expected = {
        (SourceType.official, BlockKind.eligibility): 0.95,
        (SourceType.placement_archive, BlockKind.eligibility): 1.00,
        (SourceType.web, BlockKind.eligibility): 0.30,
        (SourceType.official, BlockKind.locations): 0.95,
        (SourceType.official, BlockKind.products): 0.95,
        (SourceType.official, BlockKind.tech_stack): 0.95,
        (SourceType.official, BlockKind.recent_work): 0.95,
        (SourceType.placement_archive, BlockKind.compensation): 1.00,
        (SourceType.official, BlockKind.compensation): 0.70,
        (SourceType.placement_archive, BlockKind.process): 0.95,
        (SourceType.official, BlockKind.process): 0.40,
        (SourceType.official, BlockKind.technical): 0.10,
        (SourceType.official, BlockKind.questions_tech): 0.10,
        (SourceType.official, BlockKind.questions_hr): 0.10,
        (SourceType.official, BlockKind.culture): 0.30,
        (SourceType.official, BlockKind.growth): 0.30,
    }
    for (source, block), value in expected.items():
        assert trust_for(source, block) == pytest.approx(value), f"{source} x {block}"


def test_student_trust_is_banded_by_age():
    """§6.2 bands student reports at <=12 months and 12-24 months."""
    recent = trust_for(
        SourceType.student_submission, BlockKind.process, NOW - timedelta(days=30), NOW
    )
    ageing = trust_for(
        SourceType.student_submission, BlockKind.process, NOW - timedelta(days=500), NOW
    )
    ancient = trust_for(
        SourceType.student_submission, BlockKind.process, NOW - timedelta(days=1200), NOW
    )
    assert recent == pytest.approx(0.90)
    assert ageing == pytest.approx(0.60)
    assert ancient < ageing


def test_official_is_authoritative_only_where_the_block_warrants_it():
    """This is what stops a careers page from confirming its own marketing."""
    assert is_authoritative_for(SourceType.official, BlockKind.eligibility)
    assert is_authoritative_for(SourceType.official, BlockKind.locations)
    assert is_authoritative_for(SourceType.official, BlockKind.products)

    assert not is_authoritative_for(SourceType.official, BlockKind.culture)
    assert not is_authoritative_for(SourceType.official, BlockKind.growth)
    assert not is_authoritative_for(SourceType.official, BlockKind.questions_hr)
    assert not is_authoritative_for(SourceType.official, BlockKind.questions_tech)
    assert not is_authoritative_for(SourceType.official, BlockKind.process)


def test_students_and_web_are_never_authoritative_alone():
    for block in BlockKind:
        assert not is_authoritative_for(SourceType.student_submission, block)
        assert not is_authoritative_for(SourceType.web, block)


def test_web_is_never_ingested_into_compensation():
    """§6.2 / §16.1 — compensation comes from cell archives and submissions only."""
    assert not is_ingestible(SourceType.web, BlockKind.compensation)
    assert is_ingestible(SourceType.placement_archive, BlockKind.compensation)
    assert is_ingestible(SourceType.student_submission, BlockKind.compensation)
    for block in BlockKind:
        if block is not BlockKind.compensation:
            assert is_ingestible(SourceType.web, block), block


def test_official_culture_and_growth_are_company_stated():
    """Trap 8: official material is authoritative about what the company SAYS."""
    assert COMPANY_STATED_BLOCKS == {BlockKind.culture, BlockKind.growth}
    for block in COMPANY_STATED_BLOCKS:
        assert stance_for(SourceType.official, block) is Stance.company_stated
        # A student describing culture is reporting experience, not PR.
        assert stance_for(SourceType.student_submission, block) is Stance.fact
    assert stance_for(SourceType.official, BlockKind.eligibility) is Stance.fact


def test_ttl_table_matches_spec():
    expected = {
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
    for block, ttl in expected.items():
        assert ttl_days_for(block) == ttl, block


def test_tips_never_go_stale():
    ancient = NOW - timedelta(days=5000)
    assert not is_stale(BlockKind.tips, ancient, NOW)


def test_staleness_uses_the_block_ttl():
    assert is_stale(BlockKind.recent_work, NOW - timedelta(days=15), NOW)
    assert not is_stale(BlockKind.recent_work, NOW - timedelta(days=13), NOW)
    assert is_stale(BlockKind.compensation, NOW - timedelta(days=31), NOW)
    assert not is_stale(BlockKind.compensation, NOW - timedelta(days=29), NOW)
