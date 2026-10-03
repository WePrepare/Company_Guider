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


class StubLLM:
    """A language model that is not one.

    Every test in this suite runs offline. Not as a convenience — as a
    property: `llm.get_llm()` returns `NullLLM` without a key, so a test that
    accidentally reached the network would be testing a code path that the
    module treats as optional, and would fail on a marker's laptop.

    Records what it was asked, so the schema handed to the model can be
    asserted on directly. That is where the safety lives: `grounding_claim_ids`
    is constrained to an enum of real claim ids, which is why a hallucinated id
    cannot be produced rather than merely being caught.
    """

    name = "stub"

    def __init__(
        self,
        payload: dict | None = None,
        *,
        by_job: dict[str, dict] | None = None,
        ok: bool = True,
        reason: str = "",
    ):
        self.payload = payload
        self.by_job = by_job or {}
        self.ok = ok
        self.reason = reason
        self.calls: list[dict] = []

    def structured(self, *, job, system, user, schema, max_tokens=16_000):
        from backend_M15_Company_Guider.llm import JOB_EXTRACTION_VALIDATION, LLMResult

        self.calls.append({"job": job, "system": system, "user": user, "schema": schema})

        data = self.by_job.get(job, self.payload)
        if job == JOB_EXTRACTION_VALIDATION and (data is None or "supported" not in data):
            # A stub configured with an extraction payload has nothing to say
            # about entailment. Default to an HONEST validator — one that cites
            # a real span — so a test about ingestion is not silently a test
            # about a mis-wired double. Dishonest validators are opt-in, which
            # is how the citation gate stays meaningful.
            data = self._honest_validation(user)
        if data is None:
            data = {"points": []}

        return LLMResult(
            ok=self.ok,
            data=data if self.ok else None,
            model="stub-model",
            job=job,
            reason=self.reason,
            tokens_in=100,
            tokens_out=50,
        )

    @staticmethod
    def _honest_validation(user: str) -> dict:
        source = user.split("SOURCE:\n", 1)[-1].split("\n\nFACT:")[0]
        line = next((ln for ln in source.splitlines() if ln.strip()), "")
        return {"supported": True, "evidence": line.strip()[:200]}


@pytest.fixture(autouse=True)
def _service_secret(monkeypatch):
    """A known platform secret, so no test reads or writes the developer's
    machine secret under their home directory (Platform_Core v0.12.0)."""
    monkeypatch.setenv("SERVICE_SECRET", "m15-test-secret")


@pytest.fixture(autouse=True)
def _no_network_llm():
    """No test may reach a real model. Restores whatever was there afterwards."""
    from backend_M15_Company_Guider import llm as llm_module

    llm_module.set_llm(llm_module.NullLLM())
    yield
    llm_module.set_llm(None)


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
    # Staff, as in M04's suite: these tests are about what M15 says, and staff
    # may see any student. Who may ask is tested on its own, with a client
    # that carries no identity (`test_guard.py`).
    with TestClient(app, headers={"X-Role": "admin", "X-Candidate-Id": "test-admin"}) as client:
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
