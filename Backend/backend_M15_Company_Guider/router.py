"""M15 — Company Guider · API surface.

Spec: plan_in_depth/M15_Company_Guider.md §7 (API surface)

V1 endpoints only. `/readiness` and `/diff` are V2 (FR-15.26, FR-15.29).
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import date
from functools import lru_cache
from pathlib import Path

from ai_core.db import get_session
from ai_core.dependencies import DependencyRegistry, DependencyStatus
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlmodel import Session, select

from . import service
from .ingest import pipeline
from .models import (
    Company,
    CompanyPage,
    DriveVariant,
    ExperienceSubmission,
    ExperienceSubmissionIn,
    FetchLog,
    GenerationRun,
    IngestReportOut,
    ModelCall,
    OfficialSources,
    OfficialSourcesIn,
    RankedQuestion,
    RatingAggregate,
    RenderedExperience,
    RenderedTalkingPoint,
    Takedown,
    TakedownIn,
)

router = APIRouter(prefix="/v1", tags=["M15 Company Guider"])

#: Repo root, where module.json lives.
_MANIFEST = Path(__file__).resolve().parents[2] / "module.json"


@lru_cache(maxsize=1)
def dependency_registry() -> DependencyRegistry:
    """Upstreams this module can use, from module.json.

    Built once and cached; probe results have their own short TTL, so a
    teammate starting M04 mid-session sees the preparation block appear
    without a restart. A missing manifest is not fatal — the module runs with
    no declared dependencies rather than refusing to boot.
    """
    if not _MANIFEST.exists():
        return DependencyRegistry()
    return DependencyRegistry.from_manifest(_MANIFEST)


class SubmissionAccepted(BaseModel):
    id: uuid.UUID
    flags: list[str]
    queued_for_review: bool


class HelpfulVote(BaseModel):
    candidate_id: uuid.UUID


@router.get("/companies", response_model=list[Company])
def search_companies(
    q: str = Query("", description="name or alias fragment"),
    session: Session = Depends(get_session),
) -> list[Company]:
    """Search with alias resolution."""
    rows = list(session.exec(select(Company)))
    if not q:
        return rows
    needle = q.strip().lower()
    return [
        c
        for c in rows
        if needle in c.canonical_name.lower() or any(needle in a.lower() for a in c.aliases)
    ]


@router.get("/companies/{company_id}/variants", response_model=list[DriveVariant])
def list_variants(
    company_id: uuid.UUID, session: Session = Depends(get_session)
) -> list[DriveVariant]:
    return list(session.exec(select(DriveVariant).where(DriveVariant.company_id == company_id)))


@router.get("/companies/{company_id}/page", response_model=CompanyPage)
def get_page(
    company_id: uuid.UUID,
    variant: uuid.UUID | None = None,
    campus: str = "",
    for_candidate: uuid.UUID | None = None,
    session: Session = Depends(get_session),
) -> CompanyPage:
    deps = dependency_registry()

    # Mastery comes from M04 (Skill Graph Memory), fetched LAZILY: the topics
    # worth asking about are the ones this company's corpus reports, and that
    # is knowable in `service`, not here. When M04 is not running we pass no
    # fetcher at all — the preparation block is omitted rather than faked, and
    # `page.degraded` tells the student which module it needed (§10).
    fetch = None
    if for_candidate is not None and deps.is_available("M04"):
        fetch = _mastery_fetcher(for_candidate)

    page = service.get_company_page(
        session,
        company_id,
        variant_id=variant,
        campus=campus,
        candidate_id=for_candidate,
        mastery_fetch=fetch,
        deps=deps,
    )
    if page is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")
    return page


def _mastery_fetcher(
    candidate_id: uuid.UUID,
) -> Callable[[list[str]], dict[str, float] | None]:
    """Bind the candidate now; `service` supplies the topics once it has them."""

    def fetch(topics: list[str]) -> dict[str, float] | None:
        return _fetch_candidate_mastery(candidate_id, topics)

    return fetch


def _fetch_candidate_mastery(
    candidate_id: uuid.UUID, topics: list[str]
) -> dict[str, float] | None:
    """Per-topic mastery from M04, keyed by the topic label WE asked about.

    Three things this deliberately does not do, each of which was a live bug:

    * **It does not call the endpoint without `concepts`.** M04 resolves the
      labels it is given, so an empty list comes back as an empty map — which
      is indistinguishable from "M04 is up and knows nothing", and was being
      read downstream as "this student scores zero on everything".
    * **It does not return M04's `theta`.** That is a logit on [-4, 4]; every
      consumer here wants a 0–1 scalar, and `1 - theta` on a logit is not one.
      `mastery_p` is the published consumer scalar (M04 §5.3), and it is
      already `None` for anything M04 will not claim.
    * **It does not invent an entry** for a topic M04 could not resolve or has
      never measured. An absent key means "not measured", and every consumer
      degrades on absence rather than on a number (Rule 2).

    Only called when M04 has answered a health probe. Still fails soft: if the
    call errors between the probe and now, the preparation block is omitted
    rather than the page 500-ing. Someone else's outage must not become ours.
    """
    import json
    import os
    import urllib.error
    import urllib.parse
    import urllib.request

    dep = dependency_registry().get("M04")
    if dep is None or not dep.base_url or not topics:
        return None

    query = urllib.parse.urlencode(
        {"candidate": str(candidate_id), "concepts": ",".join(topics)}
    )
    url = f"{dep.base_url.rstrip('/')}/v1/skill-graph/theta?{query}"
    request = urllib.request.Request(url)
    secret = os.getenv("M04_SERVICE_SECRET", "").strip()
    if secret:
        # M04's service endpoints are open when it has no secret configured and
        # 401 when it does. Sending ours when we have one is what keeps this
        # path alive in a deployment that is actually locked down — without it
        # the feature works in dev and silently degrades in production.
        request.add_header("X-Service-Secret", secret)

    try:
        with urllib.request.urlopen(request, timeout=2.0) as response:
            payload = json.loads(response.read())
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None

    measured: dict[str, float] = {}
    for entry in (payload.get("per_topic") or {}).values():
        if not isinstance(entry, dict):
            continue
        label, mastery_p = entry.get("label"), entry.get("mastery_p")
        if label is None or mastery_p is None:
            continue
        measured[str(label)] = float(mastery_p)
    return measured


@router.get("/deps", response_model=list[DependencyStatus], tags=["meta"])
def dependency_health() -> list[DependencyStatus]:
    """Which upstream modules are up, and what breaks when they are not.

    Answers "why is this page thin?" in one request instead of a console dig.
    """
    return dependency_registry().statuses(force=True)


@router.get("/companies/{company_id}/experiences", response_model=list[RenderedExperience])
def list_experiences(
    company_id: uuid.UUID,
    variant: uuid.UUID | None = None,
    session: Session = Depends(get_session),
) -> list[RenderedExperience]:
    page = service.get_company_page(session, company_id, variant_id=variant)
    if page is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")
    return page.experiences


@router.get("/companies/{company_id}/ratings", response_model=list[RatingAggregate])
def list_ratings(
    company_id: uuid.UUID,
    variant: uuid.UUID | None = None,
    session: Session = Depends(get_session),
) -> list[RatingAggregate]:
    page = service.get_company_page(session, company_id, variant_id=variant)
    if page is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")
    return page.ratings


@router.get("/companies/{company_id}/talking-points", response_model=list[RenderedTalkingPoint])
def list_talking_points(
    company_id: uuid.UUID,
    variant: uuid.UUID | None = None,
    session: Session = Depends(get_session),
) -> list[RenderedTalkingPoint]:
    page = service.get_company_page(session, company_id, variant_id=variant)
    if page is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")
    return page.talking_points


@router.get("/companies/{company_id}/questions", response_model=list[RankedQuestion])
def list_questions(
    company_id: uuid.UUID,
    variant: uuid.UUID | None = None,
    ranked_for: uuid.UUID | None = None,
    session: Session = Depends(get_session),
) -> list[RankedQuestion]:
    """Reported questions in §6.9's order, weighted by this candidate's gaps.

    Without `ranked_for` — or with M04 down — the gap term is zero for every
    question and the order falls back to frequency, recency, trust and role
    match. That is a narrower answer, not a fabricated one: we never invent a
    profile in order to look personalised (§17.9).
    """
    deps = dependency_registry()
    fetch = None
    if ranked_for is not None and deps.is_available("M04"):
        fetch = _mastery_fetcher(ranked_for)

    page = service.get_company_page(
        session,
        company_id,
        variant_id=variant,
        candidate_id=ranked_for,
        mastery_fetch=fetch,
        deps=deps,
    )
    if page is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")
    return page.ranked_questions


@router.post("/submissions", response_model=SubmissionAccepted, status_code=status.HTTP_201_CREATED)
def create_submission(
    payload: ExperienceSubmissionIn, session: Session = Depends(get_session)
) -> SubmissionAccepted:
    """Flagged submissions are stored and queued for review, never rejected."""
    if session.get(Company, payload.company_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")
    submission, flags = service.submit_experience(session, payload)
    return SubmissionAccepted(id=submission.id, flags=flags, queued_for_review=bool(flags))


@router.delete("/submissions/{submission_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_submission(submission_id: uuid.UUID, session: Session = Depends(get_session)) -> None:
    """Soft delete; claims are re-verified without it and may drop from
    confirmed to reported (EC-15.13)."""
    if service.delete_submission(session, submission_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "submission not found")


@router.post("/experiences/{submission_id}/helpful", response_model=RenderedExperience)
def mark_helpful(
    submission_id: uuid.UUID, vote: HelpfulVote, session: Session = Depends(get_session)
) -> RenderedExperience:
    submission = service.mark_helpful(session, submission_id, vote.candidate_id)
    if submission is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "submission not found")
    return RenderedExperience(
        submission_id=submission.id,
        candidate_id=None if submission.anonymous else submission.candidate_id,
        outcome=submission.outcome,
        narrative=submission.narrative,
        tip=submission.tip,
        helpful_count=submission.helpful_count,
        submitted_at=submission.submitted_at,
    )


@router.get("/submissions/queue", response_model=list[ExperienceSubmission])
def get_review_queue(session: Session = Depends(get_session)) -> list[ExperienceSubmission]:
    """Review queue for the placement cell or team (§6.7)."""
    return service.review_queue(session)


# ─────────────────────────────────────────────────────────────
#  ADMIN / CURATION
# ─────────────────────────────────────────────────────────────


@router.post(
    "/admin/companies/{company_id}/talking-points/generate",
    response_model=GenerationRun,
    tags=["admin"],
)
def generate_talking_points(
    company_id: uuid.UUID,
    variant: uuid.UUID | None = None,
    session: Session = Depends(get_session),
) -> GenerationRun:
    """Rebuild this company's talking points (§6.6).

    Admin-triggered, never on the student path: §11 budgets one cached call per
    company, not one per page view. The response is the run record — what was
    offered, what came back, and which screen rejected what — because a
    generator that cannot say why it dropped its own output would be held to a
    lower standard than the corpus it draws on.
    """
    if session.get(Company, company_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")
    run = service.regenerate_talking_points(session, company_id, variant_id=variant)
    if run is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")
    return run


@router.get(
    "/admin/companies/{company_id}/official",
    response_model=OfficialSources | None,
    tags=["admin"],
)
def get_official_sources(
    company_id: uuid.UUID, session: Session = Depends(get_session)
) -> OfficialSources | None:
    """The curated URLs for this company (§6.8). `null` when nobody has curated it yet."""
    return session.get(OfficialSources, company_id)


@router.put(
    "/admin/companies/{company_id}/official",
    response_model=OfficialSources,
    tags=["admin"],
)
def put_official_sources(
    company_id: uuid.UUID,
    payload: OfficialSourcesIn,
    session: Session = Depends(get_session),
) -> OfficialSources:
    """Curate this company's official sources — five minutes of human work.

    §6.8 and AC-15.15: this is the highest-certainty work in the module. It
    needs no students, no corpus and no model, and it is what stops a new
    company page from being blank.
    """
    if session.get(Company, company_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")

    row = session.get(OfficialSources, company_id) or OfficialSources(company_id=company_id)
    for name, value in payload.model_dump().items():
        setattr(row, name, value)
    row.curated_at = date.today()
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


@router.post(
    "/admin/companies/{company_id}/official/fetch",
    response_model=IngestReportOut,
    tags=["admin"],
)
def fetch_official_sources(
    company_id: uuid.UUID, session: Session = Depends(get_session)
) -> IngestReportOut:
    """Robots-checked refresh of this company's official sources (§6.8).

    Every refusal along the way is reported rather than swallowed: a page
    blocked by robots.txt, a domain that has used its daily quota, a number the
    validator could not find on the page. A curation screen that only showed
    successes would make a silently failing source look like a thin company.
    """
    if session.get(Company, company_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")

    report = pipeline.ingest_company(session, company_id)
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")
    return IngestReportOut(**vars(report))


@router.post("/admin/takedown", response_model=Takedown, tags=["admin"])
def create_takedown(payload: TakedownIn, session: Session = Depends(get_session)) -> Takedown:
    """Accept a correction or removal request and honour it (§6.8).

    The block on re-fetching is the part that makes this real: deleting the
    rows alone would be undone by the next nightly run.
    """
    if not payload.url and not payload.domain:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "url or domain is required")

    row = Takedown(
        company_id=payload.company_id,
        url=payload.url,
        domain=payload.domain,
        requester=payload.requester,
        reason=payload.reason,
    )
    session.add(row)
    session.commit()
    session.refresh(row)

    if payload.action_now:
        pipeline.purge_takedown(session, row.id)
        session.refresh(row)
    return row


@router.get("/admin/fetch-log", response_model=list[FetchLog], tags=["admin"])
def get_fetch_log(
    domain: str = Query("", description="filter by domain"),
    limit: int = Query(100, le=1000),
    session: Session = Depends(get_session),
) -> list[FetchLog]:
    """Every outbound request, including the ones we refused to make (§6.8).

    This is how "did we honour robots.txt and the rate limit" becomes a query
    instead of a promise.
    """
    stmt = select(FetchLog).order_by(FetchLog.fetched_at.desc()).limit(limit)  # type: ignore[attr-defined]
    if domain:
        stmt = stmt.where(FetchLog.domain == domain)
    return list(session.exec(stmt))


@router.get("/admin/model-calls", response_model=list[ModelCall], tags=["admin"])
def list_model_calls(
    limit: int = Query(50, le=500),
    session: Session = Depends(get_session),
) -> list[ModelCall]:
    """What generation has cost, per call (§11).

    A budget you cannot measure is a wish. `cached_in` is here specifically so
    a prompt cache that has stopped working is visible rather than merely
    expensive — caching fails silently by design.
    """
    rows = session.exec(select(ModelCall).order_by(ModelCall.created_at.desc()).limit(limit))  # type: ignore[attr-defined]
    return list(rows)
