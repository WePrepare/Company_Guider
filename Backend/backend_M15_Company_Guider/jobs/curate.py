"""Load the hand-curated official-source table into the database (§6.8).

    .venv\\Scripts\\python -m backend_M15_Company_Guider.jobs.curate --load
    .venv\\Scripts\\python -m backend_M15_Company_Guider.jobs.curate --dry-run

Reads `Backend/curation/official_sources.csv`, which a human writes and edits.
**There is no domain discovery here and there must never be.** Company name to
domain resolution fails on acquisitions, regional sites, `.in` vs `.com`, the
consulting arm versus the product arm, and plain name collisions — and every one
of those failures produces a page confidently about the wrong company (§3.2.7,
FR-15.21). The CSV is the guard: a person wrote each row and their name is on it.

This job only records what that person wrote. Whether a URL actually resolves is
decided later, by the fetcher, and reported per URL — a curated URL that 404s is
EC-15.19 (hold the block at its last value, flag for a human), not a reason to
refuse the row.

Idempotent: companies match on canonical name, official sources upsert on
company id. Running it twice changes nothing, which is what makes it safe to
put in a setup script.
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

from ai_core.db import engine
from sqlmodel import Session, select

from ..models import Company, OfficialSources

#: Repo-root-relative, so it is the same file whoever runs this.
CURATION_CSV = Path(__file__).resolve().parents[2] / "curation" / "official_sources.csv"

URL_COLUMNS = ("careers_url", "engineering_blog_url", "newsroom_url", "life_at_url")


def _split(value: str) -> list[str]:
    return [part.strip() for part in (value or "").split(";") if part.strip()]


def load(session: Session, rows: list[dict], *, dry_run: bool = False) -> tuple[int, int, int]:
    """Upsert companies and their curated sources. Returns (new, updated, urls)."""
    created = updated = urls = 0

    for row in rows:
        name = (row.get("canonical_name") or "").strip()
        domain = (row.get("official_domain") or "").strip()
        if not name or not domain:
            continue

        company = session.exec(
            select(Company).where(Company.canonical_name == name)
        ).first()
        if company is None:
            company = Company(
                canonical_name=name,
                aliases=_split(row.get("aliases", "")),
                sector=(row.get("sector") or "").strip(),
                size_band=(row.get("size_band") or "").strip(),
                hq=(row.get("hq") or "").strip(),
            )
            created += 1
            if not dry_run:
                session.add(company)
                session.commit()
                session.refresh(company)
        else:
            # Aliases are the one field worth re-syncing: the curation file is
            # where "TCS NQT is TCS" gets recorded, and search depends on it.
            company.aliases = _split(row.get("aliases", "")) or company.aliases
            updated += 1
            if not dry_run:
                session.add(company)
                session.commit()

        present = [row.get(column, "").strip() for column in URL_COLUMNS]
        urls += sum(1 for url in present if url)

        if dry_run:
            continue

        sources = session.get(OfficialSources, company.id) or OfficialSources(
            company_id=company.id, official_domain=domain
        )
        sources.official_domain = domain
        for column in URL_COLUMNS:
            setattr(sources, column, (row.get(column) or "").strip() or None)
        sources.curated_by = (row.get("curated_by") or "").strip()
        sources.curated_at = date.today()
        session.add(sources)
        session.commit()

    return created, updated, urls


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--load", action="store_true")
    group.add_argument("--dry-run", action="store_true", help="parse and report, write nothing")
    parser.add_argument("--file", default=str(CURATION_CSV))
    args = parser.parse_args(argv)

    path = Path(args.file)
    if not path.exists():
        print(f"No curation file at {path}")
        return 1

    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    with Session(engine) as session:
        created, updated, urls = load(session, rows, dry_run=args.dry_run)

    verb = "would add" if args.dry_run else "added"
    print(f"\n  {len(rows)} rows from {path.name}")
    print(f"  {verb} {created} companies, matched {updated} existing, {urls} curated urls")
    if args.dry_run:
        print("  (dry run - nothing written)")
    else:
        print("\n  next:  python -m backend_M15_Company_Guider.jobs.official --plan")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
