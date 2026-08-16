"""Placement-cell archive ingestion — FR-15.15, build order day 6.

Pure logic over in-memory rows, like `trust.py` and `verification.py`, so the
import rules test without a database. The job wrapper is `jobs/archive.py`.

**Why this matters more than its P1 label suggests.** §3.1's cold-start problem
is that a corpus with no submissions is a page with nothing on it, and the
placement cell is sitting on years of drive records. Official sources fill the
company half of the page on day one; this fills the *process* half, which is
the half a student three days out actually opens the page for.

**The archive is not a student submission and must not be recorded as one.**
Two differences carry real weight:

* It has no `candidate_id`, no narrative and no ratings. An archive row is an
  administrative record of what happened, not somebody's account of it, and
  giving it a synthetic candidate id would let it vote in the helpfulness
  aggregates and be counted as an independent student.
* Per EC-15.12, when the archive and the students disagree, **the archive wins
  on process facts and both are shown for questions.** The cell's record of
  "there were four rounds" is administrative fact; its record of what was
  asked is second-hand, because the cell was not in the room.

That second rule is why every row lands with `source_type=placement_archive`
and is left to `trust_for()` rather than being promoted here. Independence is
per drive, not per row: one spreadsheet describing one drive is one source,
however many lines it occupies.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from .models import BlockKind, Claim, ClaimSource, SourceType

#: Blocks an archive row is allowed to write. Notably absent: `culture`,
#: `growth`, `products` — the cell holds no evidence about those, and a source
#: that writes into a block it cannot know about is how a trust matrix stops
#: meaning anything.
ARCHIVE_BLOCKS = {
    BlockKind.process,
    BlockKind.eligibility,
    BlockKind.compensation,
    BlockKind.questions_tech,
    BlockKind.questions_hr,
}


@dataclass(frozen=True)
class ArchiveRow:
    """One line of a placement-cell export, already parsed.

    Deliberately not a Pydantic model on the request path: this never arrives
    over HTTP. A cell sends a spreadsheet, someone eyeballs it, and it is
    loaded by a person running a command with their name in the log.
    """

    company_name: str
    drive_date: date
    campus: str = ""
    rounds: tuple[str, ...] = ()
    eligibility: str = ""
    package_lpa: float | None = None
    questions: tuple[str, ...] = ()
    #: Which file this came from. The origin key for independence — see below.
    source_document: str = ""


@dataclass
class ImportPlan:
    """What an import would do, before it does it."""

    claims: list[tuple[Claim, ClaimSource]] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)

    @property
    def counts(self) -> dict[str, int]:
        by_block: dict[str, int] = {}
        for claim, _ in self.claims:
            by_block[str(claim.block)] = by_block.get(str(claim.block), 0) + 1
        return by_block


def origin_key(row: ArchiveRow) -> str:
    """One drive is one source, however many lines it occupies.

    A cell export with four rows for the same drive is one document written by
    one office. Counting each line as independent corroboration would let a
    formatting choice promote a claim to `confirmed`, which is §6.4's
    independence rule failing in the quietest possible way.
    """
    campus = _normalise(row.campus) or "-"
    return f"archive:{_normalise(row.company_name)}:{row.drive_date.isoformat()}:{campus}"


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().lower()


def _claim(
    company_id: uuid.UUID,
    variant_id: uuid.UUID | None,
    block: BlockKind,
    text: str,
    retrieved_at: datetime,
) -> Claim:
    return Claim(
        company_id=company_id,
        drive_variant_id=variant_id,
        block=block,
        text=text.strip(),
        first_seen_at=retrieved_at,
        last_confirmed_at=retrieved_at,
    )


def plan_import(
    rows: list[ArchiveRow],
    *,
    company_ids: dict[str, uuid.UUID],
    variant_ids: dict[str, uuid.UUID] | None = None,
    now: datetime | None = None,
) -> ImportPlan:
    """Turn parsed rows into claims and their sources. Pure.

    A row for a company nobody has created is SKIPPED with its name, never
    auto-created: company identity is the one modelling mistake §3.2.2 says is
    not cheaply undoable, and inventing a `Company` from a spreadsheet cell is
    how "Wipro" and "Wipro Technologies" become two pages that each know half
    of what a student needs.
    """
    now = now or datetime.now(UTC)
    variant_ids = variant_ids or {}
    plan = ImportPlan()

    for row in rows:
        key = _normalise(row.company_name)
        company_id = company_ids.get(key)
        if company_id is None:
            plan.skipped.append(row.company_name)
            continue

        variant_id = variant_ids.get(key)
        # The archive's own timestamp, not today's: a 2024 drive record is
        # 2024 evidence, and dating it now would defeat every TTL in §6.3.
        retrieved_at = datetime.combine(row.drive_date, datetime.min.time(), tzinfo=UTC)

        def source(
            claim: Claim,
            _row: ArchiveRow = row,
            _at: datetime = retrieved_at,
        ) -> ClaimSource:
            return ClaimSource(
                claim_id=claim.id,
                source_type=SourceType.placement_archive,
                retrieved_at=_at,
                excerpt=_row.source_document,
                origin_key=origin_key(_row),
            )

        if row.rounds:
            text = f"{len(row.rounds)} rounds: {', '.join(row.rounds)}"
            claim = _claim(company_id, variant_id, BlockKind.process, text, retrieved_at)
            plan.claims.append((claim, source(claim)))

        if row.eligibility.strip():
            claim = _claim(
                company_id, variant_id, BlockKind.eligibility, row.eligibility, retrieved_at
            )
            plan.claims.append((claim, source(claim)))

        if row.package_lpa is not None:
            claim = _claim(
                company_id,
                variant_id,
                BlockKind.compensation,
                f"{row.package_lpa:g} LPA",
                retrieved_at,
            )
            plan.claims.append((claim, source(claim)))

        for question in row.questions:
            if not question.strip():
                continue
            # Questions from the cell are second-hand — the office was not in
            # the room. They enter as ordinary reported claims and are shown
            # BESIDE the student corpus rather than overriding it (EC-15.12).
            claim = _claim(
                company_id, variant_id, BlockKind.questions_tech, question, retrieved_at
            )
            plan.claims.append((claim, source(claim)))

    return plan
