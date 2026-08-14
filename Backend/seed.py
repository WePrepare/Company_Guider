"""Seed the database with realistic demo data.

    .venv/Scripts/python seed.py           # add demo data
    .venv/Scripts/python seed.py --reset   # wipe and re-seed

Everything here goes through the real service layer, so the verification state
machine actually runs: single reports land as `reported`, a second independent
report promotes to `confirmed`, and the stale talking point is suppressed. The
demo therefore demonstrates the *rules*, not a hand-written mock.
"""

from __future__ import annotations

import sys
import uuid
from datetime import UTC, date, datetime, timedelta

from ai_core.db import engine
from sqlmodel import Session, SQLModel, select

from backend_M15_Company_Guider import service
from backend_M15_Company_Guider.models import (
    BlockKind,
    Claim,
    ClaimSource,
    Company,
    Difficulty,
    DriveVariant,
    ExperienceRating,
    ExperienceSubmissionIn,
    Outcome,
    RoundKind,
    SourceType,
    Stance,
    SubmittedRoundIn,
    TalkingPoint,
)
from backend_M15_Company_Guider.trust import ttl_days_for

NOW = datetime.now(UTC)


def _round(
    index: int,
    kind: RoundKind,
    minutes: int,
    topics: list[str],
    questions: list[str] | None = None,
    difficulty: Difficulty = Difficulty.medium,
) -> SubmittedRoundIn:
    return SubmittedRoundIn(
        index=index,
        kind=kind,
        duration_min=minutes,
        topics=topics,
        remembered_questions=questions or [],
        difficulty=difficulty,
    )


def seed(session: Session) -> None:
    # ---------------------------------------------------------------- Zoho
    zoho = Company(
        canonical_name="Zoho Corporation",
        aliases=["Zoho", "Zoho Corp", "ZohoCorp"],
        sector="Software products",
        size_band="large",
        hq="Chennai",
    )
    session.add(zoho)
    session.commit()
    session.refresh(zoho)
    session.add(
        DriveVariant(
            company_id=zoho.id,
            name="Campus SDE",
            role_archetype="sde",
            typical_package_lpa=6.5,
            typical_locations=["Chennai", "Tenkasi"],
        )
    )
    session.commit()

    zoho_rounds = [
        _round(1, RoundKind.written_test, 180, ["recursion", "strings", "patterns"],
               ["Print a diamond pattern of stars",
                "Reverse words in a sentence without library functions"], Difficulty.hard),
        _round(2, RoundKind.coding, 180, ["arrays", "recursion"],
               ["Implement a simple text-based game"], Difficulty.hard),
        _round(3, RoundKind.technical, 45, ["oop", "projects"],
               ["Explain your final year project", "What is polymorphism?"]),
        _round(4, RoundKind.hr, 20, ["hr"],
               ["Why Zoho and not a bigger company?", "Are you okay with Chennai?"]),
    ]

    # Three independent students -> process claims reach `confirmed`.
    for i, (narrative, tip, rating) in enumerate([
        ("The written round was easier than I expected but time was the whole "
         "game. I lost 20 minutes wanting to compile.",
         "Practise writing code on paper. You cannot run it.", 4),
        ("Technical round was almost entirely my project. Barely any DSA. I had "
         "over-prepared for the wrong thing.",
         "Know your own project cold — they go deep.", 5),
        ("Round 2 is on a machine but with no internet and no IDE help. Get "
         "comfortable with plain C.", "Practise without autocomplete.", 4),
    ]):
        service.submit_experience(session, ExperienceSubmissionIn(
            candidate_id=uuid.uuid4(), company_id=zoho.id,
            drive_date=date(2026, 1, 15 + i), campus="Coimbatore",
            rounds=zoho_rounds,
            outcome=Outcome.selected if i == 0 else Outcome.rejected_r2,
            narrative=narrative, tip=tip,
            ratings=ExperienceRating(interviewer_behaviour=rating, overall=rating),
        ))

    # One lone report -> stays in the community tray.
    service.submit_experience(session, ExperienceSubmissionIn(
        candidate_id=uuid.uuid4(), company_id=zoho.id,
        drive_date=date(2026, 1, 20), campus="Coimbatore",
        rounds=[_round(1, RoundKind.written_test, 180, ["bit manipulation"],
                       ["Count set bits without loops"])],
        outcome=Outcome.rejected_r1,
        narrative="They asked one bit-manipulation question nobody else got.",
        ratings=ExperienceRating(),
    ))

    _add_official_culture(session, zoho)
    _add_talking_points(session, zoho)

    # ---------------------------------------------------------------- TCS
    tcs = Company(
        canonical_name="Tata Consultancy Services",
        aliases=["TCS", "TCS Digital", "TCS NQT", "TCS Ninja"],
        sector="IT services", size_band="large", hq="Mumbai",
    )
    session.add(tcs)
    session.commit()
    session.refresh(tcs)
    for name, pkg in [("NQT", 3.6), ("Digital", 7.0), ("Ninja", 3.6)]:
        session.add(DriveVariant(
            company_id=tcs.id, name=name, role_archetype="sde",
            typical_package_lpa=pkg, typical_locations=["Chennai", "Pune", "Bangalore"],
        ))
    session.commit()

    tcs_rounds = [
        _round(1, RoundKind.aptitude, 90, ["aptitude", "logical reasoning", "verbal"]),
        _round(2, RoundKind.coding, 60, ["arrays", "strings"],
               ["Find the second largest element"]),
        _round(3, RoundKind.technical, 40, ["dbms", "oop", "projects"],
               ["What is normalization?", "Explain your project"]),
        _round(4, RoundKind.hr, 15, ["hr"], ["Are you willing to relocate?"]),
    ]
    for i in range(2):
        service.submit_experience(session, ExperienceSubmissionIn(
            candidate_id=uuid.uuid4(), company_id=tcs.id,
            drive_date=date(2026, 2, 10 + i), campus="Coimbatore",
            rounds=tcs_rounds, outcome=Outcome.selected,
            narrative="Aptitude is the real filter. The coding round was gentle.",
            tip="Time yourself on aptitude — accuracy matters less than speed here.",
            ratings=ExperienceRating(interviewer_behaviour=4, overall=3),
        ))

    # ------------------------------------------------- a deliberately thin one
    thin = Company(
        canonical_name="Northwind Analytics", aliases=["Northwind"],
        sector="Data products", size_band="small", hq="Coimbatore",
    )
    session.add(thin)
    session.commit()
    # No submissions at all — demonstrates the honest empty state.


def _add_official_culture(session: Session, company: Company) -> None:
    """Official culture material -> stance=company_stated, never `confirmed`."""
    claim = Claim(
        company_id=company.id, block=BlockKind.culture,
        text="Employees receive extensive mentorship and long-term learning "
             "opportunities, including our in-house university programme.",
        stance=Stance.company_stated,
        first_seen_at=NOW - timedelta(days=6),
        last_confirmed_at=NOW - timedelta(days=6),
        ttl_days=ttl_days_for(BlockKind.culture) or 180,
    )
    session.add(claim)
    session.add(ClaimSource(
        claim_id=claim.id, source_type=SourceType.official,
        url="https://www.zoho.com/careers/", retrieved_at=NOW - timedelta(days=6),
        excerpt="Employees receive extensive mentorship and learning opportunities.",
        extraction_validated=True, origin_key="host:www.zoho.com",
    ))
    session.commit()
    service.reverify_company(session, company.id)


def _add_talking_points(session: Session, company: Company) -> None:
    """One fresh (renders) and one stale-grounded (suppressed).

    Hand-written rather than generated, so the demo works with no API key and
    so the STALE case is guaranteed to be present — a generation run correctly
    refuses to produce it, which is exactly why it cannot be relied on to
    demonstrate suppression.

    The questions are real claims (§6.6): a talking point's prompt is evidence
    with its own provenance, never a sentence a model wrote.
    """
    fresh_claim = Claim(
        company_id=company.id, block=BlockKind.products,
        text="Builds an in-house low-code platform and a privacy-first office suite.",
        stance=Stance.fact,
        first_seen_at=NOW - timedelta(days=4),
        last_confirmed_at=NOW - timedelta(days=4),
        ttl_days=ttl_days_for(BlockKind.products) or 90,
    )
    stale_claim = Claim(
        company_id=company.id, block=BlockKind.recent_work,
        text="Launched a short-lived AR product line.",
        stance=Stance.fact,
        first_seen_at=NOW - timedelta(days=400),
        last_confirmed_at=NOW - timedelta(days=400),
        ttl_days=ttl_days_for(BlockKind.recent_work) or 14,
        is_stale=True,
    )
    session.add(fresh_claim)
    session.add(stale_claim)
    for claim, days in ((fresh_claim, 4), (stale_claim, 400)):
        session.add(ClaimSource(
            claim_id=claim.id, source_type=SourceType.official,
            url="https://www.zoho.com/blog/", retrieved_at=NOW - timedelta(days=days),
            excerpt=claim.text, extraction_validated=True, origin_key="host:www.zoho.com",
        ))
    # The questions themselves, as reported by students. These are what the
    # talking points are built on, and what gives each one "asked N reports".
    why_us = Claim(
        company_id=company.id, block=BlockKind.questions_hr,
        text="Why Zoho and not a bigger company?",
        first_seen_at=NOW - timedelta(days=30), last_confirmed_at=NOW - timedelta(days=30),
        ttl_days=ttl_days_for(BlockKind.questions_hr) or 180,
        corroboration_count=7,
    )
    recent_work_q = Claim(
        company_id=company.id, block=BlockKind.questions_hr,
        text="What recent work of ours interests you?",
        first_seen_at=NOW - timedelta(days=30), last_confirmed_at=NOW - timedelta(days=30),
        ttl_days=ttl_days_for(BlockKind.questions_hr) or 180,
        corroboration_count=3,
    )
    for claim in (why_us, recent_work_q):
        session.add(claim)
        session.add(ClaimSource(
            claim_id=claim.id, source_type=SourceType.student_submission,
            retrieved_at=NOW - timedelta(days=30), excerpt=claim.text,
            origin_key=f"candidate:seed-{claim.block.value}",
        ))
    session.commit()

    session.add(TalkingPoint(
        company_id=company.id,
        prompt=why_us.text,
        prompt_claim_id=why_us.id,
        suggested_angle="Build your answer around their in-house low-code platform "
                        "and their choice to stay privately funded — it lets you talk "
                        "about product ownership rather than salary.",
        grounding_claim_ids=[str(fresh_claim.id)],
        likely_followups=["What interests you about low-code?",
                          "Would you be happy outside a metro?"],
        freshest_grounding_at=NOW - timedelta(days=4),
        generated_by="seed",
    ))
    # This one must NOT render — its grounding claim is stale (§6.6). Not
    # greyed, not warned: omitted. Saying "I'm excited about your recent work
    # on X" about a discontinued product line is worse than saying nothing.
    session.add(TalkingPoint(
        company_id=company.id,
        prompt=recent_work_q.text,
        prompt_claim_id=recent_work_q.id,
        suggested_angle="Mention their AR product line.",
        grounding_claim_ids=[str(stale_claim.id)],
        likely_followups=[],
        freshest_grounding_at=NOW - timedelta(days=400),
        generated_by="seed",
    ))
    session.commit()
    service.reverify_company(session, company.id)


def main() -> None:
    reset = "--reset" in sys.argv
    if reset:
        SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        if session.exec(select(Company)).first() and not reset:
            print("Database already has companies. Use --reset to wipe and re-seed.")
            return

        seed(session)

        print("Seeded:\n")
        for company in session.exec(select(Company)):
            page = service.get_company_page(session, company.id)
            assert page is not None
            confirmed = sum(
                1 for block in page.fact_blocks.values()
                for c in block.claims if c.verification_state == "confirmed"
            )
            reported = sum(
                1 for block in page.fact_blocks.values()
                for c in block.claims if c.verification_state == "reported"
            )
            print(f"  {company.canonical_name}")
            print(f"    reports {page.report_count} | sufficiency {page.data_sufficiency.value}")
            print(f"    claims: {confirmed} confirmed, {reported} community-reported")
            print(f"    talking points rendered: {len(page.talking_points)}")
            print(f"    http://localhost:5173/companies/{company.id}\n")

    print("Start the stack with start.bat, then open http://localhost:5173")


if __name__ == "__main__":
    main()
