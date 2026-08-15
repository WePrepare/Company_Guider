"""Fetch and re-validate curated official sources (§6.8).

    .venv\\Scripts\\python -m backend_M15_Company_Guider.jobs.official --all
    .venv\\Scripts\\python -m backend_M15_Company_Guider.jobs.official --company <uuid>
    .venv\\Scripts\\python -m backend_M15_Company_Guider.jobs.official --plan

Requires `M15_CONTACT_URL`. A crawler nobody can contact cannot be asked to
stop, and the takedown path we publish is worthless if the person who wants to
use it cannot find us — so without it, nothing is fetched.

`--plan` prints what WOULD be fetched, per company, with the curated URLs and
the rate-limit budget. Use it before the first real run: §6.8 rate limits to
one request per domain per ten seconds, so a hundred companies is not an
instant operation and it should not be a surprise.

Every refusal is printed. A page blocked by robots.txt, a domain that has spent
its daily quota, a number the validator could not find on the page — all of it
is visible, because a run that only reported successes would make a silently
failing source look like a thin company.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
import uuid

from ai_core.db import engine
from sqlmodel import Session, select

from .. import keys
from ..ingest import fetcher, pipeline
from ..ingest.robots import RobotsCache
from ..models import Company, OfficialSources


def _plan(session: Session, companies: list[Company]) -> None:
    total_urls = 0
    for company in companies:
        sources = session.get(OfficialSources, company.id)
        if sources is None or not sources.official_domain:
            print(f"  {company.canonical_name:<28} not curated")
            continue
        urls = [
            getattr(sources, name)
            for name in pipeline.URL_FIELDS
            if getattr(sources, name)
        ] + list(sources.jd_urls or [])
        total_urls += len(urls)
        print(f"  {company.canonical_name:<28} {sources.official_domain}  ({len(urls)} urls)")
        for url in urls:
            print(f"      {url}")

    seconds = total_urls * fetcher.MIN_INTERVAL.total_seconds()
    print()
    print(f"  {total_urls} urls, >= {seconds / 60:.1f} minutes at 1 request per domain per 10s.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true")
    group.add_argument("--company")
    group.add_argument("--plan", action="store_true", help="print what would be fetched")
    args = parser.parse_args(argv)

    # §17.8 puts credentials in keys.txt and says values already in the
    # environment win. `load_keys()` honours that, but it only ran inside
    # `get_llm()` — so this job refused to start over a contact URL that was
    # sitting in the file the whole time. Load it before the guard reads it.
    keys.load_keys()

    if not args.plan and not os.getenv("M15_CONTACT_URL", "").strip():
        print("M15_CONTACT_URL is not set.")
        print("Official-source fetching identifies itself with a contact URL so a")
        print("company can ask us to stop. Without one, nothing is fetched.")
        print()
        print('  set M15_CONTACT_URL=https://your-college.edu/ai-interviewer/contact')
        return 2

    with Session(engine) as session:
        if args.company:
            company = session.get(Company, uuid.UUID(args.company))
            companies = [company] if company else []
        else:
            companies = list(session.exec(select(Company)))

        if not companies:
            print("No companies. Seed the database first:  python seed.py")
            return 1

        if args.plan:
            _plan(session, companies)
            return 0

        # One shared robots cache across the run: re-reading robots.txt per
        # page would itself be the rude behaviour robots.txt exists to prevent.
        robots = RobotsCache()

        print(f"\n  {len(companies)} companies\n")
        for index, company in enumerate(companies):
            report = pipeline.ingest_company(session, company.id, robots=robots, pace=True)
            if report is None:
                continue
            print(
                f"  {company.canonical_name:<28} "
                f"{report.urls_fetched}/{report.urls_attempted} pages, "
                f"{report.facts_validated}/{report.facts_extracted} facts validated"
            )
            for note in report.notes:
                print(f"      {note}")

            # Respect the per-domain interval between companies too. Different
            # companies are usually different domains, but a group with a
            # shared parent domain is exactly the case that would trip it.
            if index + 1 < len(companies):
                time.sleep(fetcher.MIN_INTERVAL.total_seconds())
        print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
