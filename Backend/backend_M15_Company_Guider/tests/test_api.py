"""End-to-end API and service round-trips — spec §7, §12 manual QA script.

The manual QA script in §12 is the spine of this file: submit an experience,
confirm it appears as `reported`, confirm it promotes to `confirmed` when a
second is added, delete one, confirm it demotes.
"""

from __future__ import annotations

import uuid
from datetime import date

import pytest

from backend_M15_Company_Guider import service
from backend_M15_Company_Guider.models import (
    BlockKind,
    Company,
    DataSufficiency,
    Difficulty,
    ExperienceRating,
    ExperienceSubmissionIn,
    Outcome,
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
                topics=["recursion", "strings"],
                remembered_questions=["Print a diamond pattern"],
                difficulty=Difficulty.medium,
            ),
            SubmittedRoundIn(index=2, kind=RoundKind.hr, duration_min=20, topics=["hr"]),
        ],
        outcome=Outcome.selected,
    )
    base.update(overrides)
    return ExperienceSubmissionIn(**base)


def _process_claim(page):
    return page.fact_blocks[BlockKind.process].claims[0]


# ─────────────────────────────────────────────────────────────
#  The §12 manual QA script, automated
# ─────────────────────────────────────────────────────────────


def test_one_submission_appears_as_reported(session, company):
    service.submit_experience(session, _payload(company.id, uuid.uuid4()))
    page = service.get_company_page(session, company.id)

    assert page.report_count == 1
    assert page.data_sufficiency is DataSufficiency.thin
    assert _process_claim(page).verification_state is VerificationState.reported
    assert _process_claim(page).corroboration_count == 1


def test_second_independent_report_promotes_to_confirmed(session, company):
    service.submit_experience(session, _payload(company.id, uuid.uuid4()))
    service.submit_experience(session, _payload(company.id, uuid.uuid4()))
    page = service.get_company_page(session, company.id)

    assert page.report_count == 2
    claim = _process_claim(page)
    assert claim.verification_state is VerificationState.confirmed
    assert claim.corroboration_count == 2


def test_same_student_twice_does_not_self_corroborate(session, company):
    """Two submissions from the same candidate are ONE source."""
    candidate = uuid.uuid4()
    service.submit_experience(session, _payload(company.id, candidate))
    service.submit_experience(session, _payload(company.id, candidate, drive_date=date(2026, 9, 5)))
    page = service.get_company_page(session, company.id)

    assert page.report_count == 2
    assert _process_claim(page).verification_state is VerificationState.reported


def test_deleting_a_submission_demotes_the_claim(session, company):
    """EC-15.13 — claims are re-verified without it and may drop back."""
    first, _ = service.submit_experience(session, _payload(company.id, uuid.uuid4()))
    service.submit_experience(session, _payload(company.id, uuid.uuid4()))
    assert _process_claim(
        service.get_company_page(session, company.id)
    ).verification_state is VerificationState.confirmed

    service.delete_submission(session, first.id)
    page = service.get_company_page(session, company.id)

    assert page.report_count == 1
    assert _process_claim(page).verification_state is VerificationState.reported


def test_deleting_removes_the_narrative_and_ratings_from_aggregates(session, company):
    first, _ = service.submit_experience(
        session,
        _payload(
            company.id,
            uuid.uuid4(),
            narrative="I over-prepared for the wrong thing.",
            ratings=ExperienceRating(overall=5),
        ),
    )
    service.submit_experience(
        session, _payload(company.id, uuid.uuid4(), ratings=ExperienceRating(overall=1))
    )

    before = service.get_company_page(session, company.id)
    assert [r for r in before.ratings if r.aspect == "overall"][0].mean == 3.0

    service.delete_submission(session, first.id)
    after = service.get_company_page(session, company.id)

    assert [r for r in after.ratings if r.aspect == "overall"][0].mean == 1.0
    assert [r for r in after.ratings if r.aspect == "overall"][0].count == 1
    narratives = [e.narrative for e in after.experiences]
    assert "I over-prepared for the wrong thing." not in narratives


def test_resubmitting_same_drive_updates_rather_than_inserts(session, company):
    candidate = uuid.uuid4()
    service.submit_experience(session, _payload(company.id, candidate, narrative="first"))
    service.submit_experience(session, _payload(company.id, candidate, narrative="corrected"))

    page = service.get_company_page(session, company.id)
    assert page.report_count == 1
    assert [e.narrative for e in page.experiences] == ["corrected"]


# ─────────────────────────────────────────────────────────────
#  Verbatim experiences, ratings, helpfulness
# ─────────────────────────────────────────────────────────────


def test_narrative_is_rendered_verbatim(session, company):
    text = "Technical round was almost entirely my project. Barely any DSA."
    service.submit_experience(session, _payload(company.id, uuid.uuid4(), narrative=text))
    page = service.get_company_page(session, company.id)
    assert page.experiences[0].narrative == text


def test_anonymous_submission_never_leaks_the_candidate(session, company):
    candidate = uuid.uuid4()
    service.submit_experience(
        session, _payload(company.id, candidate, anonymous=True, narrative="hello")
    )
    page = service.get_company_page(session, company.id)

    assert page.experiences[0].candidate_id is None
    assert str(candidate) not in page.model_dump_json()


def test_named_submission_exposes_the_candidate(session, company):
    candidate = uuid.uuid4()
    service.submit_experience(session, _payload(company.id, candidate, anonymous=False))
    page = service.get_company_page(session, company.id)
    assert page.experiences[0].candidate_id == candidate


def test_helpful_vote_is_idempotent_per_candidate(session, company):
    submission, _ = service.submit_experience(session, _payload(company.id, uuid.uuid4()))
    voter = uuid.uuid4()

    service.mark_helpful(session, submission.id, voter)
    service.mark_helpful(session, submission.id, voter)
    service.mark_helpful(session, submission.id, uuid.uuid4())

    page = service.get_company_page(session, company.id)
    assert page.experiences[0].helpful_count == 2


def test_experiences_are_ordered_by_helpfulness(session, company):
    service.submit_experience(session, _payload(company.id, uuid.uuid4(), narrative="A"))
    b, _ = service.submit_experience(session, _payload(company.id, uuid.uuid4(), narrative="B"))
    for _ in range(3):
        service.mark_helpful(session, b.id, uuid.uuid4())

    page = service.get_company_page(session, company.id)
    assert [e.narrative for e in page.experiences] == ["B", "A"]


def test_helpfulness_never_affects_the_promotion_rule(session, company):
    """§16.7 — a narrative can be helpful *because* it is an outlier."""
    submission, _ = service.submit_experience(session, _payload(company.id, uuid.uuid4()))
    for _ in range(50):
        service.mark_helpful(session, submission.id, uuid.uuid4())

    page = service.get_company_page(session, company.id)
    assert _process_claim(page).verification_state is VerificationState.reported


# ─────────────────────────────────────────────────────────────
#  Empty state and sufficiency
# ─────────────────────────────────────────────────────────────


def test_company_with_no_data_gets_the_honest_empty_state(session, company):
    page = service.get_company_page(session, company.id)
    assert page.data_sufficiency is DataSufficiency.none
    assert page.report_count == 0
    assert page.fact_blocks == {}
    assert page.experiences == []
    assert "don't have much" in page.start_here.headline


def test_preparation_is_suppressed_when_the_corpus_is_thin(session, company):
    """EC-15.2 — one report means no readiness estimate."""
    service.submit_experience(session, _payload(company.id, uuid.uuid4()))
    page = service.get_company_page(
        session, company.id, candidate_mastery={"recursion": 0.2, "strings": 0.9}
    )
    assert page.preparation is None


def test_preparation_appears_once_the_corpus_is_adequate(session, company):
    for _ in range(3):
        service.submit_experience(session, _payload(company.id, uuid.uuid4()))
    page = service.get_company_page(
        session, company.id, candidate_mastery={"recursion": 0.2, "strings": 0.9, "hr": 0.7}
    )
    assert page.preparation is not None
    assert page.preparation.weakest[0] == "recursion"
    # Capitalised for the headline; the link keeps the label as reported.
    assert "Recursion" in page.start_here.headline
    assert page.start_here.cta_target.endswith("topic=recursion")


def test_preparation_is_omitted_when_m4_is_unavailable(session, company):
    """§10 failure table — the company facts still render."""
    for _ in range(3):
        service.submit_experience(session, _payload(company.id, uuid.uuid4()))
    page = service.get_company_page(session, company.id, candidate_mastery=None)
    assert page.preparation is None
    assert page.fact_blocks


def test_an_empty_mastery_map_is_not_a_row_of_zeros(session, company):
    """M4 answered and has measured none of these topics.

    The regression this pins: M4 up with nothing to say is NOT the same as a
    student who scored zero. Defaulting the missing topics to 0.0 rendered a
    full set of bars at the bottom of the scale — a confident claim about a
    student nobody had asked a question, and the exact failure M4's own API
    returns nulls to prevent (Rule 2, AC-4.2 one hop downstream).
    """
    for _ in range(3):
        service.submit_experience(session, _payload(company.id, uuid.uuid4()))
    page = service.get_company_page(session, company.id, candidate_mastery={})
    assert page.preparation is None
    assert page.fact_blocks


def test_unmeasured_topics_are_absent_rather_than_zero(session, company):
    """A partial answer renders the part it measured, and only that part."""
    for _ in range(3):
        service.submit_experience(session, _payload(company.id, uuid.uuid4()))
    page = service.get_company_page(session, company.id, candidate_mastery={"recursion": 0.2})
    assert page.preparation is not None
    assert page.preparation.per_topic == {"recursion": 0.2}
    assert page.preparation.weakest == ["recursion"]


# ─────────────────────────────────────────────────────────────
#  HTTP surface
# ─────────────────────────────────────────────────────────────


def test_http_submit_and_read_page(client, company):
    payload = _payload(company.id, uuid.uuid4())
    response = client.post("/v1/submissions", json=payload.model_dump(mode="json"))
    assert response.status_code == 201
    assert response.json()["queued_for_review"] is False

    page = client.get(f"/v1/companies/{company.id}/page")
    assert page.status_code == 200
    body = page.json()
    assert body["report_count"] == 1
    assert body["data_sufficiency"] == "thin"


def test_http_flagged_submission_is_stored_and_queued(client, company):
    payload = _payload(company.id, uuid.uuid4(), narrative="The interviewer Ramesh was rude.")
    response = client.post("/v1/submissions", json=payload.model_dump(mode="json"))
    assert response.status_code == 201
    assert response.json()["queued_for_review"] is True

    queue = client.get("/v1/submissions/queue")
    assert len(queue.json()) == 1


def test_http_search_resolves_aliases(client, company):
    assert len(client.get("/v1/companies", params={"q": "Zoho Corp"}).json()) == 1
    assert len(client.get("/v1/companies", params={"q": "zoho"}).json()) == 1
    assert client.get("/v1/companies", params={"q": "Infosys"}).json() == []


def test_http_search_understands_initials(client, session):
    """"TCS" found nothing on the live site: the row says "Tata Consultancy Services" and has no alias."""
    session.add(Company(canonical_name="Tata Consultancy Services"))
    session.add(Company(canonical_name="Tata Technologies"))
    session.commit()

    def names(q: str) -> list[str]:
        return [c["canonical_name"] for c in client.get("/v1/companies", params={"q": q}).json()]

    assert names("TCS") == ["Tata Consultancy Services"]
    assert names("tc") == ["Tata Consultancy Services"]
    assert names("tcx") == []


def test_http_unknown_company_is_404(client):
    assert client.get(f"/v1/companies/{uuid.uuid4()}/page").status_code == 404


def test_http_submission_for_unknown_company_is_404(client):
    payload = _payload(uuid.uuid4(), uuid.uuid4())
    response = client.post("/v1/submissions", json=payload.model_dump(mode="json"))
    assert response.status_code == 404


def test_http_delete_submission(client, company):
    payload = _payload(company.id, uuid.uuid4())
    created = client.post("/v1/submissions", json=payload.model_dump(mode="json")).json()
    assert client.delete(f"/v1/submissions/{created['id']}").status_code == 204
    assert client.get(f"/v1/companies/{company.id}/page").json()["report_count"] == 0


def test_http_health(client):
    body = client.get("/health").json()
    assert body["status"] == "ok"
    assert body["module"] == "M15"


def test_http_status_reports_this_module_as_implemented(client):
    """A caller must be able to tell "not built yet" from "broken"."""
    body = client.get("/status").json()
    assert body["id"] == "M15"
    assert body["implemented"] is True
    assert body["spec"] == "plan_in_depth/M15_Company_Guider.md"
    assert body["reserved_port"] == 8115


@pytest.mark.parametrize("path", ["experiences", "ratings", "talking-points"])
def test_http_subresources_render(client, company, path):
    client.post(
        "/v1/submissions",
        json=_payload(company.id, uuid.uuid4(), ratings=ExperienceRating(overall=4)).model_dump(
            mode="json"
        ),
    )
    response = client.get(f"/v1/companies/{company.id}/{path}")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
