"""Verification state machine — spec §6.4."""

from __future__ import annotations

import uuid

from backend_M15_Company_Guider.models import BlockKind, SourceType, VerificationState
from backend_M15_Company_Guider.verification import (
    dedupe_by_origin,
    find_contradictions,
    verify,
)

from .conftest import days_ago, make_claim, make_source

COMPANY = uuid.uuid4()


def test_no_supporting_source_is_rejected_and_never_rendered(now):
    claim = make_claim(COMPANY, last_confirmed_at=now)
    # Official material that failed extraction validation supports nothing.
    source = make_source(claim, SourceType.official, extraction_validated=False)
    result = verify(claim, [source], now=now)
    assert result.state is VerificationState.rejected


def test_single_student_report_is_reported_not_confirmed(now):
    claim = make_claim(COMPANY, last_confirmed_at=now)
    source = make_source(claim, origin="candidate:a", retrieved_at=now)
    result = verify(claim, [source], now=now)
    assert result.state is VerificationState.reported
    assert result.corroboration_count == 1


def test_two_independent_students_promote_to_confirmed(now):
    claim = make_claim(COMPANY, last_confirmed_at=now)
    sources = [
        make_source(claim, origin="candidate:a", retrieved_at=now),
        make_source(claim, origin="candidate:b", retrieved_at=now),
    ]
    result = verify(claim, sources, now=now)
    assert result.state is VerificationState.confirmed
    assert result.corroboration_count == 2


def test_same_student_twice_is_one_source(now):
    """Independence: two submissions from the same student are ONE source."""
    claim = make_claim(COMPANY, last_confirmed_at=now)
    sources = [
        make_source(claim, origin="candidate:a", retrieved_at=days_ago(now, 5)),
        make_source(claim, origin="candidate:a", retrieved_at=now),
    ]
    result = verify(claim, sources, now=now)
    assert result.corroboration_count == 1
    assert result.state is VerificationState.reported


def test_official_alone_confirms_eligibility(now):
    claim = make_claim(
        COMPANY, BlockKind.eligibility, "60% throughout, no backlogs.", last_confirmed_at=now
    )
    source = make_source(claim, SourceType.official, extraction_validated=True, origin="url:x")
    result = verify(claim, [source], now=now)
    assert result.state is VerificationState.confirmed


def test_official_alone_cannot_confirm_culture_or_questions(now):
    """A careers page must not confirm its own marketing."""
    for block in (BlockKind.culture, BlockKind.growth, BlockKind.questions_hr):
        claim = make_claim(COMPANY, block, f"claim about {block.value}", last_confirmed_at=now)
        source = make_source(claim, SourceType.official, extraction_validated=True, origin="url:x")
        result = verify(claim, [source], now=now)
        assert result.state is VerificationState.reported, block


def test_web_alone_can_never_confirm(now):
    """§6.2 — web is the one source type that can never alone produce confirmed."""
    claim = make_claim(COMPANY, BlockKind.process, last_confirmed_at=now)
    sources = [
        make_source(claim, SourceType.web, extraction_validated=True, origin="url:a"),
        make_source(claim, SourceType.web, extraction_validated=True, origin="url:b"),
        make_source(claim, SourceType.web, extraction_validated=True, origin="url:c"),
    ]
    result = verify(claim, sources, now=now)
    assert result.state is VerificationState.reported
    assert "web-only" in " ".join(result.reasons)


def test_web_plus_one_student_can_confirm(now):
    claim = make_claim(COMPANY, BlockKind.process, last_confirmed_at=now)
    sources = [
        make_source(claim, SourceType.web, extraction_validated=True, origin="url:a"),
        make_source(claim, origin="candidate:a", retrieved_at=now),
    ]
    assert verify(claim, sources, now=now).state is VerificationState.confirmed


def test_contested_needs_two_independent_on_both_sides(now):
    claim = make_claim(COMPANY, BlockKind.process, last_confirmed_at=now)
    supporting = [
        make_source(claim, origin="candidate:a", retrieved_at=now),
        make_source(claim, origin="candidate:b", retrieved_at=now),
    ]
    against = [
        make_source(claim, origin="candidate:c", retrieved_at=now),
        make_source(claim, origin="candidate:d", retrieved_at=now),
    ]
    result = verify(claim, supporting, against, now=now)
    assert result.state is VerificationState.contested
    assert result.contradiction_count == 2

    # One dissenter is not a contest.
    result = verify(claim, supporting, against[:1], now=now)
    assert result.state is VerificationState.confirmed


def test_staleness_is_independent_of_verification_state(now):
    """A claim can be confirmed by many reports and still be stale."""
    claim = make_claim(
        COMPANY, BlockKind.recent_work, last_confirmed_at=days_ago(now, 400), ttl_days=14
    )
    sources = [
        make_source(claim, origin="candidate:a", retrieved_at=days_ago(now, 400)),
        make_source(claim, origin="candidate:b", retrieved_at=days_ago(now, 400)),
    ]
    result = verify(claim, sources, now=now)
    assert result.state is VerificationState.confirmed
    assert result.is_stale is True


def test_fresh_claim_is_not_stale(now):
    claim = make_claim(COMPANY, BlockKind.process, last_confirmed_at=days_ago(now, 5))
    source = make_source(claim, origin="candidate:a", retrieved_at=now)
    assert verify(claim, [source], now=now).is_stale is False


def test_confidence_is_computed_but_stays_internal(now):
    claim = make_claim(COMPANY, BlockKind.process, last_confirmed_at=now)
    source = make_source(claim, origin="candidate:a", retrieved_at=now)
    result = verify(claim, [source], now=now)
    assert 0.0 < result.confidence <= 1.0


def test_dedupe_by_origin_keeps_most_recent(now):
    claim = make_claim(COMPANY, last_confirmed_at=now)
    old = make_source(claim, origin="candidate:a", retrieved_at=days_ago(now, 10))
    new = make_source(claim, origin="candidate:a", retrieved_at=now)
    kept = dedupe_by_origin([old, new])
    assert len(kept) == 1
    assert kept[0].id == new.id


def test_official_pages_on_one_host_are_one_publisher(now):
    """Four pages on careers.acme.com are the same publisher repeating itself."""
    claim = make_claim(COMPANY, BlockKind.process, last_confirmed_at=now)
    sources = [
        make_source(
            claim,
            SourceType.official,
            extraction_validated=True,
            origin="",
            url=f"https://careers.acme.com/page{i}",
        )
        for i in range(4)
    ]
    assert len(dedupe_by_origin(sources)) == 1


def test_find_contradictions_on_structured_disagreement(now):
    a = make_claim(COMPANY, BlockKind.process, "four rounds", structured={"round_count": 4})
    b = make_claim(COMPANY, BlockKind.process, "three rounds", structured={"round_count": 3})
    c = make_claim(COMPANY, BlockKind.process, "also four", structured={"round_count": 4})
    assert find_contradictions(a, [b, c]) == [b]
    assert find_contradictions(a, [c]) == []


def test_additive_facts_are_never_contradictions(now):
    """"Round 1 covers recursion" and "...covers strings" are both true.

    Treating additive fields as rivals floods the page with false "reports
    disagree" banners, which teaches students to ignore the one signal that
    should stop them.
    """
    a = make_claim(
        COMPANY,
        BlockKind.technical,
        "R1 covers recursion",
        structured={"round_kind": "written_test", "topic": "recursion"},
    )
    b = make_claim(
        COMPANY,
        BlockKind.technical,
        "R1 covers strings",
        structured={"round_kind": "written_test", "topic": "strings"},
    )
    assert find_contradictions(a, [b]) == []

    q1 = make_claim(COMPANY, BlockKind.questions_hr, "Why us?", structured={"round_kind": "hr"})
    q2 = make_claim(COMPANY, BlockKind.questions_hr, "Relocate?", structured={"round_kind": "hr"})
    assert find_contradictions(q1, [q2]) == []


def test_compensation_spread_is_a_range_not_a_contest(now):
    """EC-15.8 — show the range with counts, never an average or a dispute."""
    a = make_claim(COMPANY, BlockKind.compensation, "6.5 LPA", structured={"package_lpa": 6.5})
    b = make_claim(COMPANY, BlockKind.compensation, "7.0 LPA", structured={"package_lpa": 7.0})
    assert find_contradictions(a, [b]) == []


def test_contradictions_are_scoped_to_the_same_drive(now):
    """A different campus/season is different evidence, not a disagreement."""
    a = make_claim(COMPANY, BlockKind.process, "four rounds", structured={"round_count": 4})
    b = make_claim(COMPANY, BlockKind.process, "three rounds", structured={"round_count": 3})
    a.drive_id = uuid.uuid4()
    b.drive_id = uuid.uuid4()
    assert find_contradictions(a, [b]) == []


def test_compensation_from_web_is_never_supporting(now):
    """Web x compensation is not ingestible, so it cannot support a claim."""
    claim = make_claim(COMPANY, BlockKind.compensation, "6.5 LPA", last_confirmed_at=now)
    source = make_source(claim, SourceType.web, extraction_validated=True, origin="url:a")
    assert verify(claim, [source], now=now).state is VerificationState.rejected


def test_state_machine_across_source_configurations(now):
    """Coverage sweep — §12 asks for the state machine across many configs."""
    cases = [
        ([], VerificationState.rejected),
        ([("student", "a")], VerificationState.reported),
        ([("student", "a"), ("student", "a")], VerificationState.reported),
        ([("student", "a"), ("student", "b")], VerificationState.confirmed),
        ([("student", "a"), ("student", "b"), ("student", "c")], VerificationState.confirmed),
        ([("web", "a")], VerificationState.reported),
        ([("web", "a"), ("web", "b")], VerificationState.reported),
        ([("web", "a"), ("student", "b")], VerificationState.confirmed),
        ([("archive", "a")], VerificationState.confirmed),
        ([("archive", "a"), ("student", "b")], VerificationState.confirmed),
    ]
    kinds = {
        "student": (SourceType.student_submission, None),
        "web": (SourceType.web, True),
        "archive": (SourceType.placement_archive, None),
        "official": (SourceType.official, True),
    }
    for config, expected in cases:
        claim = make_claim(COMPANY, BlockKind.process, last_confirmed_at=now)
        sources = []
        for kind, origin in config:
            source_type, validated = kinds[kind]
            sources.append(
                make_source(
                    claim,
                    source_type,
                    origin=f"{kind}:{origin}",
                    retrieved_at=now,
                    extraction_validated=validated,
                )
            )
        assert verify(claim, sources, now=now).state is expected, config
