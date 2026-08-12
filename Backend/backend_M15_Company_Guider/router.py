"""M15 — Company Guider · API surface.

Spec: plan_in_depth/M15_Company_Guider.md §7 (API surface)

V1 endpoints only. `/readiness` and `/diff` are V2 (FR-15.26, FR-15.29).
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlmodel import Session, select

from core.db import get_session

from . import service
from .models import (
    Company,
    CompanyPage,
    DriveVariant,
    ExperienceSubmission,
    ExperienceSubmissionIn,
    RatingAggregate,
    RenderedExperience,
    RenderedTalkingPoint,
)

router = APIRouter(prefix="/v1", tags=["M15 Company Guider"])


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
    # candidate_theta comes from M4 (Skill Graph Memory). Until M4 exists the
    # preparation block is omitted rather than faked — see §10's failure table.
    page = service.get_company_page(
        session,
        company_id,
        variant_id=variant,
        campus=campus,
        candidate_id=for_candidate,
        candidate_theta=None,
    )
    if page is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "company not found")
    return page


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
