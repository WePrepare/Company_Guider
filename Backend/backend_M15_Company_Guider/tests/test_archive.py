"""Placement-cell archive ingestion — FR-15.15, EC-15.12.

Pure rules, no database, like `test_trust.py`: the import decisions are the
part that can be wrong in a way nobody notices until a page is confidently
about the wrong company.
"""

from __future__ import annotations

import uuid
from datetime import date

from backend_M15_Company_Guider.archive import (
    ARCHIVE_BLOCKS,
    ArchiveRow,
    origin_key,
    plan_import,
)
from backend_M15_Company_Guider.models import BlockKind, SourceType

ACME = uuid.uuid4()
COMPANIES = {"acme": ACME}


def _row(**kwargs) -> ArchiveRow:
    base = {
        "company_name": "Acme",
        "drive_date": date(2026, 2, 10),
        "campus": "Coimbatore",
        "source_document": "cell_2026.csv",
    }
    return ArchiveRow(**{**base, **kwargs})


def test_rounds_become_a_process_claim():
    plan = plan_import([_row(rounds=("OA", "Tech", "HR"))], company_ids=COMPANIES)
    claim, source = plan.claims[0]

    assert claim.block is BlockKind.process
    assert "3 rounds" in claim.text
    assert source.source_type is SourceType.placement_archive


def test_an_unknown_company_is_skipped_and_named_never_created():
    """§3.2.2 — company identity is the one modelling mistake that is not
    cheaply undoable. "Wipro" and "Wipro Technologies" as two auto-created
    pages each know half of what a student needs."""
    plan = plan_import(
        [_row(company_name="Nobody Ltd", rounds=("OA",))], company_ids=COMPANIES
    )
    assert plan.claims == []
    assert plan.skipped == ["Nobody Ltd"]


def test_one_drive_is_one_source_however_many_lines_it_occupies():
    """§6.4 independence. Four rows for one drive is one office writing one
    document; counting them separately would let a spreadsheet's formatting
    promote a claim to `confirmed`."""
    rows = [_row(rounds=("OA",)), _row(eligibility="6.0 CGPA"), _row(package_lpa=12.0)]
    plan = plan_import(rows, company_ids=COMPANIES)

    keys = {source.origin_key for _, source in plan.claims}
    assert len(keys) == 1


def test_a_different_campus_is_a_different_source():
    same_day = date(2026, 2, 10)
    plan = plan_import(
        [
            _row(drive_date=same_day, campus="Coimbatore", rounds=("OA",)),
            _row(drive_date=same_day, campus="Amritapuri", rounds=("OA",)),
        ],
        company_ids=COMPANIES,
    )
    assert len({source.origin_key for _, source in plan.claims}) == 2


def test_the_archive_is_dated_when_the_drive_happened():
    """A 2024 drive record is 2024 evidence. Stamping it `now` would defeat
    every TTL in §6.3 and make the oldest data look like the freshest."""
    plan = plan_import([_row(drive_date=date(2024, 3, 1), rounds=("OA",))], company_ids=COMPANIES)
    _, source = plan.claims[0]
    assert source.retrieved_at.year == 2024


def test_questions_enter_as_ordinary_claims_beside_the_students():
    """EC-15.12 — the archive wins on process facts and is shown BESIDE the
    corpus for questions, because the office was not in the room."""
    plan = plan_import([_row(questions=("Reverse a linked list",))], company_ids=COMPANIES)
    claim, source = plan.claims[0]

    assert claim.block is BlockKind.questions_tech
    assert claim.verification_state == "reported"
    assert claim.corroboration_count == 0
    assert source.source_type is SourceType.placement_archive


def test_an_archive_row_only_writes_blocks_the_cell_could_know_about():
    """A source that writes into a block it has no evidence about is how a
    trust matrix quietly stops meaning anything. The cell holds no view on
    culture, growth or products."""
    plan = plan_import(
        [
            _row(
                rounds=("OA", "HR"),
                eligibility="6.0 CGPA",
                package_lpa=9.5,
                questions=("Explain indexes",),
            )
        ],
        company_ids=COMPANIES,
    )
    assert {claim.block for claim, _ in plan.claims} <= ARCHIVE_BLOCKS
    assert BlockKind.culture not in {claim.block for claim, _ in plan.claims}


def test_empty_fields_produce_no_claims():
    """An archive export with blank columns must not create empty facts."""
    row = _row(rounds=(), eligibility="  ", questions=("", " "))
    plan = plan_import([row], company_ids=COMPANIES)
    assert plan.claims == []


def test_origin_key_is_stable_across_formatting():
    a = _row(company_name="Acme", campus="Coimbatore")
    b = _row(company_name="  ACME  ", campus="coimbatore")
    assert origin_key(a) == origin_key(b)
