"""M15 — Company Guider · the submission loop (the moat).

Spec: plan_in_depth/M15_Company_Guider.md §6.6 / §6.7

Each submission yields three things and we keep all three:

===========================  ==============================  ==================
Output                       Used for                        Rendered as
===========================  ==============================  ==================
structured rounds/topics     claims, counts, ranking         fact blocks
narrative + tip              nothing machine-readable        **verbatim**
Likert ratings               aggregate culture signal        stars via GROUP BY
===========================  ==============================  ==================

The middle row is the value that pure claim extraction destroys, so it is never
ground into claim records (§3.2.3).
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import UTC, date, datetime, time

from .models import (
    BlockKind,
    Claim,
    ClaimSource,
    ExperienceSubmission,
    ExperienceSubmissionIn,
    SourceType,
    Stance,
    SubmittedRound,
)
from .trust import ttl_days_for

MIN_ROUNDS = 1
MAX_ROUNDS = 8
MAX_ROUND_MINUTES = 8 * 60

#: Topics we recognise. An unknown topic is a flag for review, never a
#: rejection — students name things we haven't seen yet.
KNOWN_TOPICS = frozenset(
    {
        "arrays", "strings", "recursion", "patterns", "linked lists", "stacks",
        "queues", "trees", "graphs", "dp", "greedy", "sorting", "searching",
        "hashing", "bit manipulation", "maths", "puzzles", "complexity",
        "dbms", "sql", "normalization", "transactions", "indexing",
        "os", "processes", "threads", "deadlock", "memory management",
        "cn", "tcp/ip", "http", "dns", "routing",
        "oop", "inheritance", "polymorphism", "design patterns",
        "system design", "apis", "microservices", "caching",
        "aptitude", "quantitative", "logical reasoning", "verbal",
        "projects", "internship", "resume", "hr", "behavioural",
        "python", "java", "c", "c++", "javascript", "git", "testing",
        "ml", "statistics", "data structures", "algorithms",
    }
)

#: Cheap pre-publication screen. Narratives render verbatim, which makes every
#: card a publication decision rather than only a data one (EC-15.22, §16.6).
#: The role is matched in any case ("HR Priya", "The Interviewer Ramesh"); the name
#: itself must be capitalised. "HR Round" and its like name nobody.
_NAME_HINT = re.compile(
    r"\b(?i:interviewer|panelist|panellist|manager|hr)\s+(?:was\s+|named\s+)?"
    r"(?!(?:Round|Rounds|Interview|Interviews|Team|Questions?|Manager|Department|Discussion)\b)"
    r"[A-Z][a-z]{2,}"
    r"|\b(?i:mr|mrs|ms|dr|prof)\.?\s+[A-Z][a-z]+",
)
_ABUSE_HINT = re.compile(
    r"\b(?:scam|fraud|worst company|cheats?|liars?|pathetic|garbage)\b",
    re.IGNORECASE,
)


def check_plausibility(payload: ExperienceSubmissionIn, today: date | None = None) -> list[str]:
    """Structural sanity. Produces flags, never a rejection."""
    today = today or datetime.now(UTC).date()
    flags: list[str] = []

    if payload.drive_date > today:
        flags.append("drive_date_in_future")
    if not (MIN_ROUNDS <= len(payload.rounds) <= MAX_ROUNDS):
        flags.append(f"round_count_out_of_range:{len(payload.rounds)}")

    for r in payload.rounds:
        if r.duration_min is not None and not (0 < r.duration_min <= MAX_ROUND_MINUTES):
            flags.append(f"implausible_duration:r{r.index}:{r.duration_min}")
        for topic in r.topics:
            if topic.strip().lower() not in KNOWN_TOPICS:
                flags.append(f"unknown_topic:{topic.strip().lower()}")

    if payload.package_offered_lpa is not None and not (0 < payload.package_offered_lpa < 200):
        flags.append(f"implausible_package:{payload.package_offered_lpa}")

    return flags


def check_low_effort(payload: ExperienceSubmissionIn) -> list[str]:
    """Spam / low-effort detection (§6.7)."""
    flags: list[str] = []
    if not payload.rounds and not payload.narrative and not payload.tip:
        if all(
            getattr(payload.ratings, f) is None
            for f in ("interviewer_behaviour", "mentorship", "work_life", "overall")
        ):
            flags.append("empty_submission")
    texts = [r.notes for r in payload.rounds if r.notes]
    if len(texts) > 1 and len(set(texts)) == 1:
        flags.append("identical_round_notes")
    return flags


def screen_narrative(text: str | None) -> list[str]:
    """Pre-publication screen for verbatim free text."""
    if not text:
        return []
    flags: list[str] = []
    if _NAME_HINT.search(text):
        flags.append("possible_personal_name")
    if _ABUSE_HINT.search(text):
        flags.append("possible_abuse")
    return flags


def find_duplicate(
    payload: ExperienceSubmissionIn, existing: Sequence[ExperienceSubmission]
) -> ExperienceSubmission | None:
    """Same candidate + company + drive_date is an update, not an insert (§6.7)."""
    for sub in existing:
        if sub.deleted_at is not None:
            continue
        if (
            sub.candidate_id == payload.candidate_id
            and sub.company_id == payload.company_id
            and sub.drive_date == payload.drive_date
        ):
            return sub
    return None


def consistency_with_peers(
    payload: ExperienceSubmissionIn,
    peer_round_shapes: Sequence[tuple[str, ...]],
) -> float:
    """How well does this round structure match other reports of the SAME drive?

    A lone outlier is flagged for review, **not rejected** — they might be
    right, because a process can change mid-drive (§6.7).
    """
    if not peer_round_shapes:
        return 1.0
    shape = tuple(r.kind.value for r in payload.rounds)
    if not shape:
        return 0.0
    best = 0.0
    for peer in peer_round_shapes:
        overlap = len(set(shape) & set(peer))
        union = len(set(shape) | set(peer))
        jaccard = overlap / union if union else 0.0
        length_match = 1.0 - abs(len(shape) - len(peer)) / max(len(shape), len(peer), 1)
        best = max(best, 0.6 * jaccard + 0.4 * length_match)
    return round(best, 4)


OUTLIER_THRESHOLD = 0.4


def verify_submission(
    payload: ExperienceSubmissionIn,
    existing: Sequence[ExperienceSubmission] = (),
    peer_round_shapes: Sequence[tuple[str, ...]] = (),
    today: date | None = None,
) -> tuple[list[str], float, ExperienceSubmission | None]:
    """Run the full submission check. Flagged submissions go to a review queue,
    never auto-rejected (§6.7)."""
    flags = check_plausibility(payload, today)
    flags += check_low_effort(payload)
    flags += screen_narrative(payload.narrative)
    flags += screen_narrative(payload.tip)
    # A remembered question is shown word for word too.
    for r in payload.rounds:
        for question in r.remembered_questions:
            flags += [f for f in screen_narrative(question) if f not in flags]

    duplicate = find_duplicate(payload, existing)
    consistency = consistency_with_peers(payload, peer_round_shapes)
    if peer_round_shapes and consistency < OUTLIER_THRESHOLD:
        flags.append(f"structure_outlier:{consistency}")

    return flags, consistency, duplicate


def to_rows(
    payload: ExperienceSubmissionIn,
    flags: Sequence[str],
    consistency: float,
) -> tuple[ExperienceSubmission, list[SubmittedRound]]:
    """Build persistable rows from an inbound submission."""
    sub = ExperienceSubmission(
        candidate_id=payload.candidate_id,
        company_id=payload.company_id,
        drive_variant_id=payload.drive_variant_id,
        drive_id=payload.drive_id,
        drive_date=payload.drive_date,
        campus=payload.campus,
        anonymous=payload.anonymous,
        outcome=payload.outcome,
        package_offered_lpa=payload.package_offered_lpa,
        narrative=payload.narrative,
        tip=payload.tip,
        rating_interviewer_behaviour=payload.ratings.interviewer_behaviour,
        rating_mentorship=payload.ratings.mentorship,
        rating_work_life=payload.ratings.work_life,
        rating_overall=payload.ratings.overall,
        verification_plausible=not flags,
        verification_consistency=consistency,
        verification_flags=list(flags),
    )
    rounds = [
        SubmittedRound(
            submission_id=sub.id,
            index=r.index,
            kind=r.kind,
            duration_min=r.duration_min,
            topics=[t.strip().lower() for t in r.topics],
            remembered_questions=list(r.remembered_questions),
            difficulty=r.difficulty,
            notes=r.notes,
        )
        for r in payload.rounds
    ]
    return sub, rounds


# ─────────────────────────────────────────────────────────────
#  CLAIM EXTRACTION
# ─────────────────────────────────────────────────────────────


def evidence_date(submission: ExperienceSubmission) -> datetime:
    """When this account was true: the day of the drive, not the day it was typed.

    The form asks for the date because "it is what tells juniors whether this is still
    current". Dated by submission instead, a drive from two years ago written up today
    was this week's evidence: fully trusted, never out of date, "reported this season".
    `archive.py` has always dated a cell record this way, for the same reason.
    """
    drive = datetime.combine(submission.drive_date, time.min, tzinfo=UTC)
    typed = submission.submitted_at
    if typed.tzinfo is None:
        typed = typed.replace(tzinfo=UTC)
    return min(drive, typed)


def awaiting_review(submission: ExperienceSubmission) -> bool:
    """Flagged, and nobody has read it yet: it is not on the page until somebody has."""
    return bool(submission.verification_flags) and not submission.verification_reviewed_by_human


def _claim(
    submission: ExperienceSubmission,
    block: BlockKind,
    text: str,
    structured: dict | None = None,
) -> tuple[Claim, ClaimSource]:
    claim = Claim(
        company_id=submission.company_id,
        drive_variant_id=submission.drive_variant_id,
        drive_id=submission.drive_id,
        block=block,
        text=text,
        structured=structured,
        stance=Stance.fact,
        first_seen_at=evidence_date(submission),
        last_confirmed_at=evidence_date(submission),
        ttl_days=ttl_days_for(block) or 3650,
    )
    source = ClaimSource(
        claim_id=claim.id,
        source_type=SourceType.student_submission,
        submission_id=submission.id,
        retrieved_at=evidence_date(submission),
        excerpt=text[:300],
        # Independence is per *student*: two submissions from the same
        # candidate are ONE source (§6.4 step 2).
        origin_key=f"candidate:{submission.candidate_id}",
    )
    return claim, source


def extract_claims(
    submission: ExperienceSubmission, rounds: Sequence[SubmittedRound]
) -> list[tuple[Claim, ClaimSource]]:
    """Derive claims from the *structured* half of a submission.

    The narrative and tip are deliberately NOT extracted — they are rendered
    verbatim instead (§3.2.3, §6.7).
    """
    out: list[tuple[Claim, ClaimSource]] = []

    if rounds:
        ordered = sorted(rounds, key=lambda r: r.index)
        shape = [r.kind.value for r in ordered]
        out.append(
            _claim(
                submission,
                BlockKind.process,
                f"The process has {len(ordered)} rounds: " + ", ".join(shape) + ".",
                {
                    "round_count": len(ordered),
                    "rounds": [
                        {"index": r.index, "kind": r.kind.value, "duration_min": r.duration_min}
                        for r in ordered
                    ],
                },
            )
        )

    for r in rounds:
        for topic in r.topics:
            out.append(
                _claim(
                    submission,
                    BlockKind.technical,
                    f"Round {r.index} ({r.kind.value}) covers {topic}.",
                    {"round_kind": r.kind.value, "topic": topic, "difficulty": r.difficulty.value},
                )
            )
        block = BlockKind.questions_hr if r.kind.value == "hr" else BlockKind.questions_tech
        for q in r.remembered_questions:
            if q.strip():
                out.append(
                    _claim(
                        submission,
                        block,
                        q.strip(),
                        {
                            "round_kind": r.kind.value,
                            # The ROUND's topics, carried onto its questions.
                            # Without this the question claims hold no topic at
                            # all, `topic_of()` returns None for every one of
                            # them, and FR-15.10's gap weighting is inert while
                            # looking fully wired — the questions rank, they
                            # just never rank differently for two students.
                            #
                            # A round tagged {recursion, strings} does not tell
                            # us which of the two a given question was about, so
                            # both are recorded and §6.9 takes the worst gap
                            # across them. That is the honest reading: if the
                            # student is weak on recursion and this round
                            # covered recursion, the question is worth
                            # surfacing.
                            "topics": [t.strip().lower() for t in r.topics if t.strip()],
                            # Singular only when it is unambiguous.
                            **(
                                {"topic": r.topics[0].strip().lower()}
                                if len(r.topics) == 1
                                else {}
                            ),
                        },
                    )
                )

    if submission.package_offered_lpa is not None:
        out.append(
            _claim(
                submission,
                BlockKind.compensation,
                f"Package offered: {submission.package_offered_lpa} LPA.",
                {"package_lpa": submission.package_offered_lpa},
            )
        )

    return out
