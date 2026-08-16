"""M15 — Company Guider · orchestration over the database.

Spec: plan_in_depth/M15_Company_Guider.md §6

Pure logic lives in trust.py / verification.py / submissions.py / assembly.py so
it is testable without a database. This module is the thin layer that reads and
writes rows around it.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime

from ai_core.dependencies import DependencyRegistry
from sqlmodel import Session, select

from . import assembly, llm, talking_points, verification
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
    GenerationRun,
    ModelCall,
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
    candidate_mastery: Mapping[str, float] | None = None,
    mastery_fetch: Callable[[list[str]], Mapping[str, float] | None] | None = None,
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

    # The topics worth asking M04 about are the ones this corpus actually
    # reports, which is knowable here and not in the router. Asking for none —
    # the previous behaviour — returns an empty map that reads exactly like a
    # measured zero on every topic. Tests pass `candidate_mastery` directly and
    # never take this branch.
    if candidate_mastery is None and mastery_fetch is not None:
        candidate_mastery = mastery_fetch(sorted(assembly.topic_frequencies(claims)))

    tp_stmt = select(TalkingPoint).where(TalkingPoint.company_id == company_id)
    if variant_id is not None:
        tp_stmt = tp_stmt.where(TalkingPoint.drive_variant_id == variant_id)
    # NOT `talking_points`: that name is the generation module, imported above.
    stored_points = list(session.exec(tp_stmt))

    page = assembly.assemble_page(
        company=company,
        claims=claims,
        sources_by_claim=sources,
        submissions=submission_rows,
        rounds_by_submission=rounds,
        talking_points=stored_points,
        variant=variant,
        campus=campus,
        candidate_id=candidate_id,
        candidate_mastery=candidate_mastery,
        degraded=deps.degraded() if deps else (),
        now=now,
    )

    # No model access is the same situation as a missing upstream module: an
    # input we do not have, a feature we therefore do not show, and a sentence
    # saying so. Only reported when the block is actually empty — points
    # generated while a key WAS configured are not degraded just because the
    # key has since gone away.
    if not page.talking_points:
        page.degraded.extend(llm.degraded_features())

    return page


# ─────────────────────────────────────────────────────────────
#  GENERATION  (§6.6 — the one generated block in V1)
# ─────────────────────────────────────────────────────────────


def record_model_call(
    session: Session, result: llm.LLMResult, company_id: uuid.UUID | None = None
) -> ModelCall:
    """Persist one call's tokens and bill (§11, master plan §46.1)."""
    row = ModelCall(
        job=result.job,
        model=result.model,
        company_id=company_id,
        ok=result.ok,
        reason=result.reason,
        tokens_in=result.tokens_in,
        tokens_out=result.tokens_out,
        cached_in=result.cached_in,
        cache_write=result.cache_write,
        cost_inr=result.cost_inr,
        latency_ms=result.latency_ms,
    )
    session.add(row)
    return row


def regenerate_talking_points(
    session: Session,
    company_id: uuid.UUID,
    variant_id: uuid.UUID | None = None,
    now: datetime | None = None,
) -> GenerationRun | None:
    """Rebuild this company's talking points (§6.6).

    Never called from a request path. §11 budgets one cached call per company,
    not one per student, so this runs from the admin endpoint or the nightly
    job — a page load must never wait six seconds behind a model.

    Returns the run record, which says what was offered, what came back and
    what was rejected by which screen. A run that generated nothing is still
    recorded: "we tried and the corpus was too thin" and "nobody ever ran it"
    are different states and the difference matters when a page looks empty.
    """
    now = now or _utcnow()
    company = session.get(Company, company_id)
    if company is None:
        return None

    run = GenerationRun(
        kind="talking_points",
        company_id=company_id,
        drive_variant_id=variant_id,
        started_at=now,
    )

    claims = _claims_for(session, company_id, variant_id)
    prompt_claims = talking_points.select_prompt_claims(claims, now)
    grounding_claims = talking_points.select_grounding_claims(claims, now)
    run.offered = len(grounding_claims)

    def _finish(ok: bool, reason: str = "") -> GenerationRun:
        run.ok = ok
        run.reason = reason
        run.finished_at = _utcnow()
        session.add(run)
        session.commit()
        session.refresh(run)
        return run

    # A page with two facts on it does not get coaching invented on top of it.
    if len(grounding_claims) < talking_points.MIN_GROUNDING_CLAIMS:
        return _finish(False, "insufficient_grounding")
    if not prompt_claims:
        return _finish(False, "no_reported_questions")

    client = llm.get_llm()
    result = client.structured(
        job=llm.JOB_TALKING_POINTS,
        system=talking_points.SYSTEM_PROMPT,
        user=talking_points.build_user_prompt(company, prompt_claims, grounding_claims),
        schema=talking_points.build_schema(prompt_claims, grounding_claims),
        max_tokens=talking_points.MAX_OUTPUT_TOKENS,
    )
    record_model_call(session, result, company_id=company_id)
    run.model = result.model

    if not result.ok or result.data is None:
        return _finish(False, result.reason or "no response")

    outcome = talking_points.validate_proposal(
        result.data,
        company,
        prompt_claims,
        grounding_claims,
        drive_variant_id=variant_id,
        model=result.model,
        now=now,
    )

    # Replace wholesale. A talking point is a view of the corpus at a moment;
    # merging old and new would leave points grounded on evidence that has
    # since been contradicted or withdrawn.
    stmt = select(TalkingPoint).where(TalkingPoint.company_id == company_id)
    if variant_id is not None:
        stmt = stmt.where(TalkingPoint.drive_variant_id == variant_id)
    for existing in session.exec(stmt):
        session.delete(existing)

    for point in outcome.points:
        session.add(point)

    run.proposed = outcome.proposed
    run.accepted = len(outcome.points)
    run.rejections = [r.as_dict() for r in outcome.rejections]
    return _finish(True)


def review_queue(session: Session) -> list[ExperienceSubmission]:
    """Flagged submissions awaiting a human (§6.7)."""
    rows = session.exec(
        select(ExperienceSubmission).where(
            ExperienceSubmission.verification_reviewed_by_human == False,  # noqa: E712
            ExperienceSubmission.deleted_at == None,  # noqa: E711
        )
    )
    return [r for r in rows if r.verification_flags]
