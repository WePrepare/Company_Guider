"""The correction path, the review queue and the handoffs.

Spec: §7 (API surface), FR-15.12 (one-click actions), FR-15.14 ("something
wrong?" with review).

The rule these share is §17.9's: the fix for a wrong fact is more evidence,
never fewer facts. A report queues a human, a review that rejects withdraws
the evidence rather than editing the claim, and a handoff configures another
module rather than pretending to be it.
"""

from __future__ import annotations

import uuid
from datetime import date

import pytest

from backend_M15_Company_Guider import service
from backend_M15_Company_Guider.models import (
    BlockKind,
    Difficulty,
    ExperienceSubmissionIn,
    Outcome,
    ReportReason,
    RoundKind,
    SubmittedRoundIn,
    VerificationState,
)

DRIVE_DATE = date(2026, 8, 1)


def _payload(company_id: uuid.UUID, candidate: uuid.UUID, **overrides):
    base = dict(
        candidate_id=candidate,
        company_id=company_id,
        drive_date=DRIVE_DATE,
        campus="Coimbatore",
        rounds=[
            SubmittedRoundIn(
                index=1,
                kind=RoundKind.written_test,
                duration_min=180,
                topics=["recursion"],
                remembered_questions=["Print a diamond pattern"],
                difficulty=Difficulty.medium,
            ),
            SubmittedRoundIn(index=2, kind=RoundKind.hr, duration_min=20, topics=["hr"]),
        ],
        outcome=Outcome.selected,
    )
    base.update(overrides)
    return ExperienceSubmissionIn(**base)


@pytest.fixture(name="corpus")
def corpus_fixture(session, company):
    for _ in range(3):
        service.submit_experience(session, _payload(company.id, uuid.uuid4()))
    return company


# ── claims ────────────────────────────────────────────────────────────────


def test_claims_are_listable_and_filterable(session, corpus):
    every = service.claims_for_company(session, corpus.id)
    assert every

    process = service.claims_for_company(session, corpus.id, block=BlockKind.process)
    assert process
    assert {c.block for c in process} == {BlockKind.process}


def test_rejected_claims_are_hidden_unless_asked_for_by_name(session, corpus):
    claim = service.claims_for_company(session, corpus.id)[0]
    claim.verification_state = VerificationState.rejected
    session.add(claim)
    session.commit()

    assert claim.id not in {c.id for c in service.claims_for_company(session, corpus.id)}
    asked = service.claims_for_company(
        session, corpus.id, state=VerificationState.rejected
    )
    assert claim.id in {c.id for c in asked}


# ── the correction path (FR-15.14) ────────────────────────────────────────


def test_a_report_does_not_move_the_claim_on_its_own(session, corpus):
    """One account against the eight a claim rests on is evidence about that
    student's round, not about the company. A single report demoting a
    corroborated fact would hand any reader an edit button on everyone
    else's page."""
    claim = service.claims_for_company(session, corpus.id)[0]
    before = claim.verification_state

    report = service.report_claim(
        session, claim.id, reason=ReportReason.never_happened, note="not in my drive"
    )

    assert report is not None
    session.refresh(claim)
    assert claim.verification_state == before
    assert claim.contradiction_count == 0


def test_a_report_queues_a_human(session, corpus):
    """A correction path with no queue behind it is a suggestion box, and
    students work out which one they are using."""
    claim = service.claims_for_company(session, corpus.id)[0]
    service.report_claim(session, claim.id, reason=ReportReason.outdated)

    queue = service.claim_report_queue(session)
    assert len(queue) == 1
    assert queue[0].claim_id == claim.id
    assert queue[0].reviewed_at is None


def test_reporting_an_unknown_claim_is_not_an_error_shaped_success(session):
    assert service.report_claim(session, uuid.uuid4(), reason=ReportReason.other) is None


def test_an_upheld_report_contests_the_claim_rather_than_deleting_it(session, corpus):
    """§6.4 shows both accounts side by side. Deleting would destroy the audit
    trail; removal is the takedown path and a different decision."""
    claim = service.claims_for_company(session, corpus.id)[0]
    report = service.report_claim(session, claim.id, reason=ReportReason.wrong_detail)

    resolved = service.resolve_claim_report(
        session, report.id, upheld=True, resolution="two students confirmed the correction"
    )

    session.refresh(claim)
    assert resolved.upheld is True
    assert claim.verification_state is VerificationState.contested
    assert claim.contradiction_count == 1


def test_a_rejected_report_leaves_the_claim_untouched(session, corpus):
    claim = service.claims_for_company(session, corpus.id)[0]
    before = claim.verification_state
    report = service.report_claim(session, claim.id, reason=ReportReason.other)

    service.resolve_claim_report(
        session, report.id, upheld=False, resolution="six reports say otherwise"
    )

    session.refresh(claim)
    assert claim.verification_state == before
    assert claim.contradiction_count == 0
    assert service.claim_report_queue(session) == []


def test_a_report_can_be_filed_anonymously(session, corpus):
    """Requiring identity would suppress exactly the reports worth having."""
    claim = service.claims_for_company(session, corpus.id)[0]
    report = service.report_claim(session, claim.id, reason=ReportReason.outdated)
    assert report.candidate_id is None


# ── the review queue (§6.7) ───────────────────────────────────────────────


def test_my_submissions_excludes_what_i_deleted(session, company):
    candidate = uuid.uuid4()
    submission, _ = service.submit_experience(session, _payload(company.id, candidate))
    assert len(service.submissions_for_candidate(session, candidate)) == 1

    service.delete_submission(session, submission.id)
    assert service.submissions_for_candidate(session, candidate) == []


def test_rejecting_a_submission_withdraws_its_evidence(session, company):
    """A submission that failed review must stop propping up a corroboration
    count it should never have contributed to."""
    for _ in range(2):
        service.submit_experience(session, _payload(company.id, uuid.uuid4()))
    bad, _ = service.submit_experience(session, _payload(company.id, uuid.uuid4()))

    before = len(service.claims_for_company(session, company.id))
    service.review_submission(session, bad.id, accepted=False, note="fabricated")

    session.refresh(bad)
    assert bad.deleted_at is not None
    assert len(service.claims_for_company(session, company.id)) <= before


def test_accepting_a_submission_clears_it_from_the_queue(session, company):
    submission, _ = service.submit_experience(session, _payload(company.id, uuid.uuid4()))
    reviewed = service.review_submission(session, submission.id, accepted=True)

    assert reviewed is not None
    assert reviewed.verification_reviewed_by_human is True
    assert submission.id not in {s.id for s in service.review_queue(session)}


# ── FR-15.10, through the path that actually builds the claims ────────────


def test_a_submitted_question_carries_its_rounds_topic(session, company):
    """The bug this pins lived in claim CONSTRUCTION, not in the ranking.

    `rank_questions` was correct and well tested; the question claims reaching
    it carried only `round_kind`, so every topic lookup returned None, every
    gap was 0, and the ranking produced one order for every student on the
    platform while looking fully wired. Tests that build claims by hand cannot
    catch that — this one goes through `submit_experience`.
    """
    service.submit_experience(session, _payload(company.id, uuid.uuid4()))

    questions = service.claims_for_company(session, company.id, block=BlockKind.questions_tech)
    assert questions
    assert all(q.structured and q.structured.get("topics") for q in questions)
    assert "recursion" in questions[0].structured["topics"]


def test_two_students_with_different_gaps_get_different_orders(session, company):
    """FR-15.10's whole point. If the order cannot differ, the feature is
    decoration."""
    rounds = [
        SubmittedRoundIn(
            index=1,
            kind=RoundKind.technical,
            duration_min=45,
            topics=["recursion"],
            remembered_questions=["Reverse a linked list"],
            difficulty=Difficulty.medium,
        ),
        SubmittedRoundIn(
            index=2,
            kind=RoundKind.hr,
            duration_min=20,
            topics=["hr"],
            remembered_questions=["Why this company?"],
        ),
    ]
    for _ in range(3):
        service.submit_experience(
            session, _payload(company.id, uuid.uuid4(), rounds=rounds)
        )

    weak_on_recursion = service.get_company_page(
        session, company.id, candidate_mastery={"recursion": 0.05, "hr": 0.95}
    )
    weak_on_hr = service.get_company_page(
        session, company.id, candidate_mastery={"recursion": 0.95, "hr": 0.05}
    )

    assert [q.claim_id for q in weak_on_recursion.ranked_questions] != [
        q.claim_id for q in weak_on_hr.ranked_questions
    ]
    assert any(q.matches_gap for q in weak_on_recursion.ranked_questions)


# ── handoffs (FR-15.12) ───────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("kind", "module"), [("prep_plan", "M16"), ("mock", "M06"), ("drill", "M05")]
)
def test_a_handoff_names_the_module_that_would_run_it(session, corpus, kind, module):
    """M15 hands over; it does not dispatch. The receiving module is named
    whether or not it is running, so a student gets the config and a sentence
    rather than a button that looked live and did nothing (§17.11)."""
    config = service.build_handoff(session, corpus.id, kind=kind)

    assert config is not None
    assert config["module"] == module
    assert config["company"] == corpus.canonical_name


def test_a_handoff_carries_the_reported_round_format(session, corpus):
    """A mock configured from invented rounds is worse practice than no mock,
    and the student has no way to tell which one they got."""
    config = service.build_handoff(session, corpus.id, kind="mock")

    assert config["based_on_reports"] == 3
    assert all("corroboration_count" in r for r in config["rounds"])


def test_a_plan_carries_the_days_it_was_asked_for(session, corpus):
    config = service.build_handoff(session, corpus.id, kind="prep_plan", days=3)
    assert config["days"] == 3


def test_a_handoff_omits_what_the_corpus_cannot_say(session, corpus):
    """Absent, not defaulted — the same rule the preparation block follows."""
    config = service.build_handoff(session, corpus.id, kind="mock")
    assert "weakest_topics" not in config


def test_a_handoff_for_an_unknown_company_is_none(session):
    assert service.build_handoff(session, uuid.uuid4(), kind="mock") is None


# ── the HTTP surface (§7) ─────────────────────────────────────────────────


def test_http_the_correction_path_round_trips(client, company):
    for _ in range(3):
        service_payload = _payload(company.id, uuid.uuid4()).model_dump(mode="json")
        client.post("/v1/submissions", json=service_payload)

    claims = client.get(f"/v1/companies/{company.id}/claims").json()
    assert claims

    filed = client.post(
        f"/v1/claims/{claims[0]['id']}/report",
        json={"reason": "outdated", "note": "process changed this season"},
    )
    assert filed.status_code == 201

    queue = client.get("/v1/admin/claim-reports").json()
    assert len(queue) == 1

    resolved = client.post(
        f"/v1/admin/claim-reports/{queue[0]['id']}/resolve",
        json={"upheld": True, "resolution": "corrected", "reviewed_by": "cell"},
    )
    assert resolved.status_code == 200
    assert resolved.json()["upheld"] is True
    assert client.get("/v1/admin/claim-reports").json() == []


def test_http_reporting_an_unknown_claim_is_a_404(client):
    response = client.post(f"/v1/claims/{uuid.uuid4()}/report", json={"reason": "other"})
    assert response.status_code == 404


def test_http_a_handoff_says_the_target_is_not_running(client, company):
    """M06 is not in this repo, and the honest answer names it rather than
    offering a button that does nothing (§17.11, Rule 1)."""
    for _ in range(3):
        payload = _payload(company.id, uuid.uuid4()).model_dump(mode="json")
        client.post("/v1/submissions", json=payload)

    body = client.post(f"/v1/companies/{company.id}/mock", json={}).json()

    assert body["target_module"] == "M06"
    assert body["target_available"] is False
    assert "M06" in body["note"]
    assert body["handoff"]["rounds"]


def test_http_preparation_is_null_without_m04(client, company):
    """Three different reasons for the same honest answer, and `GET /page`
    carries the one that applies in `degraded`."""
    for _ in range(3):
        payload = _payload(company.id, uuid.uuid4()).model_dump(mode="json")
        client.post("/v1/submissions", json=payload)

    response = client.get(
        f"/v1/companies/{company.id}/preparation", params={"for_candidate": str(uuid.uuid4())}
    )
    assert response.status_code == 200
    assert response.json() is None


def test_http_refresh_reassembles_the_page(client, company):
    for _ in range(2):
        payload = _payload(company.id, uuid.uuid4()).model_dump(mode="json")
        client.post("/v1/submissions", json=payload)

    response = client.post(f"/v1/companies/{company.id}/page/refresh")
    assert response.status_code == 200
    assert response.json()["report_count"] == 2

    assert client.post(f"/v1/companies/{uuid.uuid4()}/page/refresh").status_code == 404


def test_http_my_submissions_are_mine_only(client, company):
    mine, theirs = uuid.uuid4(), uuid.uuid4()
    client.post("/v1/submissions", json=_payload(company.id, mine).model_dump(mode="json"))
    client.post("/v1/submissions", json=_payload(company.id, theirs).model_dump(mode="json"))

    body = client.get("/v1/submissions/mine", params={"candidate_id": str(mine)}).json()
    assert len(body) == 1
    assert body[0]["candidate_id"] == str(mine)
