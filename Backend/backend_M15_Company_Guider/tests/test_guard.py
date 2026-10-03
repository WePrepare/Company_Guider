"""Who may ask — Platform_Core v0.11.0's guard on M15's router.

Until 2026-10-02 M15 checked nobody. A page asked `for_candidate=` anybody
showed that student's preparation gaps. A submission could be filed or deleted
in another student's name. And M15 asked M04 for a student's beliefs without
saying which student it was acting for. Each test asks one of those doors as
somebody who should not get through.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from datetime import date

import pytest
from ai_core.db import get_session
from ai_core.guard import identity_headers
from ai_core.testing import assert_refuses_strangers, assert_staff_only
from fastapi.testclient import TestClient
from sqlmodel import Session

from backend_M15_Company_Guider import router as router_module

from .test_api import _payload

STUDENT = uuid.uuid4()
STRANGER = uuid.uuid4()


@pytest.fixture(name="bare")
def bare_fixture(session: Session) -> Iterator[TestClient]:
    """No default identity — unlike the suite's `client`, which is staff."""
    from backend_M15_Company_Guider.app import app

    app.dependency_overrides[get_session] = lambda: session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_every_route_that_names_a_student_refuses_strangers(bare):
    """M15 names a student in the query as `for_candidate` and `ranked_for`
    as well as `candidate_id`. The shared check is told the same names the
    guard is, so a route added next month is covered by this test."""
    from backend_M15_Company_Guider.app import app

    checked = assert_refuses_strangers(bare, app, query=router_module.STUDENT_QUERY)
    assert ("GET", "/v1/companies/{company_id}/page") in checked
    assert ("GET", "/v1/companies/{company_id}/questions") in checked
    assert ("GET", "/v1/submissions/mine") in checked


def test_a_student_sees_their_own_page(bare, company):
    url = f"/v1/companies/{company.id}/page?for_candidate={STUDENT}"
    assert bare.get(url, headers=identity_headers(STUDENT)).status_code == 200
    assert bare.get(url, headers=identity_headers(STRANGER)).status_code == 403


def test_nobody_files_or_deletes_a_report_in_somebody_elses_name(bare, company):
    body = _payload(company.id, STUDENT).model_dump(mode="json")
    assert (
        bare.post("/v1/submissions", json=body, headers=identity_headers(STRANGER)).status_code
        == 403
    )
    created = bare.post("/v1/submissions", json=body, headers=identity_headers(STUDENT))
    assert created.status_code == 201
    sid = created.json()["id"]
    assert (
        bare.delete(f"/v1/submissions/{sid}", headers=identity_headers(STRANGER)).status_code == 403
    )
    assert (
        bare.delete(f"/v1/submissions/{sid}", headers=identity_headers(STUDENT)).status_code == 204
    )


def test_a_handoff_or_a_vote_for_somebody_else_is_refused(bare, company):
    for verb in ("prep-plan", "mock", "drill"):
        refused = bare.post(
            f"/v1/companies/{company.id}/{verb}",
            json={"for_candidate": str(STUDENT)},
            headers=identity_headers(STRANGER),
        )
        assert refused.status_code == 403, verb
    vote = bare.post(
        f"/v1/experiences/{uuid.uuid4()}/helpful",
        json={"candidate_id": str(STUDENT)},
        headers=identity_headers(STRANGER),
    )
    assert vote.status_code == 403


def test_m04_is_told_which_student_the_page_is_for(monkeypatch):
    """M04 answers its theta route only for the student named (its guard reads
    the query since v0.11.0). The service secret says M15 is asking; the
    forwarded headers say for whom."""
    import json

    sent = []

    class _Dep:
        base_url = "http://m04"

    class _Registry:
        def get(self, _module):
            return _Dep()

    class _Answer:
        def __init__(self):
            self.payload = json.dumps({"per_topic": {}}).encode()

        def read(self):
            return self.payload

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def urlopen(request, timeout=None):
        sent.append(request)
        return _Answer()

    monkeypatch.setattr(router_module, "dependency_registry", lambda: _Registry())
    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    router_module._fetch_candidate_mastery(STUDENT, ["recursion"])

    (request,) = sent
    headers = {k.lower(): v for k, v in request.header_items()}
    assert headers.get("x-candidate-id") == str(STUDENT)
    assert headers.get("x-role") == "student"
    # Platform_Core v0.12.0: always the platform secret. M04's service routes
    # are never open now, so a call without it is a 401 and the preparation
    # block silently disappears.
    from ai_core import service

    assert headers.get("x-service-secret") == service.secret()


# ── v0.12.0: the placement cell's routes ─────────────────────────────────────

OFFICER = {"X-Role": "placement_officer", "X-Candidate-Id": "cell-1"}


def test_the_placement_cells_routes_refuse_students(bare):
    """Found from the OpenAPI document. Until 2026-10-02 any student could
    rewrite a company's official sources, fire a crawl, read the cost log, or
    accept their own flagged submission; the frontend's staff flag hid the
    buttons and closed nothing."""
    from backend_M15_Company_Guider.app import app

    gated = assert_staff_only(bare, app, expect_at_least=10)
    assert ("GET", "/v1/submissions/queue") in gated
    assert ("PUT", "/v1/admin/companies/{company_id}/official") in gated
    assert ("POST", "/v1/admin/companies/{company_id}/official/fetch") in gated


def test_where_a_fact_came_from_stays_readable_by_students(bare, company):
    """Transparency is the student's view, not the cell's: reading the
    official sources and the fetch log is open; changing them is not."""
    me = identity_headers(STUDENT)
    assert bare.get(f"/v1/admin/companies/{company.id}/official", headers=me).status_code == 200
    assert bare.get("/v1/admin/fetch-log?domain=example.com", headers=me).status_code == 200


def test_an_officer_reads_a_company_page_that_names_no_student(bare, company):
    """The shell sends `for_candidate` only for a student. An officer is
    nobody's candidate, and naming one would refuse the whole page."""
    assert bare.get(f"/v1/companies/{company.id}/page", headers=OFFICER).status_code == 200


def test_an_anonymous_submission_is_reviewed_without_its_author(bare, session, company):
    """The model's own promise for `candidate_id` — "stored, but never
    rendered when anonymous" — which the queue broke by sending the row whole."""
    from backend_M15_Company_Guider.models import ExperienceSubmission

    hidden, named = uuid.uuid4(), uuid.uuid4()
    for author, anonymous in ((hidden, True), (named, False)):
        session.add(
            ExperienceSubmission(
                candidate_id=author,
                company_id=company.id,
                drive_date=date(2026, 8, 1),
                anonymous=anonymous,
                verification_flags=["implausible_round_count"],
            )
        )
    session.commit()

    queue = bare.get("/v1/submissions/queue", headers=OFFICER)
    assert queue.status_code == 200
    authors = {row["anonymous"]: row["candidate_id"] for row in queue.json()}
    assert authors[True] is None
    assert authors[False] == str(named)
    assert str(hidden) not in queue.text
