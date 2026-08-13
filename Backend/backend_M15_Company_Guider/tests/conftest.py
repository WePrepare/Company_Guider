"""Shared fixtures for M15 tests."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta

import pytest
from ai_core.db import get_session
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from backend_M15_Company_Guider.models import (
    BlockKind,
    Claim,
    ClaimSource,
    Company,
    DriveVariant,
    SourceType,
    Stance,
)


@pytest.fixture(name="engine")
def engine_fixture():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    return engine


@pytest.fixture(name="session")
def session_fixture(engine) -> Iterator[Session]:
    with Session(engine) as session:
        yield session


@pytest.fixture(name="client")
def client_fixture(session: Session) -> Iterator[TestClient]:
    # This repo holds one module, so its standalone app IS the app under
    # test. The platform gateway lives in a separate repo.
    from backend_M15_Company_Guider.app import app

    app.dependency_overrides[get_session] = lambda: session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="now")
def now_fixture() -> datetime:
    return datetime(2026, 8, 13, tzinfo=UTC)


@pytest.fixture(name="company")
def company_fixture(session: Session) -> Company:
    company = Company(
        canonical_name="Zoho Corporation",
        aliases=["Zoho", "Zoho Corp"],
        sector="software",
        size_band="large",
        hq="Chennai",
    )
    session.add(company)
    session.commit()
    session.refresh(company)
    return company


@pytest.fixture(name="variant")
def variant_fixture(session: Session, company: Company) -> DriveVariant:
    variant = DriveVariant(
        company_id=company.id,
        name="Campus SDE",
        role_archetype="sde",
        typical_locations=["Chennai"],
    )
    session.add(variant)
    session.commit()
    session.refresh(variant)
    return variant


@pytest.fixture(name="drive_date")
def drive_date_fixture() -> date:
    return date(2026, 8, 1)


def make_claim(
    company_id: uuid.UUID,
    block: BlockKind = BlockKind.process,
    text: str = "The process has four rounds.",
    *,
    structured: dict | None = None,
    stance: Stance = Stance.fact,
    last_confirmed_at: datetime | None = None,
    ttl_days: int = 90,
) -> Claim:
    stamp = last_confirmed_at or datetime.now(UTC)
    return Claim(
        company_id=company_id,
        block=block,
        text=text,
        structured=structured,
        stance=stance,
        first_seen_at=stamp,
        last_confirmed_at=stamp,
        ttl_days=ttl_days,
    )


def make_source(
    claim: Claim,
    source_type: SourceType = SourceType.student_submission,
    *,
    origin: str = "candidate:a",
    retrieved_at: datetime | None = None,
    extraction_validated: bool | None = None,
    url: str | None = None,
) -> ClaimSource:
    return ClaimSource(
        claim_id=claim.id,
        source_type=source_type,
        submission_id=uuid.uuid4() if source_type is SourceType.student_submission else None,
        url=url,
        retrieved_at=retrieved_at or datetime.now(UTC),
        excerpt=claim.text[:300],
        extraction_validated=extraction_validated,
        origin_key=origin,
    )


def days_ago(now: datetime, days: int) -> datetime:
    return now - timedelta(days=days)
