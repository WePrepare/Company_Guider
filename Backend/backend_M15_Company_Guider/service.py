"""M15 — Company Guider · orchestration over the database.

Spec: plan_in_depth/M15_Company_Guider.md §6

Pure logic lives in trust.py / verification.py / submissions.py / assembly.py so
it is testable without a database. This module is the thin layer that reads and
writes rows around it.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime

from ai_core.dependencies import DependencyRegistry
from sqlmodel import Session, select

from . import assembly, verification
from . import submissions as subs
from .models import (
    Claim,
    ClaimSource,
    Company,
    CompanyPage,
    DriveVariant,
    ExperienceHelpfulVote,
    ExperienceSubmission,
    ExperienceSubmissionIn,
    SubmittedRound,
    TalkingPoint,
)


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _aware(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


# ─────────────────────────────────────────────────────────────
#  READ HELPERS
# ─────────────────────────────────────────────────────────────


def _claims_for(
    session: Session, company_id: uuid.UUID, variant_id: uuid.UUID | None
) -> list[Claim]:
    stmt = select(Claim).where(Claim.company_id == company_id)
    if variant_id is not None:
        stmt = stmt.where(Claim.drive_variant_id == variant_id)
    return list(session.exec(stmt))


def _sources_by_claim(
    session: Session, claim_ids: Sequence[uuid.UUID]
) -> dict[uuid.UUID, list[ClaimSource]]:
    out: dict[uuid.UUID, list[ClaimSource]] = defaultdict(list)
    if not claim_ids:
        return out
    stmt = select(ClaimSource).where(ClaimSource.claim_id.in_(list(claim_ids)))  # type: ignore[attr-defined]
    for source in session.exec(stmt):
        out[source.claim_id].append(source)
    return out


def _submissions_for(
    session: Session, company_id: uuid.UUID, variant_id: uuid.UUID | None
) -> list[ExperienceSubmission]:
    stmt = select(ExperienceSubmission).where(
        ExperienceSubmission.company_id == company_id,
        ExperienceSubmission.deleted_at == None,  # noqa: E711 — SQL NULL check
    )
    if variant_id is not None:
        stmt = stmt.where(ExperienceSubmission.drive_variant_id == variant_id)
    return list(session.exec(stmt))


def _rounds_by_submission(
    session: Session, submission_ids: Sequence[uuid.UUID]
) -> dict[uuid.UUID, list[SubmittedRound]]:
    out: dict[uuid.UUID, list[SubmittedRound]] = defaultdict(list)
    if not submission_ids:
        return out
    stmt = select(SubmittedRound).where(SubmittedRound.submission_id.in_(list(submission_ids)))  # type: ignore[attr-defined]
    for row in session.exec(stmt):
        out[row.submission_id].append(row)
    return out


# ─────────────────────────────────────────────────────────────
#  VERIFICATION
# ─────────────────────────────────────────────────────────────


def reverify_company(
    session: Session, company_id: uuid.UUID, now: datetime | None = None
) -> list[Claim]:
    """Re-run the promotion rule over every claim for a company.

    Called after any evidence change — a new submission, or a deletion that may
    drop a claim from `confirmed` back to `reported` (EC-15.13).
    """
    now = now or _utcnow()
    claims = _claims_for(session, company_id, None)
    sources = _sources_by_claim(session, [c.id for c in claims])

    live_submission_ids = {
        s.id
        for s in session.exec(
            select(ExperienceSubmission).where(
                ExperienceSubmission.company_id == company_id,
                ExperienceSubmission.deleted_at == None,  # noqa: E711
            )
        )
    }

    for claim in claims:
        usable = [
            s
            for s in sources.get(claim.id, [])
            if s.submission_id is None or s.submission_id in live_submission_ids
        ]
        contradicting_claims = verification.find_contradictions(claim, claims)
        contradicting_sources = [
            s for peer in contradicting_claims for s in sources.get(peer.id, [])
        ]
        result = verification.verify(claim, usable, contradicting_sources, now=now)
        verification.apply(claim, result)
        session.add(claim)

    session.commit()
    return claims


# ─────────────────────────────────────────────────────────────
#  SUBMISSIONS
# ─────────────────────────────────────────────────────────────


def submit_experience(
    session: Session, payload: ExperienceSubmissionIn
) -> tuple[ExperienceSubmission, list[str]]:
    """Run the submission pipeline and persist. Flagged submissions are stored
    and queued for review, never auto-rejected (§6.7)."""
    existing = list(
        session.exec(
            select(ExperienceSubmission).where(
                ExperienceSubmission.company_id == payload.company_id
            )
        )
    )
    peer_shapes: list[tuple[str, ...]] = []
    if payload.drive_id is not None:
        peers = [s for s in existing if s.drive_id == payload.drive_id and s.deleted_at is None]
        rounds = _rounds_by_submission(session, [p.id for p in peers])
        peer_shapes = [
            tuple(r.kind.value for r in sorted(rounds.get(p.id, []), key=lambda r: r.index))
            for p in peers
        ]
        peer_shapes = [shape for shape in peer_shapes if shape]

    flags, consistency, duplicate = subs.verify_submission(payload, existing, peer_shapes)

    if duplicate is not None:
        # Same candidate + company + drive_date is an update, not an insert.
        _purge_submission_evidence(session, duplicate.id)
        session.delete(duplicate)
        session.commit()

    submission, rounds = subs.to_rows(payload, flags, consistency)
    session.add(submission)
    for row in rounds:
        session.add(row)
    session.commit()

    for claim, source in subs.extract_claims(submission, rounds):
        _upsert_claim(session, claim, source)
    session.commit()

    reverify_company(session, payload.company_id)
    session.refresh(submission)
    return submission, flags


def _upsert_claim(session: Session, claim: Claim, source: ClaimSource) -> Claim:
    """Attach the source to an existing identical claim, or create a new one.

    Identity is (company, variant, block, normalised text). This is what turns a
    second independent report into a corroboration rather than a duplicate row.
    """
    existing = session.exec(
        select(Claim).where(
            Claim.company_id == claim.company_id,
            Claim.drive_variant_id == claim.drive_variant_id,
            Claim.block == claim.block,
            Claim.text == claim.text,
        )
    ).first()

    if existing is None:
        session.add(claim)
        session.add(source)
        return claim

    source.claim_id = existing.id
    session.add(source)
    if _aware(source.retrieved_at) > _aware(existing.last_confirmed_at):
        existing.last_confirmed_at = source.retrieved_at
        session.add(existing)
    return existing


def _purge_submission_evidence(session: Session, submission_id: uuid.UUID) -> None:
    for source in session.exec(
        select(ClaimSource).where(ClaimSource.submission_id == submission_id)
    ):
        session.delete(source)
    for row in session.exec(
        select(SubmittedRound).where(SubmittedRound.submission_id == submission_id)
    ):
        session.delete(row)


def delete_submission(session: Session, submission_id: uuid.UUID) -> ExperienceSubmission | None:
    """Soft delete, then re-verify.

    A claim confirmed by two reports drops back to `reported` when one is
    removed, and the deleted narrative and ratings disappear from every
    aggregate (EC-15.13).
    """
    submission = session.get(ExperienceSubmission, submission_id)
    if submission is None:
        return None
    submission.deleted_at = _utcnow()
    session.add(submission)
    session.commit()
    reverify_company(session, submission.company_id)
    session.refresh(submission)
    return submission


def mark_helpful(
    session: Session, submission_id: uuid.UUID, candidate_id: uuid.UUID
) -> ExperienceSubmission | None:
    """One vote per candidate, idempotent (EC-15.24).

    Helpfulness orders experience cards and nothing else — it never feeds the
    promotion rule (§16.7).
    """
    submission = session.get(ExperienceSubmission, submission_id)
    if submission is None or submission.deleted_at is not None:
        return None
    existing = session.get(ExperienceHelpfulVote, (submission_id, candidate_id))
    if existing is not None:
        return submission
    session.add(ExperienceHelpfulVote(submission_id=submission_id, candidate_id=candidate_id))
    submission.helpful_count += 1
    session.add(submission)
    session.commit()
    session.refresh(submission)
    return submission


# ─────────────────────────────────────────────────────────────
#  THE PAGE
# ─────────────────────────────────────────────────────────────


def get_company_page(
    session: Session,
    company_id: uuid.UUID,
    variant_id: uuid.UUID | None = None,
    campus: str = "",
    candidate_id: uuid.UUID | None = None,
    candidate_theta: Mapping[str, float] | None = None,
    deps: DependencyRegistry | None = None,
    now: datetime | None = None,
) -> CompanyPage | None:
    company = session.get(Company, company_id)
    if company is None:
        return None

    variant = session.get(DriveVariant, variant_id) if variant_id else None
    claims = _claims_for(session, company_id, variant_id)
    sources = _sources_by_claim(session, [c.id for c in claims])
    submission_rows = _submissions_for(session, company_id, variant_id)
    rounds = _rounds_by_submission(session, [s.id for s in submission_rows])

    tp_stmt = select(TalkingPoint).where(TalkingPoint.company_id == company_id)
    if variant_id is not None:
        tp_stmt = tp_stmt.where(TalkingPoint.drive_variant_id == variant_id)
    talking_points = list(session.exec(tp_stmt))

    return assembly.assemble_page(
        company=company,
        claims=claims,
        sources_by_claim=sources,
        submissions=submission_rows,
        rounds_by_submission=rounds,
        talking_points=talking_points,
        variant=variant,
        campus=campus,
        candidate_id=candidate_id,
        candidate_theta=candidate_theta,
        degraded=deps.degraded() if deps else (),
        now=now,
    )


def review_queue(session: Session) -> list[ExperienceSubmission]:
    """Flagged submissions awaiting a human (§6.7)."""
    rows = session.exec(
        select(ExperienceSubmission).where(
            ExperienceSubmission.verification_reviewed_by_human == False,  # noqa: E712
            ExperienceSubmission.deleted_at == None,  # noqa: E711
        )
    )
    return [r for r in rows if r.verification_flags]
