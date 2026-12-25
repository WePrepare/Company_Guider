"""What a report is worth, who has read it, and taking all of it back (2026-12-25).

Each of these was found by checking what the pages say against what the module does.
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from ai_core.guard import identity_headers
from sqlmodel import select

from backend_M15_Company_Guider import service
from backend_M15_Company_Guider.assembly import build_start_here
from backend_M15_Company_Guider.ingest import pipeline
from backend_M15_Company_Guider.models import (
    BlockKind,
    Claim,
    ClaimReport,
    ClaimSource,
    Company,
    ExperienceHelpfulVote,
    ExperienceSubmission,
    ReportReason,
    RoundKind,
    SourceType,
    SubmittedRound,
    SubmittedRoundIn,
    Takedown,
    VerificationState,
)
from backend_M15_Company_Guider.submissions import screen_narrative

from .test_api import _payload
from .test_guard import bare_fixture  # noqa: F401 - the client with no identity

TODAY = datetime.now(UTC).date()
RECENT = TODAY - timedelta(days=5)


def _questions(session, company):
    page = service.get_company_page(session, company.id)
    block = page.fact_blocks.get(BlockKind.questions_tech)
    return block.claims if block else []


# ── a fact is as old as its drive ─────────────────────────────────────────


def test_an_old_drive_written_up_today_is_old_evidence(session, company):
    service.submit_experience(
        session, _payload(company.id, uuid.uuid4(), drive_date=TODAY - timedelta(days=800))
    )
    page = service.get_company_page(session, company.id)

    [question] = page.fact_blocks[BlockKind.questions_tech].claims
    assert question.is_stale
    assert question.age_days >= 799
    assert page.ranked_questions[0].reason != "reported this season"
    assert page.experiences[0].drive_date == TODAY - timedelta(days=800)


def test_a_recent_drive_is_current(session, company):
    service.submit_experience(session, _payload(company.id, uuid.uuid4(), drive_date=RECENT))
    assert not _questions(session, company)[0].is_stale


def test_a_fact_goes_out_of_date_with_nobody_touching_it(session, company):
    """Staleness was written when a company was re-verified, so a company nobody
    reported on again stayed current for ever."""
    service.submit_experience(session, _payload(company.id, uuid.uuid4(), drive_date=RECENT))
    later = datetime.now(UTC) + timedelta(days=365)
    page = service.get_company_page(session, company.id, now=later)
    assert page.fact_blocks[BlockKind.questions_tech].claims[0].is_stale
    assert page.ranked_questions[0].is_stale


# ── a flagged report waits for a person ───────────────────────────────────


def test_a_flagged_report_is_not_on_the_page_until_it_is_read(client, session, company):
    named = _payload(
        company.id, uuid.uuid4(), drive_date=RECENT, narrative="HR Priya was rude to me."
    )
    submission, flags = service.submit_experience(session, named)
    assert flags == ["possible_personal_name"]

    page = service.get_company_page(session, company.id)
    assert page.experiences == [] and page.report_count == 0
    assert _questions(session, company) == []
    listed = client.get("/v1/companies").json()
    assert [c["report_count"] for c in listed if c["id"] == str(company.id)] == [0]

    service.review_submission(session, submission.id, accepted=True)
    page = service.get_company_page(session, company.id)
    assert page.report_count == 1 and page.experiences[0].narrative
    assert len(_questions(session, company)) == 1
    listed = client.get("/v1/companies").json()
    assert [c["report_count"] for c in listed if c["id"] == str(company.id)] == [1]


@pytest.mark.parametrize(
    ("text", "named"),
    [
        ("HR Priya was rude", True),
        ("The Interviewer Ramesh kept smiling", True),
        ("Mr. Sharma asked about my project", True),
        ("The HR Round was short", False),
        ("The interviewer asked about Redis", False),
        ("The manager was kind", False),
    ],
)
def test_who_counts_as_named(text, named):
    assert ("possible_personal_name" in screen_narrative(text)) is named


def test_a_name_in_a_remembered_question_is_caught(session, company):
    rounds = [
        SubmittedRoundIn(
            index=1, kind=RoundKind.hr, remembered_questions=["Interviewer Ramesh asked: why us?"]
        )
    ]
    _, flags = service.submit_experience(
        session, _payload(company.id, uuid.uuid4(), drive_date=RECENT, rounds=rounds)
    )
    assert "possible_personal_name" in flags


def test_a_decision_on_an_anonymous_report_does_not_name_its_author(client, session, company):
    author = uuid.uuid4()
    submission, _ = service.submit_experience(
        session, _payload(company.id, author, drive_date=RECENT, narrative="Mr. Rao shouted.")
    )
    answer = client.post(f"/v1/submissions/{submission.id}/review", json={"accepted": True})
    assert answer.status_code == 200
    assert str(author) not in answer.text


# ── a correction stays corrected ──────────────────────────────────────────


def test_an_upheld_correction_survives_the_next_report(session, company):
    for _ in range(2):
        service.submit_experience(session, _payload(company.id, uuid.uuid4(), drive_date=RECENT))
    claim = session.exec(select(Claim).where(Claim.block == BlockKind.questions_tech)).one()
    assert claim.verification_state is VerificationState.confirmed
    report = service.report_claim(session, claim.id, reason=ReportReason.never_happened)
    service.resolve_claim_report(session, report.id, upheld=True, resolution="agreed")

    service.submit_experience(session, _payload(company.id, uuid.uuid4(), drive_date=RECENT))
    session.refresh(claim)
    assert claim.verification_state is VerificationState.contested
    assert claim.contradiction_count == 1

    service.reverify_company(session, company.id)
    session.refresh(claim)
    assert claim.contradiction_count == 1, "counted once, however often it is re-verified"


# ── one question typed two ways ───────────────────────────────────────────


def test_one_question_typed_two_ways_is_two_reports_of_one(session, company):
    for asked in ("Reverse a linked list", "reverse a  linked list."):
        rounds = [SubmittedRoundIn(index=1, kind=RoundKind.technical, remembered_questions=[asked])]
        service.submit_experience(
            session, _payload(company.id, uuid.uuid4(), drive_date=RECENT, rounds=rounds)
        )
    [question] = _questions(session, company)
    assert question.text == "Reverse a linked list"
    assert question.corroboration_count == 2


def test_correcting_a_report_keeps_the_votes_it_was_given(session, company):
    author = uuid.uuid4()
    first, _ = service.submit_experience(
        session, _payload(company.id, author, drive_date=RECENT, narrative="first")
    )
    first_id = first.id
    service.mark_helpful(session, first_id, uuid.uuid4())
    second, _ = service.submit_experience(
        session, _payload(company.id, author, drive_date=RECENT, narrative="corrected")
    )
    assert second.id == first_id and second.helpful_count == 1
    rounds = session.exec(select(SubmittedRound)).all()
    assert len(rounds) == 2 and {r.submission_id for r in rounds} == {first_id}


# ── the list, the button and the removal request ──────────────────────────


def test_the_most_reported_company_is_listed_first(client, session, company):
    session.add(Company(canonical_name="AAA Corp"))
    session.commit()
    assert client.get("/v1/companies").json()[0]["canonical_name"] == "AAA Corp"
    service.submit_experience(session, _payload(company.id, uuid.uuid4(), drive_date=RECENT))
    assert client.get("/v1/companies").json()[0]["id"] == str(company.id)


def test_practise_this_format_leads_to_the_drives(company):
    """`/mock?company=` alone is a general interview: a mock is planned from a drive."""
    start = build_start_here(company, None, {BlockKind.process: None})
    assert start.cta_target == f"/companies/{company.id}/prep"


def test_a_removal_request_takes_only_that_companys_pages(session, company):
    def page_of(url):
        claim = Claim(company_id=company.id, block=BlockKind.products, text=url)
        session.add(claim)
        session.add(
            ClaimSource(
                claim_id=claim.id,
                source_type=SourceType.official,
                url=url,
                extraction_validated=True,
            )
        )

    for url in ("https://ey.com/a", "https://careers.ey.com/b", "https://money.com/ey.com"):
        page_of(url)
    row = Takedown(domain="ey.com", requester="legal")
    session.add(row)
    session.commit()
    assert pipeline.purge_takedown(session, row.id) == 2
    assert [s.url for s in session.exec(select(ClaimSource))] == ["https://money.com/ey.com"]


# ── "delete my data" ──────────────────────────────────────────────────────


def test_only_the_student_or_an_admin_may_erase(bare, company):
    student = uuid.uuid4()
    url = f"/v1/submissions/candidate/{student}"
    assert bare.delete(url).status_code in (401, 403)
    assert bare.delete(url, headers=identity_headers(uuid.uuid4())).status_code == 403
    answer = bare.delete(url, headers=identity_headers(student))
    assert answer.status_code == 200
    assert answer.json() == {"erased": str(student), "removed": 0}


def test_erasing_removes_the_student_and_leaves_everyone_else(session, company):
    me, other = uuid.uuid4(), uuid.uuid4()
    own = [SubmittedRoundIn(index=1, kind=RoundKind.technical, remembered_questions=["Only me?"])]
    mine, _ = service.submit_experience(
        session, _payload(company.id, me, drive_date=RECENT, rounds=own, narrative="my words")
    )
    withdrawn, _ = service.submit_experience(
        session, _payload(company.id, me, drive_date=RECENT - timedelta(days=1), narrative="old")
    )
    service.delete_submission(session, withdrawn.id)
    theirs, _ = service.submit_experience(
        session, _payload(company.id, other, drive_date=RECENT, narrative="their words")
    )
    service.mark_helpful(session, mine.id, other)
    service.mark_helpful(session, theirs.id, me)
    theirs_claim = session.exec(select(Claim).where(Claim.text == "Print a diamond pattern")).one()
    open_report = service.report_claim(
        session, theirs_claim.id, reason=ReportReason.other, note="my note", candidate_id=me
    )
    decided = service.report_claim(
        session, theirs_claim.id, reason=ReportReason.other, note="my note", candidate_id=me
    )
    service.resolve_claim_report(session, decided.id, upheld=True, resolution="agreed")
    open_id, decided_id = open_report.id, decided.id

    assert service.erase_candidate(session, me) == 5
    session.expire_all()

    assert [s.candidate_id for s in session.exec(select(ExperienceSubmission))] == [other]
    assert session.exec(select(ExperienceSubmission)).one().helpful_count == 0
    assert session.exec(select(ExperienceHelpfulVote)).all() == []
    assert session.exec(select(Claim).where(Claim.text == "Only me?")).all() == []
    assert not [s for s in session.exec(select(ClaimSource)) if s.origin_key == f"candidate:{me}"]
    assert session.get(ClaimReport, open_id) is None
    kept = session.get(ClaimReport, decided_id)
    assert kept.candidate_id is None and kept.note == "" and kept.upheld is True
    # The other student's question still stands, still contested by the decision.
    claim = session.exec(select(Claim).where(Claim.text == "Print a diamond pattern")).one()
    assert claim.corroboration_count == 1
    assert claim.verification_state is VerificationState.contested

    assert service.erase_candidate(session, me) == 0


def test_erasing_takes_the_talking_point_built_on_their_question(session, company):
    from backend_M15_Company_Guider.models import TalkingPoint

    me = uuid.uuid4()
    service.submit_experience(session, _payload(company.id, me, drive_date=date.today()))
    claim = session.exec(select(Claim).where(Claim.block == BlockKind.questions_tech)).one()
    session.add(
        TalkingPoint(
            company_id=company.id,
            prompt=claim.text,
            prompt_claim_id=claim.id,
            suggested_angle="Say it plainly.",
            grounding_claim_ids=[str(claim.id)],
        )
    )
    session.commit()
    service.erase_candidate(session, me)
    assert session.exec(select(TalkingPoint)).all() == []
    assert session.exec(select(Claim)).all() == []
