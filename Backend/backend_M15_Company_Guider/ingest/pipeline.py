"""Curated URL -> validated claim (§6.8).

    fetch -> extract -> VALIDATE -> claim + source -> reverify

The last two steps are the ones that already existed. `ClaimSource` has carried
`extraction_validated` since the first commit, `verification.supports()` has
always refused an official source without it, and `build_fact_blocks` has never
rendered a rejected claim. This module is the missing middle, not a new safety
layer — which is why it can be short.

Independence is per PUBLISHER, not per page: `origin_key` is `host:<netloc>`,
so four pages on careers.acme.com are one source saying the same thing four
times. They cannot corroborate each other into `confirmed`, which is what stops
a company confirming its own marketing (§6.4 step 2).
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from urllib.parse import urlparse

from sqlmodel import Session, select

from .. import llm, service
from ..models import (
    Claim,
    ClaimSource,
    Company,
    FetchLog,
    GenerationRun,
    OfficialSources,
    SourceType,
)
from ..trust import is_ingestible, stance_for, ttl_days_for
from . import extract as extract_module
from . import validate as validate_module
from .fetcher import MIN_INTERVAL, _is_on_domain, fetch
from .robots import RobotsCache

#: The curated fields, in the order a human fills them in.
URL_FIELDS = ("careers_url", "engineering_blog_url", "newsroom_url", "life_at_url")


@dataclass
class IngestReport:
    company_id: uuid.UUID
    urls_attempted: int = 0
    urls_fetched: int = 0
    facts_extracted: int = 0
    facts_validated: int = 0
    claims_written: int = 0
    notes: list[str] = field(default_factory=list)

    def as_rejections(self) -> list[dict]:
        return [{"screen": "ingest", "detail": note} for note in self.notes]


def _utcnow() -> datetime:
    return datetime.now(UTC)


def seconds_until_domain_is_free(
    session: Session, url: str, now: datetime | None = None
) -> float:
    """How long to wait before this domain may be fetched again (§6.8).

    The rate limit *refuses* rather than waits, which is right for one request
    and wrong for a list of them: with a single timestamp for the whole run,
    every URL after the first was refused as `rate_limited` and a company with
    four curated pages yielded one. The limiter was doing its job; nobody was
    pacing the caller.
    """
    now = now or _utcnow()
    domain = urlparse(url).netloc.lower()
    recent = session.exec(
        select(FetchLog)
        .where(FetchLog.domain == domain, FetchLog.ok == True)  # noqa: E712
        .order_by(FetchLog.fetched_at.desc())  # type: ignore[attr-defined]
    ).first()
    if recent is None:
        return 0.0
    last = recent.fetched_at
    if last.tzinfo is None:
        last = last.replace(tzinfo=UTC)
    remaining = (last + MIN_INTERVAL - now).total_seconds()
    return max(remaining, 0.0)


def ingest_company(
    session: Session,
    company_id: uuid.UUID,
    *,
    transport=None,
    robots: RobotsCache | None = None,
    client: llm.LLM | None = None,
    now: datetime | None = None,
    pace: bool = False,
) -> IngestReport | None:
    """Fetch, extract and validate this company's curated official sources.

    `pace=True` waits out the per-domain interval between URLs instead of
    letting the limiter refuse them. Off by default so tests, which inject a
    transport and talk to no real server, stay fast — there is nobody to be
    polite to in a test. The real job turns it on.
    """
    now = now or _utcnow()
    company = session.get(Company, company_id)
    if company is None:
        return None

    sources = session.get(OfficialSources, company_id)
    report = IngestReport(company_id=company_id)
    if sources is None or not sources.official_domain:
        report.notes.append("no curated official sources - nothing to fetch")
        _record(session, company_id, report, now)
        return report

    robots = robots if robots is not None else RobotsCache()
    client = client or llm.get_llm()

    urls = [getattr(sources, field_name) for field_name in URL_FIELDS]
    urls = [u for u in urls if u] + list(sources.jd_urls or [])

    for url in urls:
        report.urls_attempted += 1

        # Wait out the per-domain interval rather than spending the URL on a
        # refusal. The timestamp has to advance with it: a fixed `now` makes
        # every later check read "0 seconds since the last fetch" forever.
        fetch_at = now
        if pace:
            delay = seconds_until_domain_is_free(session, url, _utcnow())
            if delay > 0:
                time.sleep(delay)
            fetch_at = _utcnow()

        outcome = fetch(
            session,
            url,
            official_domain=sources.official_domain,
            transport=transport,
            robots=robots,
            now=fetch_at,
        )
        if not outcome.ok:
            report.notes.append(f"{url}: {outcome.reason}")
            continue
        report.urls_fetched += 1

        facts, call = extract_module.extract_facts(outcome.text, client=client)
        service.record_model_call(session, call, company_id=company_id)
        report.facts_extracted += len(facts)
        if not facts and call.reason:
            report.notes.append(f"{url}: extraction {call.reason}")

        for fact in facts:
            written = _persist_fact(
                session,
                company=company,
                fact=fact,
                source_text=outcome.text,
                url=outcome.url,
                client=client,
                report=report,
                now=now,
            )
            if written:
                report.claims_written += 1

    # robots was consulted; record when, so the audit question has an answer.
    checked = robots.last_checked(sources.official_domain)
    if checked is not None:
        sources.robots_last_checked_at = checked
        session.add(sources)

    session.commit()
    service.reverify_company(session, company_id, now=now)
    _record(session, company_id, report, now)
    return report


def _persist_fact(
    session: Session,
    *,
    company: Company,
    fact: extract_module.ExtractedFact,
    source_text: str,
    url: str,
    client: llm.LLM,
    report: IngestReport,
    now: datetime,
) -> bool:
    """One extracted fact, validated, then written as a claim + source.

    A failed validation is still WRITTEN, with `extraction_validated=False`.
    That is deliberate: the claim then verifies to `rejected` and is never
    rendered, but the attempt is visible in the admin view. A silently dropped
    extraction teaches nobody anything about a page that keeps producing bad
    facts.
    """
    if not is_ingestible(SourceType.official, fact.block):
        report.notes.append(f"{fact.block.value}: official material is not ingestible here")
        return False

    text = fact.text.strip()
    if not text:
        return False
    if extract_module.names_a_person(text):
        report.notes.append(f"{fact.block.value}: dropped, names an individual")
        return False

    result = validate_module.validate_extraction(fact.structured, source_text, client=client)
    if result.validated:
        report.facts_validated += 1
    else:
        report.notes.append(f"{fact.block.value}: {result.reason}")

    claim = Claim(
        company_id=company.id,
        block=fact.block,
        text=text,
        structured=fact.structured,
        stance=stance_for(SourceType.official, fact.block),
        first_seen_at=now,
        last_confirmed_at=now,
        ttl_days=ttl_days_for(fact.block) or 3650,
    )
    source = ClaimSource(
        claim_id=claim.id,
        source_type=SourceType.official,
        url=url,
        retrieved_at=now,
        # <=300 chars, and the span that actually supports the fact - never a
        # page copy (§6.8).
        excerpt=(result.evidence or text)[: validate_module.MAX_EXCERPT],
        extraction_validated=result.validated,
        validation_degraded=result.degraded,
        # Publisher, not page: four pages on one host are one source.
        origin_key=_publisher(url),
    )
    service._upsert_claim(session, claim, source)  # noqa: SLF001 — same package
    return True


def _publisher(url: str) -> str:
    from urllib.parse import urlparse

    host = urlparse(url).netloc.lower()
    return f"host:{host}" if host else f"url:{url}"


def _record(session: Session, company_id: uuid.UUID, report: IngestReport, now: datetime) -> None:
    session.add(
        GenerationRun(
            kind="official_ingest",
            company_id=company_id,
            ok=report.claims_written > 0,
            reason="" if report.claims_written else "nothing written",
            offered=report.urls_attempted,
            proposed=report.facts_extracted,
            accepted=report.facts_validated,
            rejections=report.as_rejections(),
            started_at=now,
            finished_at=_utcnow(),
        )
    )
    session.commit()


def purge_takedown(session: Session, takedown_id: uuid.UUID) -> int:
    """Honour a takedown: remove the sources, re-verify, keep the block.

    Deleting the rows is only half of it. Without `blocks_refetch` the next
    nightly run would put everything back, which is not honouring anything —
    so the block stays and `fetcher.fetch` refuses the URL from then on.
    """
    from ..models import Takedown

    row = session.get(Takedown, takedown_id)
    if row is None:
        return 0

    purged = 0
    affected: set[uuid.UUID] = set()
    for source in session.exec(select(ClaimSource).where(ClaimSource.url != None)):  # noqa: E711
        url = source.url or ""
        if row.url and url.rstrip("/") != row.url.rstrip("/"):
            continue
        # The host, not the text: "ey.com" is inside "money.com", and removing one
        # company's pages must not take another's with them.
        if row.domain and not _is_on_domain(urlparse(url).netloc, row.domain):
            continue
        if not row.url and not row.domain:
            continue
        affected.add(source.claim_id)
        session.delete(source)
        purged += 1

    row.actioned_at = _utcnow()
    row.sources_purged = purged
    session.add(row)
    session.commit()

    for claim_id in affected:
        claim = session.get(Claim, claim_id)
        if claim is not None:
            service.reverify_company(session, claim.company_id)

    return purged
