"""Official-source ingestion — spec §6.8.

Every line of the spec's compliance box is a test here, and the ones that
protect somebody other than us are marked `gate`: robots.txt, the rate limit,
the daily quota, the login wall, the excerpt cap, personal data, and the
takedown path. Those are promises made to companies whose pages we read, and a
promise with no test behind it is a sentence in a document.

Nothing here opens a socket. The transport is injected, which is also how the
gates can assert ORDER — that robots.txt is consulted before the page is
requested, not merely at some point.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import timedelta

import pytest

from backend_M15_Company_Guider import llm, service
from backend_M15_Company_Guider.ingest import extract, fetcher, pipeline, validate
from backend_M15_Company_Guider.ingest.robots import RobotsCache
from backend_M15_Company_Guider.models import (
    BlockKind,
    ClaimSource,
    FetchLog,
    OfficialSources,
    SourceType,
    Stance,
    Takedown,
    VerificationState,
)

from .conftest import StubLLM

CAREERS = """
<html><body>
<h1>Careers</h1>
<p>Candidates must have a minimum of 60% throughout with no active backlogs.</p>
<p>We build an in-house low-code platform.</p>
<script>var tracking = 1;</script>
</body></html>
"""


@dataclass
class FakeTransport:
    """Records what was requested, in order. That order is the gate."""

    pages: dict = field(default_factory=dict)
    robots_body: str = "User-agent: *\nAllow: /\n"
    requested: list = field(default_factory=list)

    def get(self, url: str, *, headers: dict, timeout: float):
        self.requested.append(url)
        if url.endswith("/robots.txt"):
            return fetcher.Response(200, self.robots_body, url)
        if url in self.pages:
            body = self.pages[url]
            if isinstance(body, Exception):
                raise body
            if isinstance(body, tuple):
                status, text, final = body
                return fetcher.Response(status, text, final)
            return fetcher.Response(200, body, url)
        return fetcher.Response(404, "", url)


@pytest.fixture(autouse=True)
def _contact_url(monkeypatch):
    monkeypatch.setenv("M15_CONTACT_URL", "https://example.edu/ai-interviewer/contact")


@pytest.fixture(name="transport")
def transport_fixture():
    return FakeTransport(pages={"https://acme.com/careers": CAREERS})


def _fetch(session, transport, url="https://acme.com/careers", **kw):
    kw.setdefault("official_domain", "acme.com")
    kw.setdefault("robots", RobotsCache())
    return fetcher.fetch(session, url, transport=transport, **kw)


# ─────────────────────────────────────────────────────────────
#  COMPLIANCE  [GATE]
# ─────────────────────────────────────────────────────────────


@pytest.mark.gate
def test_gate_robots_is_consulted_before_the_page(session, transport):
    """AC-15.8a — robots.txt first, always. Not eventually."""
    outcome = _fetch(session, transport)
    assert outcome.ok
    assert transport.requested[0] == "https://acme.com/robots.txt"
    assert transport.requested[1] == "https://acme.com/careers"


@pytest.mark.gate
def test_gate_robots_disallow_is_honoured_on_careers_paths(session):
    """AC-15.8b — the one people make an exception for.

    Some large employers really do disallow crawling of /careers. §6.8 names
    it explicitly for that reason.
    """
    transport = FakeTransport(
        pages={"https://acme.com/careers": CAREERS},
        robots_body="User-agent: *\nDisallow: /careers\n",
    )
    outcome = _fetch(session, transport)

    assert outcome.ok is False
    assert outcome.reason == "robots_disallow"
    assert "https://acme.com/careers" not in transport.requested
    assert session.exec(_logs()).first().reason == "robots_disallow"


@pytest.mark.gate
def test_gate_unreadable_robots_means_do_not_fetch(session):
    """Fail closed. Failing open costs somebody else their stated wishes."""
    transport = FakeTransport(pages={"https://acme.com/careers": CAREERS})
    transport.get = lambda url, **kw: (_ for _ in ()).throw(OSError("dns"))
    outcome = _fetch(session, transport)
    assert outcome.ok is False


@pytest.mark.gate
def test_gate_only_curated_domains_are_fetched(session, transport):
    """AC-15.8c — no open-ended crawl in V1."""
    outcome = _fetch(session, transport, url="https://not-acme.com/careers")
    assert outcome.ok is False
    assert outcome.reason == "off_domain"
    assert transport.requested == []


@pytest.mark.gate
def test_gate_a_redirect_off_domain_is_refused(session):
    transport = FakeTransport(
        pages={"https://acme.com/careers": (200, CAREERS, "https://elsewhere.com/careers")}
    )
    outcome = _fetch(session, transport)
    assert outcome.ok is False
    assert outcome.reason == "redirected_off_domain"


@pytest.mark.gate
@pytest.mark.parametrize(
    "page",
    [
        (401, "", "https://acme.com/careers"),
        (403, "", "https://acme.com/careers"),
        (200, CAREERS, "https://acme.com/login?next=/careers"),
    ],
)
def test_gate_login_walled_content_is_never_read(session, page):
    """AC-15.8d — no login-walled content, ever."""
    transport = FakeTransport(pages={"https://acme.com/careers": page})
    outcome = _fetch(session, transport)
    assert outcome.ok is False
    assert outcome.reason == "login_wall"


@pytest.mark.gate
def test_gate_rate_limit_is_one_request_per_domain_per_ten_seconds(session, transport, now):
    first = _fetch(session, transport, now=now)
    assert first.ok

    too_soon = _fetch(session, transport, now=now + timedelta(seconds=9))
    assert too_soon.ok is False
    assert too_soon.reason == "rate_limited"

    later = _fetch(session, transport, now=now + timedelta(seconds=11))
    assert later.ok


@pytest.mark.gate
def test_gate_daily_quota_is_two_hundred_per_domain(session, transport, now):
    for i in range(fetcher.DAILY_QUOTA):
        session.add(
            FetchLog(
                domain="acme.com",
                url="https://acme.com/x",
                ok=True,
                status=200,
                fetched_at=now - timedelta(minutes=i + 1),
            )
        )
    session.commit()

    outcome = _fetch(session, transport, now=now)
    assert outcome.ok is False
    assert outcome.reason == "quota_exhausted"


@pytest.mark.gate
def test_gate_user_agent_identifies_the_project_and_a_contact(session, transport, monkeypatch):
    """AC-15.8e — a crawler nobody can contact cannot be asked to stop."""
    _fetch(session, transport)
    assert transport.requested  # it ran

    monkeypatch.delenv("M15_CONTACT_URL", raising=False)
    blocked = _fetch(session, FakeTransport(pages={"https://acme.com/careers": CAREERS}))
    assert blocked.ok is False
    assert "M15_CONTACT_URL" in blocked.reason

    monkeypatch.setenv("M15_CONTACT_URL", "https://example.edu/contact")
    agent = fetcher.user_agent()
    assert agent.startswith("M15-CompanyGuider/")
    assert "https://example.edu/contact" in agent


@pytest.mark.gate
def test_gate_every_attempt_is_logged_including_refusals(session, transport):
    _fetch(session, transport, url="https://not-acme.com/careers")
    _fetch(session, transport)

    logs = list(session.exec(_logs()))
    assert {row.reason for row in logs} >= {"off_domain"}
    assert any(row.ok for row in logs)


@pytest.mark.gate
def test_gate_no_page_copy_is_stored_and_excerpts_are_capped(session, company, transport):
    """AC-15.8f — extracted facts, a <=300-char excerpt, URL, timestamp. Not copies."""
    _curate(session, company)
    llm.set_llm(
        StubLLM(
            {
                "facts": [
                    {
                        "block": "eligibility",
                        "min_percentage": 60,
                        "min_cgpa": None,
                        "max_backlogs": None,
                        "backlogs_allowed": 0,
                        "bond_months": None,
                    }
                ]
            }
        )
    )
    pipeline.ingest_company(session, company.id, transport=transport)

    sources = list(session.exec(_sources()))
    assert sources
    for source in sources:
        assert len(source.excerpt) <= validate.MAX_EXCERPT
        assert "<html>" not in source.excerpt
        assert "var tracking" not in source.excerpt


@pytest.mark.gate
def test_gate_personal_data_is_never_extracted():
    """AC-15.8g — no personal data about interviewers or employees, ever."""
    assert extract.names_a_person("Priya Sharma, CTO, leads the platform team")
    assert extract.names_a_person("according to Rahul Menon")
    assert extract.names_a_person("Interviewed by Mr. Iyer")
    assert not extract.names_a_person("We build an in-house low-code platform")


@pytest.mark.gate
def test_gate_takedown_purges_and_blocks_refetch(session, company, transport):
    """AC-15.8h — deleting rows alone would be undone by the next nightly run."""
    _curate(session, company)
    llm.set_llm(StubLLM({"facts": [{"block": "products", "name": "low-code platform"}]}))
    pipeline.ingest_company(session, company.id, transport=transport)
    assert list(session.exec(_sources()))

    row = Takedown(company_id=company.id, domain="acme.com", requester="Acme legal")
    session.add(row)
    session.commit()
    purged = pipeline.purge_takedown(session, row.id)

    assert purged >= 1
    assert list(session.exec(_sources())) == []
    session.refresh(row)
    assert row.actioned_at is not None

    blocked = _fetch(session, transport)
    assert blocked.ok is False
    assert blocked.reason == "takedown"


# ─────────────────────────────────────────────────────────────
#  VALIDATION  [GATE]
# ─────────────────────────────────────────────────────────────

SOURCE = "Candidates must have a minimum of 60% throughout with no active backlogs."


@pytest.mark.gate
def test_gate_an_invented_number_never_reaches_a_model(session):
    """AC-15.9a — the failure §6.8 names, caught deterministically and for free."""
    stub = StubLLM({"supported": True, "evidence": SOURCE})
    result = validate.validate_extraction({"min_percentage": 70}, SOURCE, client=stub)

    assert result.validated is False
    assert result.stage == "deterministic"
    assert "70" in result.reason
    assert stub.calls == [], "stage 1 must reject before anything is spent"


@pytest.mark.gate
def test_gate_a_validator_that_cannot_quote_the_source_fails(session):
    """AC-15.9b — we do not trust the validator; we check its citation.

    This is what makes the cheap tier the right call: a model that says
    "supported" while citing a sentence that is not on the page fails anyway.
    """
    stub = StubLLM({"supported": True, "evidence": "Candidates need a first class degree."})
    result = validate.validate_extraction({"min_percentage": 60}, SOURCE, client=stub)

    assert result.validated is False
    assert "not present in the source" in result.reason


@pytest.mark.gate
def test_gate_a_failed_validation_never_renders(session, company, transport):
    """AC-15.9c — the chain that already existed, closed end to end.

    extraction_validated=False -> supports() refuses -> verify() rejects ->
    build_fact_blocks never renders it. A student does not see the fact.
    """
    _curate(session, company)
    llm.set_llm(
        StubLLM(
            {
                "facts": [
                    {
                        "block": "eligibility",
                        "min_percentage": 75,  # the page says 60
                        "min_cgpa": None,
                        "max_backlogs": None,
                        "backlogs_allowed": None,
                        "bond_months": None,
                    }
                ]
            }
        )
    )
    pipeline.ingest_company(session, company.id, transport=transport)

    source = session.exec(_sources()).first()
    assert source is not None
    assert source.extraction_validated is False

    page = service.get_company_page(session, company.id)
    rendered = [c.text for block in page.fact_blocks.values() for c in block.claims]
    assert not any("75" in text for text in rendered)


def test_a_supported_extraction_validates(session):
    stub = StubLLM({"supported": True, "evidence": "a minimum of 60% throughout"})
    result = validate.validate_extraction({"min_percentage": 60}, SOURCE, client=stub)
    assert result.validated is True
    assert result.evidence == "a minimum of 60% throughout"


def test_phrase_backed_fields_are_checked_by_phrase(session):
    """`backlogs_allowed: 0` has no digit in the page; "no active backlogs" is
    the evidence, and a page without that phrase must not produce the fact."""
    ok = validate.check_against_source({"backlogs_allowed": 0}, SOURCE)
    assert ok.validated is True

    bad = validate.check_against_source({"backlogs_allowed": 0}, "Candidates must have 60%.")
    assert bad.validated is False


def test_number_words_count_as_the_number(session):
    result = validate.check_against_source(
        {"min_percentage": 60}, "Candidates need sixty percent throughout."
    )
    assert result.validated is True


def test_a_string_must_be_a_span_of_the_page(session):
    """Which is what makes an extracted string the company's own wording."""
    assert validate.check_against_source({"name": "low-code platform"}, CAREERS).validated is True
    assert validate.check_against_source({"name": "Analytics Suite"}, CAREERS).validated is False


def test_without_a_model_the_deterministic_check_still_stands(session):
    """No key must not mean "wave it through" or "block ingestion entirely"."""
    llm.set_llm(llm.NullLLM())
    result = validate.validate_extraction({"min_percentage": 60}, SOURCE)
    assert result.validated is True
    assert result.stage == "deterministic"
    assert "60%" in result.evidence

    refused = validate.validate_extraction({"min_percentage": 61}, SOURCE)
    assert refused.validated is False


# ─────────────────────────────────────────────────────────────
#  EXTRACTION SHAPE
# ─────────────────────────────────────────────────────────────


def test_the_model_never_writes_the_sentence_a_student_reads():
    """AC-15.5 on the official path: `Claim.text` is a template, not prose."""
    text = extract.render_text(
        BlockKind.eligibility, {"min_percentage": 60, "backlogs_allowed": 0}
    )
    assert text == "Stated eligibility: minimum 60% throughout; no active backlogs."

    schema = extract.build_schema()
    assert "text" not in repr(schema), "the model must have no field to write prose in"


def test_extraction_schema_uses_no_unsupported_constraints():
    rendered = repr(extract.build_schema())
    for unsupported in ("minItems", "maxItems", "minLength", "maxLength"):
        assert unsupported not in rendered


def test_official_culture_is_company_stated_not_fact(session, company, transport):
    """A careers page cannot confirm its own marketing (§6.2b, Trap 8)."""
    _curate(session, company)
    statement = "We build an in-house low-code platform"
    llm.set_llm(StubLLM({"facts": [{"block": "culture", "statement": statement}]}))
    pipeline.ingest_company(session, company.id, transport=transport)

    page = service.get_company_page(session, company.id)
    culture = page.fact_blocks.get(BlockKind.culture)
    assert culture is not None
    assert culture.claims[0].stance is Stance.company_stated
    assert culture.claims[0].verification_state is not VerificationState.confirmed


def test_four_pages_on_one_host_are_one_source(session, company):
    """Publisher, not page. Otherwise a company corroborates itself."""
    from backend_M15_Company_Guider.verification import origin_key_for

    keys = {
        origin_key_for(
            ClaimSource(
                claim_id=uuid.uuid4(),
                source_type=SourceType.official,
                url=f"https://careers.acme.com/{path}",
            )
        )
        for path in ("a", "b", "c", "d")
    }
    assert keys == {"host:careers.acme.com"}


def test_ingest_without_curated_sources_says_so(session, company):
    report = pipeline.ingest_company(session, company.id)
    assert report is not None
    assert report.urls_attempted == 0
    assert "no curated official sources" in report.notes[0]


def test_ingest_reports_every_refusal(session, company):
    _curate(session, company)
    transport = FakeTransport(
        pages={"https://acme.com/careers": CAREERS},
        robots_body="User-agent: *\nDisallow: /\n",
    )
    report = pipeline.ingest_company(session, company.id, transport=transport)
    assert report.urls_fetched == 0
    assert any("robots_disallow" in note for note in report.notes)


# ─────────────────────────────────────────────────────────────
#  ADMIN API
# ─────────────────────────────────────────────────────────────


def test_curation_round_trip(client, company):
    assert client.get(f"/v1/admin/companies/{company.id}/official").json() is None

    payload = {
        "official_domain": "acme.com",
        "careers_url": "https://acme.com/careers",
        "curated_by": "placement cell",
    }
    created = client.put(f"/v1/admin/companies/{company.id}/official", json=payload)
    assert created.status_code == 200
    assert created.json()["official_domain"] == "acme.com"
    assert created.json()["curated_at"] is not None

    assert client.get(f"/v1/admin/companies/{company.id}/official").json()["careers_url"] == (
        "https://acme.com/careers"
    )


def test_takedown_requires_a_target(client):
    assert client.post("/v1/admin/takedown", json={"requester": "x"}).status_code == 400


def test_fetch_log_endpoint_shows_refusals(client, session, company, transport):
    _curate(session, company)
    _fetch(session, transport, url="https://not-acme.com/x")

    rows = client.get("/v1/admin/fetch-log").json()
    assert any(row["reason"] == "off_domain" for row in rows)


# ─────────────────────────────────────────────────────────────
#  helpers
# ─────────────────────────────────────────────────────────────


def _curate(session, company) -> None:
    session.add(
        OfficialSources(
            company_id=company.id,
            official_domain="acme.com",
            careers_url="https://acme.com/careers",
            curated_by="test",
        )
    )
    session.commit()


def _logs():
    from sqlmodel import select

    return select(FetchLog)


def _sources():
    from sqlmodel import select

    return select(ClaimSource).where(ClaimSource.source_type == SourceType.official)


# ─────────────────────────────────────────────────────────────
#  MIS-EXTRACTION MUST DROP THE FACT, NEVER STOP THE RUN
# ─────────────────────────────────────────────────────────────


def test_a_non_numeric_number_is_dropped_not_raised():
    """A revenue figure filed as a salary is a mis-extraction, not a crash.

    Real regression: a page offered `package_lpa: "Rs 2,264 crores"`, `float()`
    raised inside the renderer, and an ingestion run ended with sixty companies
    still unfetched. §12 names mis-extraction as the realistic failure of the
    official path — so it has to be survivable by design, not by luck.
    """
    assert not extract._types_match(
        BlockKind.compensation, {"package_lpa": "\u20b92,264 crores"}
    )
    assert extract._types_match(BlockKind.compensation, {"package_lpa": 6.5})
    assert extract._types_match(BlockKind.compensation, {"package_lpa": None})
    # A string field given a number is the same error in the other direction.
    assert not extract._types_match(BlockKind.products, {"name": 42})


def test_the_renderer_never_raises_on_a_bad_value():
    """Second lock on the same door: rendering a sentence is not a place to raise."""
    assert extract._number("\u20b92,264 crores") == "\u20b92,264 crores"
    assert extract._number(6.5) == "6.5"
    assert extract._number(60) == "60"


def test_a_bad_fact_does_not_take_its_page_down(session, company, transport, monkeypatch):
    """The good facts on the same page still land."""
    monkeypatch.setenv("M15_CONTACT_URL", "https://example.edu/contact")
    session.add(
        OfficialSources(
            company_id=company.id,
            official_domain="acme.com",
            careers_url="https://acme.com/careers",
        )
    )
    session.commit()

    poisoned = StubLLM(
        by_job={
            llm.JOB_EXTRACTION: {
                "facts": [
                    {"block": "compensation", "package_lpa": "\u20b92,264 crores"},
                    {"block": "products", "name": "Widget"},
                ]
            }
        }
    )
    report = pipeline.ingest_company(
        session, company.id, transport=transport, client=poisoned
    )

    assert report is not None
    assert report.facts_extracted == 1  # the bad one never became a fact
