"""Graceful degradation when an upstream module is missing.

The contract, which is Rule 2 applied to services rather than to students:

    A missing dependency narrows the SCOPE of what we show, never the quality,
    and never silently.

So these tests assert three things together: the page still renders, the
feature that needed the upstream is off, and the page SAYS which module it
needed. Any one of those alone is not enough — a page that degrades quietly is
the failure mode this module exists to prevent.
"""

from __future__ import annotations

import uuid
from datetime import date

from ai_core.dependencies import Dependency, DependencyRegistry

from backend_M15_Company_Guider import service
from backend_M15_Company_Guider.models import (
    BlockKind,
    Difficulty,
    ExperienceSubmissionIn,
    Outcome,
    RoundKind,
    SubmittedRoundIn,
)

DEAD = "http://127.0.0.1:1"  # nothing listens here


def _payload(company_id: uuid.UUID, candidate: uuid.UUID) -> ExperienceSubmissionIn:
    return ExperienceSubmissionIn(
        candidate_id=candidate,
        company_id=company_id,
        drive_date=date(2026, 8, 1),
        campus="Coimbatore",
        rounds=[
            SubmittedRoundIn(
                index=1,
                kind=RoundKind.written_test,
                duration_min=180,
                topics=["recursion", "strings"],
                difficulty=Difficulty.medium,
            ),
            SubmittedRoundIn(index=2, kind=RoundKind.hr, duration_min=20, topics=["hr"]),
        ],
        outcome=Outcome.selected,
    )


def _registry(base_url: str = DEAD, *, required: bool = False) -> DependencyRegistry:
    return DependencyRegistry(
        dependencies=[
            Dependency(
                module_id="M04",
                name="Skill Graph & MNEMOS Memory",
                reason="candidate theta per topic",
                on_missing=(
                    "Your preparation — needs M04 Skill Graph to compare you "
                    "against this drive's bar."
                ),
                base_url=base_url,
                required=required,
            )
        ],
        timeout_seconds=0.3,
    )


def _seed(session, company, n: int = 3) -> None:
    for _ in range(n):
        service.submit_experience(session, _payload(company.id, uuid.uuid4()))


def test_page_still_renders_when_an_upstream_is_down(session, company):
    _seed(session, company)
    page = service.get_company_page(session, company.id, deps=_registry())

    # The company's own facts are untouched — they never needed M04.
    assert page is not None
    assert page.report_count == 3
    assert page.fact_blocks[BlockKind.process].claims
    assert page.experiences


def test_missing_upstream_is_announced_not_silent(session, company):
    _seed(session, company)
    page = service.get_company_page(session, company.id, deps=_registry())

    assert len(page.degraded) == 1
    degraded = page.degraded[0]
    assert degraded.needs_module == "M04"
    assert degraded.feature == "Your preparation"
    assert "M04" in degraded.explanation
    # The explanation must be a sentence a student can act on, not a code.
    assert len(degraded.explanation) > 30


def test_preparation_is_omitted_when_m04_is_down(session, company):
    """Omitted, not faked. We never invent a stand-in for real evidence."""
    _seed(session, company)
    page = service.get_company_page(session, company.id, candidate_theta=None, deps=_registry())
    assert page.preparation is None
    assert page.degraded


def test_nothing_is_degraded_when_no_registry_is_supplied(session, company):
    """A module with no declared upstreams must not claim to be degraded."""
    _seed(session, company)
    page = service.get_company_page(session, company.id)
    assert page.degraded == []


def test_optional_upstream_down_is_not_a_module_failure():
    """Marking a dependency required turns someone else's outage into yours."""
    reg = _registry()
    assert reg.missing_required() == []
    assert reg.degraded() != []


def test_http_page_carries_degraded(client, company):
    payload = _payload(company.id, uuid.uuid4())
    client.post("/v1/submissions", json=payload.model_dump(mode="json"))

    body = client.get(f"/v1/companies/{company.id}/page").json()
    assert "degraded" in body
    # M04 and M02 are declared in module.json and are not running in tests.
    assert {d["needs_module"] for d in body["degraded"]} == {"M04", "M02"}
    for d in body["degraded"]:
        assert d["explanation"]
        assert d["needs_module_name"]


def test_http_deps_endpoint_reports_upstream_health(client):
    statuses = client.get("/v1/deps").json()
    assert {s["module_id"] for s in statuses} == {"M04", "M02"}
    for s in statuses:
        assert s["available"] is False
        assert s["required"] is False
        assert s["reason"]
        assert s["on_missing"]
        assert s["detail"]


def test_degraded_page_still_serves_every_other_endpoint(client, company):
    """Degradation is scoped to one feature, not the module."""
    payload = _payload(company.id, uuid.uuid4())
    client.post("/v1/submissions", json=payload.model_dump(mode="json"))

    for path in ("experiences", "ratings", "talking-points"):
        assert client.get(f"/v1/companies/{company.id}/{path}").status_code == 200
