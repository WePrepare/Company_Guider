r"""Import a placement-cell archive export (FR-15.15, build order day 6).

    .venv\Scripts\python -m backend_M15_Company_Guider.jobs.archive --dry-run FILE.csv
    .venv\Scripts\python -m backend_M15_Company_Guider.jobs.archive --load FILE.csv

Expected columns (extras ignored, order irrelevant):

    company, drive_date, campus, rounds, eligibility, package_lpa, questions

`rounds` and `questions` are `|`-separated. `drive_date` is ISO (YYYY-MM-DD).

The rules live in `archive.py` and test without a database; this file is the
CSV reader and the transaction around it. Two behaviours worth knowing before
you run it on a real export:

* **Unknown companies are skipped and named, never created.** Company identity
  is §3.2.2's one expensive mistake. Create the company first — through the
  curation CSV, which is where a person's name is already attached to it.
* **One drive is one source.** Four rows for the same company/date/campus share
  an `origin_key`, so they corroborate as one document rather than four
  independent reports. A cell that formats its export differently must not be
  able to promote a claim to `confirmed` by doing so.

Idempotent in the way that matters: claims upsert on (company, variant, block,
text), so re-running adds sources to existing claims rather than duplicating
them. It is not idempotent on `ClaimSource` rows — re-running the same file
twice records two readings of it, which is honest but noisy, so prefer
`--dry-run` first.
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

from ai_core.db import engine
from sqlmodel import Session, select

from .. import service
from ..archive import ArchiveRow, plan_import
from ..models import Company


def _split(value: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in (value or "").split("|") if part.strip())


def read_rows(path: Path) -> tuple[list[ArchiveRow], list[str]]:
    """Parse the CSV. Bad rows are reported with their line number, not
    dropped silently — a cell export with three malformed lines should tell
    you which three, so somebody can fix the spreadsheet."""
    rows: list[ArchiveRow] = []
    problems: list[str] = []

    with path.open(newline="", encoding="utf-8-sig") as handle:
        for lineno, record in enumerate(csv.DictReader(handle), start=2):
            name = (record.get("company") or "").strip()
            raw_date = (record.get("drive_date") or "").strip()
            if not name or not raw_date:
                problems.append(f"line {lineno}: needs both `company` and `drive_date`")
                continue
            try:
                drive_date = date.fromisoformat(raw_date)
            except ValueError:
                problems.append(f"line {lineno}: `drive_date` is not ISO: {raw_date!r}")
                continue

            package = (record.get("package_lpa") or "").strip()
            try:
                package_lpa = float(package) if package else None
            except ValueError:
                problems.append(f"line {lineno}: `package_lpa` is not a number: {package!r}")
                continue

            rows.append(
                ArchiveRow(
                    company_name=name,
                    drive_date=drive_date,
                    campus=(record.get("campus") or "").strip(),
                    rounds=_split(record.get("rounds", "")),
                    eligibility=(record.get("eligibility") or "").strip(),
                    package_lpa=package_lpa,
                    questions=_split(record.get("questions", "")),
                    source_document=path.name,
                )
            )
    return rows, problems


def main() -> int:
    parser = argparse.ArgumentParser(description="M15 placement-cell archive import")
    parser.add_argument("path", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--load", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not args.path.exists():
        print(f"  no such file: {args.path}")
        return 1

    rows, problems = read_rows(args.path)
    for problem in problems:
        print(f"  ! {problem}")
    if not rows:
        print("\n  nothing to import\n")
        return 1 if problems else 0

    with Session(engine) as session:
        companies = {c.canonical_name.lower(): c.id for c in session.exec(select(Company)).all()}
        plan = plan_import(rows, company_ids=companies)

        print(f"\n  {len(rows)} row(s) -> {len(plan.claims)} claim(s)")
        for block, count in sorted(plan.counts.items()):
            print(f"    {block:16s} {count}")
        if plan.skipped:
            print(f"\n  {len(set(plan.skipped))} unknown company(ies), skipped, NOT created:")
            for name in sorted(set(plan.skipped)):
                print(f"    {name}")
            print("  create these first — company identity is not cheaply undoable (§3.2.2)")

        if args.dry_run:
            print("\n  dry run, nothing written\n")
            return 0

        touched: set = set()
        for claim, source in plan.claims:
            service._upsert_claim(session, claim, source)
            touched.add(claim.company_id)
        session.commit()

        # Corroboration and promotion are derived, so the import is not done
        # until they have been re-derived. Leaving that to the next page view
        # would mean the first student to open it pays for the whole import.
        for company_id in touched:
            service.reverify_company(session, company_id)

    print(f"\n  imported; re-verified {len(touched)} company(ies)\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
