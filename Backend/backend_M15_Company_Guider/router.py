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

from ai_core import service as platform_service
from ai_core.db import get_session
from ai_core.dependencies import DependencyRegistry, DependencyStatus
from ai_core.guard import candidate_guard, identity_headers, require_candidate, require_role
from ai_core.identity import Principal, Role
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, create_model
from sqlalchemy import func, or_
from sqlmodel import Session, select

from . import service
from .ingest import pipeline
from .models import (
    BlockKind,
    Claim,
    ClaimReport,
    Company,
    CompanyListItem,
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
    PreparationCoverage,
    RankedQuestion,
    RatingAggregate,
    RenderedExperience,
    RenderedTalkingPoint,
    ReportReason,
    Takedown,
    TakedownIn,
    VerificationState,
)

#: The query parameters that name a student here. `for_candidate` and
#: `ranked_for` are M15's own names for one, so the guard is told them
#: (Platform_Core v0.11.0 reads a student named in the query).
STUDENT_QUERY = ("candidate_id", "candidate", "for_candidate", "ranked_for")

guard = candidate_guard(query=STUDENT_QUERY)
#: Who may ask, on the ROUTER, so a route nobody has written yet is covered.
#: A route whose BODY names a student checks it in the handler.
router = APIRouter(prefix="/v1", tags=["M15 Company Guider"], dependencies=[Depends(guard)])

#: The placement cell's routes: the review queue, reported facts, curation,
#: takedowns, the cost log. They name no student, so the guard above let them
#: through — and until 2026-10-02 any student could rewrite a company's
#: official sources, fire a crawl from the institution's IP, or accept their own
#: flagged submission. `lib/staff.ts` in the frontend said so of itself: it hid
#: the affordance and closed nothing. Platform_Core's `require_role` (v0.12.0)
#: closes it. Read-only transparency — the official sources a fact came from
#: and the fetch log — stays open on purpose: that is the student's view.
placement_staff = require_role(Role.placement_officer, Role.admin)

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


def _initials(name: str) -> str:
    """"Tata Consultancy Services" -> "tcs": how students write it. A one-word name has none."""
    words = [w for w in (part.strip("().,&") for part in name.lower().split()) if w]
    return "".join(w[0] for w in words) if len(words) > 1 else ""


@router.get("/companies", response_model=list[CompanyListItem])
def search_companies(
    q: str = Query("", description="name or alias fragment"),
    session: Session = Depends(get_session),
) -> list[CompanyListItem]:
    """Search with alias resolution, carrying each company's report count.

    The count is additive and deliberate: the list screen's whole advantage is
    that it can show how much evidence exists on a company BEFORE the student
    opens it, and it could not, because this endpoint returned the bare table
    row (§8, and the search page's own docblock).

    Counted in one grouped query rather than per row — nineteen companies on the
    seed database is nothing, but this endpoint is also what the command palette
    calls on every keystroke.
    """
    rows = list(session.exec(select(Company)))
    if q:
        needle = q.strip().lower()
        rows = [
            c
            for c in rows
            if needle in c.canonical_name.lower()
            or any(needle in a.lower() for a in c.aliases)
            or (len(needle) >= 2 and _initials(c.canonical_name).startswith(needle))
        ]

    counts = dict(
        session.exec(
            select(ExperienceSubmission.company_id, func.count())
            .where(ExperienceSubmission.deleted_at.is_(None))
            # The page's own count: a flagged report is not on it until somebody has read it.
            .where(
                or_(
                    ExperienceSubmission.verification_plausible.is_(True),
                    ExperienceSubmission.verification_reviewed_by_human.is_(True),
                )
            )
            .group_by(ExperienceSubmission.company_id)
        ).all()
    )

    # Most reported first: the page opens on the top of this list under that heading.
    rows.sort(key=lambda c: (-counts.get(c.id, 0), c.canonical_name.lower()))
    return [
        CompanyListItem(
            id=c.id,
            canonical_name=c.canonical_name,
            aliases=c.aliases,
            sector=c.sector,
            size_band=c.size_band,
            hq=c.hq,
            report_count=counts.get(c.id, 0),
        )
        for c in rows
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


def _fetch_candidate_mastery(candidate_id: uuid.UUID, topics: list[str]) -> dict[str, float] | None:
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
    import urllib.error
    import urllib.parse
    import urllib.request

    dep = dependency_registry().get("M04")
    if dep is None or not dep.base_url or not topics:
        return None

    query = urllib.parse.urlencode({"candidate": str(candidate_id), "concepts": ",".join(topics)})
    url = f"{dep.base_url.rstrip('/')}/v1/skill-graph/theta?{query}"
    # M04 answers its theta route only for the student it is about (its
    # guard reads the query since Platform_Core v0.11.0), so the student this
    # page is for is forwarded — the secret says M15 is asking, the headers
    # say on whose behalf. Without them the preparation block silently
    # disappears the day M04 is locked down.
    # The secret is Platform_Core's (`ai_core.service`, v0.12.0) and is always
    # sent: M04's service routes are never open now, and with nothing
    # configured every module on one machine shares the machine secret.
    request = urllib.request.Request(
        url, headers={**identity_headers(candidate_id), **platform_service.headers()}
    )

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


@router.post(
    "/companies/{company_id}/page/refresh",
    response_model=CompanyPage,
    dependencies=[Depends(placement_staff)],
)
def refresh_page(
    company_id: uuid.UUID,
    variant: uuid.UUID | None = None,
    campus: str = "",
    session: Session = Depends(get_session),
) -> CompanyPage:
    """Force re-assembly (§7).

    Assembly is already computed per request rather than cached in a table, so
    what this actually forces is **re-verification**: corroboration counts,
    promotion and staleness are re-derived from the corpus as it stands now.
    That is the operation someone reaches for after importing an archive or
    resolving a correction, and doing it by hand in a shell is how a page
    stays stale for a week.
    """
    if session.get(Company, company_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")
    service.reverify_company(session, company_id)
    page = service.get_company_page(
        session, company_id, variant_id=variant, campus=campus, deps=dependency_registry()
    )
    if page is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")
    return page


@router.get("/companies/{company_id}/preparation", response_model=PreparationCoverage | None)
def get_preparation(
    company_id: uuid.UUID,
    for_candidate: uuid.UUID,
    variant: uuid.UUID | None = None,
    session: Session = Depends(get_session),
) -> PreparationCoverage | None:
    """This student's coverage against this drive (§7, FR-15.11).

    `null` rather than an empty shape when M04 is down, the corpus is too thin
    to compare against, or M04 has measured none of these topics — three
    different reasons for the same honest answer, and `GET /page` carries the
    one that applies in `degraded`.
    """
    deps = dependency_registry()
    fetch = _mastery_fetcher(for_candidate) if deps.is_available("M04") else None
    page = service.get_company_page(
        session,
        company_id,
        variant_id=variant,
        candidate_id=for_candidate,
        mastery_fetch=fetch,
        deps=deps,
    )
    if page is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")
    return page.preparation


class HandoffRequest(BaseModel):
    for_candidate: uuid.UUID | None = None
    days: int | None = None


@router.post("/companies/{company_id}/prep-plan", tags=["handoff"])
def prep_plan(
    company_id: uuid.UUID,
    payload: HandoffRequest,
    variant: uuid.UUID | None = None,
    session: Session = Depends(get_session),
    principal: Principal | None = Depends(guard),
) -> dict:
    """FR-15.12 — a plan config, handed to M16. We never call M16."""
    return _handoff(session, company_id, "prep_plan", payload, variant, principal)


@router.post("/companies/{company_id}/mock", tags=["handoff"])
def mock(
    company_id: uuid.UUID,
    payload: HandoffRequest,
    variant: uuid.UUID | None = None,
    session: Session = Depends(get_session),
    principal: Principal | None = Depends(guard),
) -> dict:
    """FR-15.12 — a mock configured to this company's reported format, for M06."""
    return _handoff(session, company_id, "mock", payload, variant, principal)


@router.post("/companies/{company_id}/drill", tags=["handoff"])
def drill(
    company_id: uuid.UUID,
    payload: HandoffRequest,
    variant: uuid.UUID | None = None,
    session: Session = Depends(get_session),
    principal: Principal | None = Depends(guard),
) -> dict:
    """FR-15.12 — topic-matched practice, for M05."""
    return _handoff(session, company_id, "drill", payload, variant, principal)


def _handoff(
    session: Session,
    company_id: uuid.UUID,
    kind: str,
    payload: HandoffRequest,
    variant: uuid.UUID | None,
    principal: Principal | None = None,
) -> dict:
    """One implementation behind three verbs.

    The receiving module is named in the response whether or not it is
    running. M15 hands over; it does not dispatch — so a student gets the
    config and the sentence saying which module would have run it, rather than
    a button that looked live and did nothing (§17.11).
    """
    if payload.for_candidate is not None:
        require_candidate(principal, payload.for_candidate)
    deps = dependency_registry()
    fetch = (
        _mastery_fetcher(payload.for_candidate)
        if payload.for_candidate is not None and deps.is_available("M04")
        else None
    )
    config = service.build_handoff(
        session,
        company_id,
        kind=kind,
        candidate_id=payload.for_candidate,
        days=payload.days,
        variant_id=variant,
        mastery_fetch=fetch,
        deps=deps,
    )
    if config is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")

    target = config["module"]
    available = deps.is_available(target)
    return {
        "handoff": config,
        "target_module": target,
        "target_available": available,
        # Rule 1: the wait, or the absence, always has a name.
        "note": None
        if available
        else f"{target} is not running — this config is ready for it when it is",
    }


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
    payload: ExperienceSubmissionIn,
    session: Session = Depends(get_session),
    principal: Principal | None = Depends(guard),
) -> SubmissionAccepted:
    """Flagged submissions are stored and queued for review, never rejected."""
    require_candidate(principal, payload.candidate_id)
    if session.get(Company, payload.company_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")
    submission, flags = service.submit_experience(session, payload)
    return SubmissionAccepted(id=submission.id, flags=flags, queued_for_review=bool(flags))


@router.delete(
    "/submissions/{submission_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
)
def delete_submission(
    submission_id: uuid.UUID,
    session: Session = Depends(get_session),
    principal: Principal | None = Depends(guard),
) -> None:
    """Soft delete; claims are re-verified without it and may drop from
    confirmed to reported (EC-15.13). Only by the student who wrote it."""
    existing = session.get(ExperienceSubmission, submission_id)
    if existing is not None:
        require_candidate(principal, existing.candidate_id)
    if service.delete_submission(session, submission_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "submission not found")


@router.delete("/submissions/candidate/{candidate_id}", tags=["rights"])
def erase_candidate(
    candidate_id: uuid.UUID,
    session: Session = Depends(get_session),
    principal: Principal | None = Depends(guard),
) -> dict:
    """Erase what this student gave: reports, votes and corrections. Theirs or an admin's to ask."""
    require_candidate(principal, candidate_id)
    return {
        "erased": str(candidate_id),
        "removed": service.erase_candidate(session, candidate_id),
    }


@router.post("/experiences/{submission_id}/helpful", response_model=RenderedExperience)
def mark_helpful(
    submission_id: uuid.UUID,
    vote: HelpfulVote,
    session: Session = Depends(get_session),
    principal: Principal | None = Depends(guard),
) -> RenderedExperience:
    require_candidate(principal, vote.candidate_id)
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
        drive_date=submission.drive_date,
    )


#: A submission as the reviewer sees it: every field of the row, read from the
#: model rather than restated, except that `candidate_id` may be absent.
QueuedSubmission = create_model(
    "QueuedSubmission",
    **{
        name: (field.annotation, ...)
        for name, field in ExperienceSubmission.model_fields.items()
        if name != "candidate_id"
    },
    candidate_id=(uuid.UUID | None, None),
)


def _for_reviewer(row: ExperienceSubmission) -> QueuedSubmission:
    """A report as a reviewer may see it: without its author when it is anonymous."""
    return QueuedSubmission(
        **{**row.model_dump(), "candidate_id": None if row.anonymous else row.candidate_id}
    )


@router.get(
    "/submissions/queue",
    response_model=list[QueuedSubmission],
    dependencies=[Depends(placement_staff)],
)
def get_review_queue(session: Session = Depends(get_session)) -> list[QueuedSubmission]:
    """Review queue for the placement cell or team (§6.7).

    An anonymous submission is reviewed without its author. The model says so
    of `candidate_id` — *"stored, but never rendered when anonymous"* — and the
    queue used to send the whole row, author included, to the reviewer's
    browser. Judging whether a narrative is fit to publish does not need to
    know who wrote it.
    """
    return [_for_reviewer(row) for row in service.review_queue(session)]


@router.get("/submissions/mine", response_model=list[ExperienceSubmission])
def my_submissions(
    candidate_id: uuid.UUID,
    session: Session = Depends(get_session),
) -> list[ExperienceSubmission]:
    """What this student has contributed (§7).

    The corpus asks students to give before it gives back, so it owes them a
    view of what they gave — and a deletion they can find without support.
    """
    return service.submissions_for_candidate(session, candidate_id)


class SubmissionReview(BaseModel):
    accepted: bool
    note: str = ""


@router.post(
    "/submissions/{submission_id}/review",
    response_model=QueuedSubmission | None,
    dependencies=[Depends(placement_staff)],
)
def review_submission(
    submission_id: uuid.UUID,
    payload: SubmissionReview,
    session: Session = Depends(get_session),
) -> QueuedSubmission | None:
    """Close a queued submission (§6.7).

    Rejecting withdraws the evidence and re-verifies every claim it supported,
    so a submission that failed review stops propping up a corroboration count
    it should never have contributed to. The response is the row after the
    fact; `null` when a rejection soft-deleted it.
    """
    if session.get(ExperienceSubmission, submission_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "submission not found")
    row = service.review_submission(
        session, submission_id, accepted=payload.accepted, note=payload.note
    )
    # The queue leaves the author out of an anonymous report; so does the answer to a decision.
    return None if row is None else _for_reviewer(row)


# ─────────────────────────────────────────────────────────────
#  CLAIMS AND THE CORRECTION PATH  (FR-15.14)
# ─────────────────────────────────────────────────────────────


@router.get("/companies/{company_id}/claims", response_model=list[Claim])
def list_claims(
    company_id: uuid.UUID,
    block: BlockKind | None = None,
    state: VerificationState | None = None,
    variant: uuid.UUID | None = None,
    session: Session = Depends(get_session),
) -> list[Claim]:
    """The corpus behind the page (§7) — what a fact block is assembled from."""
    return service.claims_for_company(
        session, company_id, block=block, state=state, variant_id=variant
    )


class ClaimReportIn(BaseModel):
    reason: ReportReason = ReportReason.other
    note: str = ""
    candidate_id: uuid.UUID | None = None


@router.post(
    "/claims/{claim_id}/report",
    response_model=ClaimReport,
    status_code=status.HTTP_201_CREATED,
)
def report_claim(
    claim_id: uuid.UUID,
    payload: ClaimReportIn,
    session: Session = Depends(get_session),
    principal: Principal | None = Depends(guard),
) -> ClaimReport:
    """ "Something wrong?" (FR-15.14).

    Recording a report does not move the claim. One account against the eight
    a claim already rests on is evidence about that student's round, not about
    the company, and a single report demoting a corroborated fact would hand
    any reader an edit button on everybody else's page. It queues a human, and
    the student is told that is what happened.
    """
    if payload.candidate_id is not None:
        require_candidate(principal, payload.candidate_id)
    report = service.report_claim(
        session,
        claim_id,
        reason=payload.reason,
        note=payload.note,
        candidate_id=payload.candidate_id,
    )
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "claim not found")
    return report


@router.get(
    "/admin/claim-reports",
    response_model=list[ClaimReport],
    tags=["admin"],
    dependencies=[Depends(placement_staff)],
)
def list_claim_reports(
    include_reviewed: bool = False,
    session: Session = Depends(get_session),
) -> list[ClaimReport]:
    """A correction path with no queue behind it is a suggestion box."""
    return service.claim_report_queue(session, include_reviewed=include_reviewed)


class ClaimReportResolution(BaseModel):
    upheld: bool
    resolution: str = ""
    reviewed_by: str = ""


@router.post(
    "/admin/claim-reports/{report_id}/resolve",
    response_model=ClaimReport,
    tags=["admin"],
    dependencies=[Depends(placement_staff)],
)
def resolve_claim_report(
    report_id: uuid.UUID,
    payload: ClaimReportResolution,
    session: Session = Depends(get_session),
) -> ClaimReport:
    """Upholding marks the claim contested, never deleted — the page then
    shows both accounts, which is what §6.4 does with every disagreement.
    Removal is the takedown path and a different decision."""
    report = service.resolve_claim_report(
        session,
        report_id,
        upheld=payload.upheld,
        resolution=payload.resolution,
        reviewed_by=payload.reviewed_by,
    )
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "report not found")
    return report


# ─────────────────────────────────────────────────────────────
#  ADMIN / CURATION
# ─────────────────────────────────────────────────────────────


@router.post(
    "/admin/companies/{company_id}/talking-points/generate",
    response_model=GenerationRun,
    tags=["admin"],
    dependencies=[Depends(placement_staff)],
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
    dependencies=[Depends(placement_staff)],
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
    dependencies=[Depends(placement_staff)],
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


@router.post(
    "/admin/takedown",
    response_model=Takedown,
    tags=["admin"],
    dependencies=[Depends(placement_staff)],
)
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


@router.get(
    "/admin/model-calls",
    response_model=list[ModelCall],
    tags=["admin"],
    dependencies=[Depends(placement_staff)],
)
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
