"""Rebuild talking points for one company or all of them (§6.6).

    .venv\\Scripts\\python -m backend_M15_Company_Guider.jobs.talking_points --all
    .venv\\Scripts\\python -m backend_M15_Company_Guider.jobs.talking_points --company <uuid>
    .venv\\Scripts\\python -m backend_M15_Company_Guider.jobs.talking_points --all --dry-run

Prints the run record for each company: what was offered, what came back, and
which screen rejected what. A company that generated nothing says why, because
"the corpus is too thin" and "the job never ran" look identical on the page and
must not look identical here.

`--dry-run` selects and prints the menu without calling a model. Use it to see
what a company would be generated from before spending anything.
"""

from __future__ import annotations

import argparse
import sys
import uuid
from datetime import UTC, datetime

from ai_core.db import engine
from sqlmodel import Session, select

from .. import llm, service, talking_points
from ..models import Company


def _print_run(name: str, run) -> None:
    if run is None:
        print(f"  {name:<28} not found")
        return
    if not run.ok:
        print(f"  {name:<28} nothing generated  ({run.reason})")
        return
    print(f"  {name:<28} {run.accepted}/{run.proposed} kept  from {run.offered} facts")
    for rejection in run.rejections:
        print(f"      dropped [{rejection['screen']}] {rejection['detail']}")


def _dry_run(session: Session, company: Company) -> None:
    now = datetime.now(UTC)
    claims = service._claims_for(session, company.id, None)  # noqa: SLF001 — same package
    prompts = talking_points.select_prompt_claims(claims, now)
    grounding = talking_points.select_grounding_claims(claims, now)

    print(f"  {company.canonical_name}")
    print(f"      {len(prompts)} questions, {len(grounding)} facts offered")
    if len(grounding) < talking_points.MIN_GROUNDING_CLAIMS:
        print(f"      would generate NOTHING (needs {talking_points.MIN_GROUNDING_CLAIMS} facts)")
        return
    if not prompts:
        print("      would generate NOTHING (no reported questions)")
        return
    for claim in prompts:
        print(f"      Q  ({claim.corroboration_count or 1} reports)  {claim.text.strip()[:70]}")
    for claim in grounding:
        print(f"      F  [{claim.block.value}]  {claim.text.strip()[:70]}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true", help="every company")
    group.add_argument("--company", help="one company id")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print what would be offered to the model; call nothing",
    )
    args = parser.parse_args(argv)

    if not args.dry_run and not llm.is_available():
        print("No ANTHROPIC_API_KEY configured.")
        print("Talking points stay switched off and the page says so - that is the")
        print("designed behaviour, not a failure. Set the key, or use --dry-run to")
        print("see what would be generated.")
        return 2

    with Session(engine) as session:
        if args.all:
            companies = list(session.exec(select(Company)))
        else:
            company = session.get(Company, uuid.UUID(args.company))
            companies = [company] if company else []
            if not companies:
                print(f"No company with id {args.company}")
                return 1

        if not companies:
            print("No companies in the database. Seed it first:  python seed.py")
            return 1

        print(f"\n  {len(companies)} companies\n")
        for company in companies:
            if args.dry_run:
                _dry_run(session, company)
            else:
                run = service.regenerate_talking_points(session, company.id)
                _print_run(company.canonical_name, run)
        print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
