"""Every route, against a database with data in it.

This file exists because the suite was green while the running app returned
500. Everything else here tests pure logic over in-memory objects, or one
endpoint against an empty table — neither of which exercises the combination
that actually broke: a real row, loaded through the ORM, rendered through the
whole stack.

Two properties, and they are the ones a service has to hold on its own:

1. **No route 500s.** A module that cannot serve its own routes against its own
   data is broken regardless of what its unit tests say. 4xx is fine — that is
   the service answering. 5xx is the service failing.

2. **The page contract only grows.** `GET /v1/companies/{id}/page` is read by
   five other modules. Adding a field is safe; renaming or removing one breaks
   all of them at once, in their repos, at a time of our choosing. So the
   fields are pinned here: this test failing is the point at which you decide
   whether you meant it.
"""

from __future__ import annotations

import uuid
from datetime import date, timedelta

import pytest

from backend_M15_Company_Guider import service
from backend_M15_Company_Guider.models import (
    Difficulty,
    ExperienceSubmissionIn,
    Outcome,
    RoundKind,
    SubmittedRoundIn,
    TalkingPoint,
)

#: The shape five modules read. Additive changes are safe; a name that
#: disappears from this set is a breaking change for M02, M05, M06, M10, M16.
PAGE_CONTRACT = {
    "company_id",
    "company_name",
    "drive_variant_id",
    "campus",
    "candidate_id",
    "fact_blocks",
    "experiences",
    "ratings",
    "talking_points",
    "start_here",
    "preparation",
    "assembled_at",
    "data_sufficiency",
    "report_count",
    "degraded",
}

TALKING_POINT_CONTRACT = {
    "id",
    "prompt",
    "suggested_angle",
    "grounding_claim_ids",
    "likely_followups",
    "prompt_claim_id",
    "prompt_corroboration",
    "stance",
    "avoid",
    "avoid_grounding_claim_ids",
}


@pytest.fixture(name="populated")
def populated_fixture(session, company):
    """A company with reports, claims, and a talking point — the real shape."""
    for _ in range(2):
        service.submit_experience(
            session,
            ExperienceSubmissionIn(
                candidate_id=uuid.uuid4(),
                company_id=company.id,
                # Recent, because a fact is as old as its drive.
                drive_date=date.today() - timedelta(days=5),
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
                    SubmittedRoundIn(
                        index=2,
                        kind=RoundKind.hr,
                        duration_min=20,
                        topics=["hr"],
                        remembered_questions=["Why us?"],
                    ),
                ],
                outcome=Outcome.selected,
                narrative="The written round was harder than expected.",
                tip="Practise on paper.",
            ),
        )

    claims = service._claims_for(session, company.id, None)  # noqa: SLF001
    question = next(c for c in claims if c.text == "Why us?")
    fact = next(c for c in claims if "rounds" in c.text)
    session.add(
        TalkingPoint(
            company_id=company.id,
            prompt=question.text,
            prompt_claim_id=question.id,
            suggested_angle="Lead with what you built, not why you need a job.",
            grounding_claim_ids=[str(fact.id)],
            likely_followups=["What was the hardest part?"],
        )
    )
    session.commit()
    return company


def _resolve(path: str, company_id: uuid.UUID) -> str | None:
    """Fill path params, or None when the route is not smoke-testable."""
    if "{company_id}" in path:
        path = path.replace("{company_id}", str(company_id))
    if "{" in path:
        return None  # needs an id we do not have; covered by its own test
    return path


def test_no_get_route_returns_a_server_error(client, populated):
    """Every GET the app declares, against data. 4xx is an answer; 5xx is not.

    Routes come from the OpenAPI schema rather than `app.routes`: this FastAPI
    version keeps an included router as one nested entry instead of flattening
    its routes, so walking `app.routes` finds the two defined on the app itself
    and silently misses the eleven that matter. The schema is also the thing
    other modules actually generate clients from.
    """
    from backend_M15_Company_Guider.app import app

    checked = []
    for path, operations in app.openapi()["paths"].items():
        if "get" not in operations:
            continue
        resolved = _resolve(path, populated.id)
        if resolved is None:
            continue

        response = client.get(resolved)
        assert response.status_code < 500, (
            f"GET {resolved} returned {response.status_code}: {response.text[:400]}"
        )
        checked.append(path)

    assert len(checked) >= 10, (
        f"smoke test only reached {len(checked)} routes: {checked}. "
        "If routes moved, fix the walk rather than lowering the bar."
    )


def test_the_page_contract_only_grows(client, populated):
    """Five modules read this response. Removing a field breaks all of them."""
    body = client.get(f"/v1/companies/{populated.id}/page").json()

    missing = PAGE_CONTRACT - set(body)
    assert not missing, (
        f"fields disappeared from the page contract: {sorted(missing)}. "
        "M02, M05, M06, M10 and M16 read this response."
    )


def test_the_talking_point_contract_only_grows(client, populated):
    body = client.get(f"/v1/companies/{populated.id}/page").json()
    assert body["talking_points"], "fixture should render one point"

    missing = TALKING_POINT_CONTRACT - set(body["talking_points"][0])
    assert not missing, f"fields disappeared from the talking-point contract: {sorted(missing)}"


def test_a_page_renders_with_every_part_populated(client, populated):
    """The combination that unit tests miss: real rows, through the ORM, rendered."""
    body = client.get(f"/v1/companies/{populated.id}/page").json()

    assert body["report_count"] == 2
    assert body["fact_blocks"], "claims were extracted from the submissions"
    assert body["experiences"], "narratives render verbatim"
    assert body["talking_points"], "a grounded, fresh point renders"
    assert body["start_here"] is not None

    # Rule 1 and Rule 3: every rendered fact carries a source and a date.
    for block in body["fact_blocks"].values():
        for claim in block["claims"]:
            assert claim["sources"], f"{claim['text']} rendered with no source"
            assert claim["freshest_source_at"]


def test_writes_do_not_500_either(client, company):
    """POST paths that need no crafted payload."""
    accepted = client.post(
        "/v1/submissions",
        json={
            "candidate_id": str(uuid.uuid4()),
            "company_id": str(company.id),
            "drive_date": "2026-08-01",
            "rounds": [{"index": 1, "kind": "hr", "topics": ["hr"]}],
        },
    )
    assert accepted.status_code == 201, accepted.text

    generate = client.post(f"/v1/admin/companies/{company.id}/talking-points/generate")
    assert generate.status_code < 500, generate.text

    curate = client.put(
        f"/v1/admin/companies/{company.id}/official",
        json={"official_domain": "acme.com", "careers_url": "https://acme.com/careers"},
    )
    assert curate.status_code == 200, curate.text

    fetched = client.post(f"/v1/admin/companies/{company.id}/official/fetch")
    assert fetched.status_code < 500, fetched.text
