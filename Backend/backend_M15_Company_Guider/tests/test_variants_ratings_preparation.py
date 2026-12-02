"""Three of M15's requirements, tested for what they do (2026-12-02).

The 2026-08-28 audit found code and no test behind each of these:

FR-15.1   Company, DriveVariant and Drive are separate rows, and a variant's page
          shows its own facts and the company's — never another variant's.
FR-15.11  Preparation coverage: per-topic bars from M04's measured mastery, the
          weakest topics named, and no block at all when there is nothing honest
          to show.
FR-15.18  Likert ratings aggregated by arithmetic, never sentiment: means and
          counts over live reports, empty aspects absent, off-scale refused.

Claim reports, the fourth requirement that audit listed, are covered by
`test_corrections.py`.
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime

import pytest
from pydantic import ValidationError
from sqlmodel import Session, select

from backend_M15_Company_Guider import service
from backend_M15_Company_Guider.assembly import (
    PREPARATION_MIN_REPORTS,
    aggregate_ratings,
    build_preparation,
)
from backend_M15_Company_Guider.models import (
    BlockKind,
    Claim,
    Company,
    Drive,
    DriveVariant,
    ExperienceRating,
    ExperienceSubmission,
)

from .conftest import make_claim

# ── FR-15.1 · drive variants ─────────────────────────────────────────────


def _variant(session: Session, company: Company, name: str) -> DriveVariant:
    row = DriveVariant(company_id=company.id, name=name)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


def _claim(session: Session, company: Company, text: str, **fields) -> Claim:
    variant_id = fields.pop("drive_variant_id", None)
    claim = make_claim(company.id, text=text, **fields)
    claim.drive_variant_id = variant_id
    session.add(claim)
    session.commit()
    session.refresh(claim)
    return claim


def _texts(page) -> set[str]:
    return {claim.text for block in page.fact_blocks.values() for claim in block.claims}


def test_variants_and_drives_are_rows_of_their_own(client, session, company):
    digital = _variant(session, company, "Digital")
    _variant(session, company, "NQT")
    other = Company(canonical_name="Another Co")
    session.add(other)
    session.commit()
    _variant(session, other, "Graduate Trainee")

    names = {v["name"] for v in client.get(f"/v1/companies/{company.id}/variants").json()}
    assert names == {"Digital", "NQT"}  # another company's variants are its own

    # A drive is a variant on one campus in one season: two campuses, two rows.
    for campus in ("Chennai", "Coimbatore"):
        session.add(Drive(drive_variant_id=digital.id, campus=campus, season="2026"))
    session.commit()
    drives = session.exec(select(Drive).where(Drive.drive_variant_id == digital.id)).all()
    assert sorted(d.campus for d in drives) == ["Chennai", "Coimbatore"]


def test_a_variants_page_shows_its_facts_and_the_companys_never_another_variants(session, company):
    digital = _variant(session, company, "Digital")
    nqt = _variant(session, company, "NQT")
    _claim(session, company, "The process has four rounds.")  # company-wide
    _claim(session, company, "Digital offers 7 LPA.", drive_variant_id=digital.id)
    _claim(session, company, "NQT offers 3.6 LPA.", drive_variant_id=nqt.id)

    page = service.get_company_page(session, company.id, variant_id=digital.id)
    assert page is not None
    assert _texts(page) == {"The process has four rounds.", "Digital offers 7 LPA."}

    # No variant chosen: everything the company has, both roles included.
    everything = service.get_company_page(session, company.id)
    assert everything is not None
    assert len(_texts(everything)) == 3


# ── FR-15.18 · ratings ───────────────────────────────────────────────────


def _report(company: Company, *, deleted: bool = False, **ratings) -> ExperienceSubmission:
    return ExperienceSubmission(
        candidate_id=uuid.uuid4(),
        company_id=company.id,
        drive_date=date(2026, 8, 1),
        deleted_at=datetime.now(UTC) if deleted else None,
        **{f"rating_{aspect}": value for aspect, value in ratings.items()},
    )


def test_ratings_are_means_and_counts_of_live_reports(company):
    aggregates = aggregate_ratings(
        [
            _report(company, overall=4, mentorship=3),
            _report(company, overall=5),
            _report(company),  # rated nothing: counts for nothing
            _report(company, overall=1, deleted=True),  # withdrawn: gone
        ]
    )
    by_aspect = {a.aspect: a for a in aggregates}
    assert (by_aspect["overall"].mean, by_aspect["overall"].count) == (4.5, 2)
    assert (by_aspect["mentorship"].mean, by_aspect["mentorship"].count) == (3.0, 1)
    # An aspect nobody rated is absent, not a zero that reads as "terrible".
    assert "work_life" not in by_aspect and "interviewer_behaviour" not in by_aspect


def test_a_mean_is_rounded_to_two_places(company):
    [overall] = aggregate_ratings([_report(company, overall=v) for v in (4, 4, 5)])
    assert overall.mean == 4.33


def test_the_ratings_route_reads_the_stored_reports(client, session, company):
    for report in (
        _report(company, overall=2),
        _report(company, overall=4),
        _report(company, overall=5, deleted=True),
    ):
        session.add(report)
    session.commit()
    body = client.get(f"/v1/companies/{company.id}/ratings").json()
    assert body == [{"aspect": "overall", "mean": 3.0, "count": 2}]


@pytest.mark.parametrize("off_scale", [0, 6])
def test_a_rating_off_the_five_point_scale_is_refused(off_scale):
    with pytest.raises(ValidationError):
        ExperienceRating(overall=off_scale)
    assert ExperienceRating(overall=5).overall == 5


# ── FR-15.11 · preparation coverage ──────────────────────────────────────


def _topic(company: Company, topic: str, reports: int = 1) -> Claim:
    claim = make_claim(
        company.id, BlockKind.technical, f"Asked about {topic}.", structured={"topic": topic}
    )
    claim.corroboration_count = reports
    return claim


def test_no_block_without_mastery_or_without_enough_reports(company):
    claims = [_topic(company, "recursion")]
    assert build_preparation(claims, None, PREPARATION_MIN_REPORTS) is None  # M04 down
    thin = PREPARATION_MIN_REPORTS - 1
    assert build_preparation(claims, {"recursion": 0.4}, thin) is None  # corpus too thin


def test_an_unmeasured_topic_is_absent_never_a_zero(company):
    claims = [_topic(company, t) for t in ("recursion", "arrays", "graphs")]
    coverage = build_preparation(claims, {"recursion": 0.3, "arrays": 0.8}, PREPARATION_MIN_REPORTS)
    assert coverage is not None
    assert coverage.per_topic == {"recursion": 0.3, "arrays": 0.8}
    assert coverage.based_on_reports == PREPARATION_MIN_REPORTS


def test_no_block_when_m04_has_measured_none_of_these_topics(company):
    claims = [_topic(company, "recursion")]
    assert build_preparation(claims, {"sql": 0.5}, PREPARATION_MIN_REPORTS) is None


def test_the_weakest_come_first_frequency_breaks_ties_and_three_at_most(company):
    claims = [
        _topic(company, "arrays", reports=1),
        _topic(company, "graphs", reports=3),
        _topic(company, "dp", reports=1),
        _topic(company, "trees", reports=1),
        _topic(company, "sql", reports=1),
    ]
    mastery = {"arrays": 0.2, "graphs": 0.2, "dp": 0.1, "trees": 0.5, "sql": 0.9}
    coverage = build_preparation(claims, mastery, PREPARATION_MIN_REPORTS)
    assert coverage is not None
    # dp is lowest; arrays and graphs tie at 0.2, and graphs is asked three
    # times as often, so it is the one to name first.
    assert coverage.weakest == ["dp", "graphs", "arrays"]


def test_the_page_carries_the_block_once_it_has_mastery_and_reports(session, company):
    session.add(_topic(company, "recursion"))
    session.add(_topic(company, "arrays"))
    for _ in range(PREPARATION_MIN_REPORTS):
        session.add(_report(company))
    session.commit()

    page = service.get_company_page(
        session, company.id, candidate_mastery={"recursion": 0.25, "arrays": 0.7}
    )
    assert page is not None and page.preparation is not None
    assert page.preparation.weakest[0] == "recursion"
    assert page.preparation.based_on_reports == PREPARATION_MIN_REPORTS
