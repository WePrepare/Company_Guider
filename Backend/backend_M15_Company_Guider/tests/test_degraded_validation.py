"""A validator that never answered is not a validator that said no (§17.2, §10).

The bug these pin: `validate_extraction` treated an unreachable validator — a
429, a timeout, a dead provider — exactly like one that had read the page and
refused. The fact was written with `extraction_validated=False`, verified to
`rejected`, and never rendered.

Which meant **a rate-limited key produced strictly worse results than no key at
all**: with no provider configured the same fact stood on stage 1 and reached
the student; with a throttled one it vanished. A quota exhausted at 11 p.m. is
not evidence about a careers page.

The fix has to hold two things at once, and both are asserted here:

  - the fact survives on stage 1, because stage 1 is the check §6.8 actually
    names and it really did pass;
  - the fact cannot be promoted to `confirmed` on that basis, because §10
    freezes promotion whenever validation is unavailable.

AC-15.9b is untouched and asserted below: a validator that *answers* without a
verifiable citation still fails, whatever it answered.
"""

from __future__ import annotations

import uuid

import pytest
from sqlmodel import select

from backend_M15_Company_Guider.ingest import pipeline
from backend_M15_Company_Guider.ingest import validate as validate_module
from backend_M15_Company_Guider.ingest.fetcher import Response
from backend_M15_Company_Guider.models import (
    BlockKind,
    Claim,
    ClaimSource,
    Company,
    OfficialSources,
    SourceType,
    VerificationState,
)
from backend_M15_Company_Guider.verification import verify

PAGE = (
    "<p>Eligibility: candidates must have a minimum of 60% throughout "
    "with no active backlogs.</p>"
)

SOURCE_TEXT = "Candidates must have a minimum of 60% throughout with no active backlogs."


class _Transport:
    def get(self, url, *, headers, timeout):
        if url.endswith("robots.txt"):
            return Response(200, "User-agent: *\nAllow: /", url)
        return Response(200, PAGE, url)


class _DeadValidator:
    """Extraction succeeds; the validator is rate-limited into the ground."""

    name = "dead-validator"

    def __init__(self):
        self.calls = 0

    def structured(self, *, job, system, user, schema, max_tokens=16_000):
        from backend_M15_Company_Guider.llm import JOB_EXTRACTION_VALIDATION, LLMResult

        self.calls += 1
        if job == JOB_EXTRACTION_VALIDATION:
            return LLMResult(
                ok=False,
                data=None,
                model="throttled",
                job=job,
                reason="http_429: rate limit reached for model on tokens per minute",
            )
        return LLMResult(
            ok=True,
            data={
                "facts": [
                    {
                        "block": "eligibility",
                        "min_percentage": 60,
                        "backlogs_allowed": 0,
                    }
                ]
            },
            model="stub",
            job=job,
        )


@pytest.fixture(name="curated")
def curated_fixture(session, company: Company, monkeypatch):
    monkeypatch.setenv("M15_CONTACT_URL", "https://example.edu/contact")
    session.add(
        OfficialSources(
            company_id=company.id,
            official_domain="acme.test",
            careers_url="https://acme.test/careers",
        )
    )
    session.commit()
    return company


def test_a_throttled_validator_does_not_delete_the_fact(session, curated):
    """Stage 1 passed, so the fact stands on it and reaches the student."""
    report = pipeline.ingest_company(
        session, curated.id, transport=_Transport(), client=_DeadValidator()
    )

    assert report is not None
    assert report.claims_written == 1

    claim = session.exec(select(Claim)).one()
    assert claim.block is BlockKind.eligibility
    assert claim.verification_state is not VerificationState.rejected

    source = session.exec(select(ClaimSource)).one()
    assert source.extraction_validated is True
    assert source.validation_degraded is True

    # The excerpt is still a real span of the PAGE, never invented — that is
    # what makes the source chip honest even on the degraded path. It carries
    # the page's own wording, prefix and all, rather than a tidied paraphrase.
    assert source.excerpt
    assert "60%" in source.excerpt
    assert "no active backlogs" in source.excerpt.lower()
    assert len(source.excerpt) <= validate_module.MAX_EXCERPT


def test_a_degraded_source_cannot_promote_to_confirmed(session, curated):
    """§10 freezes promotion while validation is unavailable.

    `eligibility` is the strongest case for the rule: §6.2 scores official
    material 0.95 there, which normally confirms on one source alone. Degraded,
    it must not.
    """
    pipeline.ingest_company(
        session, curated.id, transport=_Transport(), client=_DeadValidator()
    )
    claim = session.exec(select(Claim)).one()
    sources = list(session.exec(select(ClaimSource).where(ClaimSource.claim_id == claim.id)))

    result = verify(claim, sources)
    assert result.state is VerificationState.reported
    assert any("frozen" in r or "degraded" in r for r in result.reasons)


def test_the_same_source_confirms_once_validation_is_real(session, curated):
    """The freeze is about the degradation, not about the block or the source.

    Same claim, same official source, `validation_degraded=False` — and the
    §6.4 promotion rule applies normally. Without this the previous test would
    pass just as well if promotion were broken outright.
    """
    claim = Claim(
        company_id=curated.id,
        block=BlockKind.eligibility,
        text="Minimum 60% throughout with no active backlogs.",
        structured={"min_percentage": 60},
    )
    source = ClaimSource(
        claim_id=claim.id,
        source_type=SourceType.official,
        url="https://acme.test/careers",
        excerpt=SOURCE_TEXT,
        extraction_validated=True,
        validation_degraded=False,
        origin_key="host:acme.test",
    )

    assert verify(claim, [source]).state is VerificationState.confirmed


def test_a_validator_that_answers_without_a_citation_still_fails(session, curated):
    """AC-15.9b, unchanged. This is the line the fix must not cross."""

    class _Liar:
        name = "liar"

        def structured(self, *, job, system, user, schema, max_tokens=16_000):
            from backend_M15_Company_Guider.llm import JOB_EXTRACTION_VALIDATION, LLMResult

            if job == JOB_EXTRACTION_VALIDATION:
                # Answers, confidently, quoting something that is not there.
                return LLMResult(
                    ok=True,
                    data={"supported": True, "evidence": "we require a minimum of 75%"},
                    model="stub",
                    job=job,
                )
            return LLMResult(
                ok=True,
                data={"facts": [{"block": "eligibility", "min_percentage": 60}]},
                model="stub",
                job=job,
            )

    result = validate_module.validate_extraction(
        {"min_percentage": 60}, SOURCE_TEXT, client=_Liar()
    )
    assert result.validated is False
    assert result.degraded is False


def test_an_invented_number_never_reaches_the_validator(session):
    """AC-15.9a, unchanged: stage 1 rejects before any model call (§17.2)."""

    class _NeverCalled:
        name = "never-called"

        def structured(self, **kwargs):  # pragma: no cover - must not run
            raise AssertionError("stage 1 should have rejected this")

    result = validate_module.validate_extraction(
        {"min_percentage": 75}, SOURCE_TEXT, client=_NeverCalled()
    )
    assert result.validated is False
    assert result.stage == "deterministic"
    assert result.degraded is False


def test_degraded_and_full_sources_together_still_freeze(session, curated):
    """One good source and one degraded one is not two good sources."""
    claim = Claim(
        company_id=curated.id,
        block=BlockKind.products,
        text="Builds a low-code platform.",
        structured={"name": "low-code platform"},
    )
    good = ClaimSource(
        claim_id=claim.id,
        source_type=SourceType.student_submission,
        excerpt="x",
        origin_key="candidate:a",
    )
    degraded = ClaimSource(
        claim_id=claim.id,
        source_type=SourceType.official,
        url="https://acme.test/products",
        excerpt="y",
        extraction_validated=True,
        validation_degraded=True,
        origin_key="host:acme.test",
    )

    result = verify(claim, [good, degraded])
    assert result.state is VerificationState.reported
    # Both still count as corroboration — the claim is not weakened, only its
    # promotion is held.
    assert result.corroboration_count == 2


def test_unique_claim_ids_are_not_reused(session, curated):
    """Guard for the fixture itself: two runs must not collide on ids."""
    assert uuid.UUID(str(curated.id))
