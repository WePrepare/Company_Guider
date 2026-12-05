"""One rule for what a role view reads: its own rows and the company-wide ones."""

from __future__ import annotations

import pytest
from sqlmodel import select

from backend_M15_Company_Guider import llm, service
from backend_M15_Company_Guider.models import BlockKind, DriveVariant, TalkingPoint

from .conftest import StubLLM, make_claim, make_source
from .test_talking_points import _proposal, _seed_generatable


def _add(session, row):
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


@pytest.fixture(name="roles")
def roles_fixture(session, company):
    return [_add(session, DriveVariant(company_id=company.id, name=n)) for n in ("A", "B")]


def _claim(session, company, text, role=None, now=None):
    claim = make_claim(company.id, BlockKind.products, text, last_confirmed_at=now)
    claim.drive_variant_id = role.id if role else None
    session.add(claim)
    session.add(make_source(claim, retrieved_at=now))
    session.commit()
    return claim


def _point(session, company, claim, angle, role=None):
    return _add(
        session,
        TalkingPoint(
            company_id=company.id,
            drive_variant_id=role.id if role else None,
            prompt="Why us?",
            suggested_angle=angle,
            grounding_claim_ids=[str(claim.id)],
        ),
    )


def test_claims_list_for_a_role_includes_company_wide(session, company, roles):
    a, b = roles
    _claim(session, company, "company")
    _claim(session, company, "A", a)
    _claim(session, company, "B", b)

    rows = service.claims_for_company(session, company.id, variant_id=a.id)

    assert {c.text for c in rows} == {"company", "A"}


def test_a_role_with_no_rows_reads_only_company_wide(session, company, roles):
    a, b = roles
    _claim(session, company, "company")
    _claim(session, company, "B", b)

    rows = service.claims_for_company(session, company.id, variant_id=a.id)

    assert {c.text for c in rows} == {"company"}


def test_page_talking_points_for_a_role(session, company, roles, now):
    a, b = roles
    for text, role in (("company", None), ("A", a), ("B", b)):
        _point(session, company, _claim(session, company, text, role, now), text, role)

    page = service.get_company_page(session, company.id, variant_id=a.id, now=now)

    assert {p.suggested_angle for p in page.talking_points} == {"company", "A"}


def test_regenerating_a_role_keeps_other_points(session, company, roles, now):
    a, b = roles
    prompt, facts = _seed_generatable(session, company, now)
    for angle, role in (("company", None), ("old A", a), ("B", b)):
        _point(session, company, facts[0], angle, role)
    llm.set_llm(StubLLM(_proposal(prompt.id, [facts[0].id], angle="Lead with the platform.")))

    run = service.regenerate_talking_points(session, company.id, variant_id=a.id, now=now)

    assert run.ok is True
    angles = {p.suggested_angle for p in session.exec(select(TalkingPoint))}
    assert angles == {"company", "B", "Lead with the platform."}
