"""Release-blocking acceptance gates — spec §12 and §13.

These encode the module's core contract. Any failure here is a P0.

- AC-15.5  model-authored text appearing inside a fact block ................ 0
- AC-15.6  talking points rendered with a stale grounding claim ............. 0
- AC-15.7  `company_stated` claims rendered with confirmed styling .......... 0
- AC-15.4  one-source facts rendered outside the community tray ............. 0
"""

from __future__ import annotations

import random
import uuid
from datetime import timedelta

import pytest

from backend_M15_Company_Guider import talking_points
from backend_M15_Company_Guider.assembly import assemble_page, render_talking_points
from backend_M15_Company_Guider.models import (
    BlockKind,
    Company,
    FactBlock,
    SourceType,
    Stance,
    TalkingPoint,
    VerificationState,
)
from backend_M15_Company_Guider.trust import stance_for, ttl_days_for
from backend_M15_Company_Guider.verification import apply, verify

from .conftest import days_ago, make_claim, make_source

pytestmark = pytest.mark.gate


# ─────────────────────────────────────────────────────────────
#  AC-15.5 — no model-authored text in a fact block
# ─────────────────────────────────────────────────────────────


def test_gate_fact_block_schema_has_no_prose_field():
    """V1 removes the fabrication surface rather than policing it.

    `prose` and `fact_links` are V2 only (FR-15.27). Their absence from the
    schema is what makes AC-15.5 structurally true instead of merely tested.
    """
    fields = set(FactBlock.model_fields)
    assert "prose" not in fields
    assert "fact_links" not in fields
    assert fields == {"kind", "claims", "freshest_source_at", "is_stale"}


def test_gate_every_fact_block_string_traces_to_a_claim(now):
    """Assemble 100 pages; assert no string in a fact block was model-authored."""
    rng = random.Random(15)
    blocks = list(BlockKind)

    for page_no in range(100):
        company = Company(canonical_name=f"Company {page_no}")
        claims = []
        for i in range(rng.randint(1, 12)):
            block = rng.choice(blocks)
            claims.append(
                make_claim(
                    company.id,
                    block,
                    text=f"claim {page_no}-{i} about {block.value}",
                    structured={"topic": f"topic{i}"} if block is BlockKind.technical else None,
                    last_confirmed_at=days_ago(now, rng.randint(0, 300)),
                    ttl_days=ttl_days_for(block) or 3650,
                )
            )
        sources = {
            c.id: [
                make_source(c, origin=f"candidate:{n}", retrieved_at=now)
                for n in range(rng.randint(1, 3))
            ]
            for c in claims
        }
        for claim in claims:
            apply(claim, verify(claim, sources[claim.id], now=now))

        page = assemble_page(company=company, claims=claims, sources_by_claim=sources, now=now)

        permitted_text = {c.text for c in claims}
        permitted_structured = [c.structured for c in claims]
        for block in page.fact_blocks.values():
            for rendered in block.claims:
                assert rendered.text in permitted_text, (
                    f"page {page_no}: fact block text not traceable to a claim: {rendered.text!r}"
                )
                assert rendered.structured in permitted_structured


def test_gate_rejected_claims_are_never_rendered(now):
    company = Company(canonical_name="Acme")
    good = make_claim(company.id, BlockKind.process, "four rounds", last_confirmed_at=now)
    bad = make_claim(company.id, BlockKind.process, "invented fact", last_confirmed_at=now)
    sources = {
        good.id: [make_source(good, origin="candidate:a", retrieved_at=now)],
        # Failed extraction validation -> rejected.
        bad.id: [make_source(bad, SourceType.official, extraction_validated=False)],
    }
    for claim in (good, bad):
        apply(claim, verify(claim, sources[claim.id], now=now))

    assert bad.verification_state is VerificationState.rejected
    page = assemble_page(company=company, claims=[good, bad], sources_by_claim=sources, now=now)
    rendered = [c.text for b in page.fact_blocks.values() for c in b.claims]
    assert "invented fact" not in rendered
    assert "four rounds" in rendered


# ─────────────────────────────────────────────────────────────
#  AC-15.6 — talking points and staleness
# ─────────────────────────────────────────────────────────────


def _talking_point(company_id: uuid.UUID, grounding: list[uuid.UUID]) -> TalkingPoint:
    return TalkingPoint(
        company_id=company_id,
        prompt="Why this company?",
        suggested_angle="Build around their in-house platform strategy.",
        grounding_claim_ids=[str(g) for g in grounding],
        likely_followups=["What interests you about low-code?"],
    )


def test_gate_talking_point_with_stale_grounding_is_omitted_not_greyed(now):
    """The asymmetry that matters: a stale fact is greyed, a stale talking
    point is omitted. Saying "I'm excited about your recent work on X" about a
    discontinued project is worse than saying nothing."""
    company = Company(canonical_name="Acme")
    stale_claim = make_claim(
        company.id,
        BlockKind.recent_work,
        "Building an AI platform.",
        last_confirmed_at=days_ago(now, 400),
        ttl_days=14,
    )
    stale_claim.is_stale = True
    point = _talking_point(company.id, [stale_claim.id])

    rendered = render_talking_points([point], {stale_claim.id: stale_claim}, now)
    assert rendered == [], "a stale talking point must be omitted entirely"


def test_gate_talking_point_with_fresh_grounding_renders(now):
    company = Company(canonical_name="Acme")
    fresh = make_claim(
        company.id,
        BlockKind.recent_work,
        "Building an AI platform.",
        last_confirmed_at=days_ago(now, 3),
        ttl_days=14,
    )
    point = _talking_point(company.id, [fresh.id])
    rendered = render_talking_points([point], {fresh.id: fresh}, now)
    assert len(rendered) == 1
    assert rendered[0].grounding_claim_ids == [fresh.id]


def test_gate_ungrounded_talking_point_is_never_rendered(now):
    """The LLM generates the framing, never the knowledge."""
    company = Company(canonical_name="Acme")
    point = _talking_point(company.id, [])
    assert render_talking_points([point], {}, now) == []


def test_gate_talking_point_with_missing_grounding_claim_is_omitted(now):
    company = Company(canonical_name="Acme")
    point = _talking_point(company.id, [uuid.uuid4()])
    assert render_talking_points([point], {}, now) == []


def test_gate_generation_never_authors_a_company_fact(now):
    """AC-15.6b — sweep 100 adversarial proposals; nothing ungrounded survives.

    The model is simulated as hostile rather than merely fallible: invented
    claim ids, invented numbers, invented product names, questions it wrote
    itself. Every accepted point must come back with its question copied from a
    claim, its grounding inside the offered set, and no number or proper noun
    absent from that grounding.

    This is the generative counterpart to AC-15.5. AC-15.5 asserts no model
    text exists in a fact block; this asserts that where model text IS allowed,
    every company-specific term in it still traces to a claim.
    """
    rng = random.Random(66)

    invented_numbers = ["4000", "12000", "97%", "3.5", "2019", "45 LPA"]
    invented_names = ["Salesforce", "Bengaluru", "Kubernetes", "Priya", "Falcon"]

    for batch in range(100):
        company = Company(canonical_name=f"Company {batch}", hq="Chennai")

        prompts = [
            make_claim(
                company.id,
                BlockKind.questions_hr,
                f"Question {i} for company {batch}?",
                last_confirmed_at=now,
            )
            for i in range(rng.randint(1, 3))
        ]
        grounding = [
            make_claim(
                company.id,
                rng.choice([BlockKind.products, BlockKind.tech_stack, BlockKind.process]),
                f"Fact {i}: they build widget {i}.",
                structured={"widget": i},
                last_confirmed_at=now,
            )
            for i in range(rng.randint(3, 6))
        ]

        raw_points = []
        for _ in range(rng.randint(1, 5)):
            # Roughly half the proposals carry something the model made up.
            angle = "Build the answer around widget 0."
            if rng.random() < 0.5:
                angle += " " + rng.choice(
                    [
                        f"They employ {rng.choice(invented_numbers)} people.",
                        f"Mention their {rng.choice(invented_names)} work.",
                    ]
                )
            raw_points.append(
                {
                    "prompt_claim_id": str(
                        rng.choice(prompts).id if rng.random() < 0.8 else uuid.uuid4()
                    ),
                    "suggested_angle": angle,
                    "grounding_claim_ids": [
                        str(rng.choice(grounding).id if rng.random() < 0.8 else uuid.uuid4())
                    ],
                    "likely_followups": (
                        [f"What about {rng.choice(invented_names)}?"] if rng.random() < 0.3 else []
                    ),
                    "avoid_text": None,
                    "avoid_grounding_claim_ids": [],
                }
            )

        outcome = talking_points.validate_proposal(
            {"points": raw_points}, company, prompts, grounding, now=now
        )

        permitted_questions = {c.text for c in prompts}
        offered_ids = {str(c.id) for c in grounding}

        for point in outcome.points:
            assert point.prompt in permitted_questions, (
                f"batch {batch}: a question reached a student that no report contained: "
                f"{point.prompt!r}"
            )
            assert set(point.grounding_claim_ids) <= offered_ids, (
                f"batch {batch}: grounding outside the offered set"
            )

            grounded = [c for c in grounding if str(c.id) in set(point.grounding_claim_ids)]
            haystack = talking_points.build_haystack(grounded, company)
            for text in [point.suggested_angle, *point.likely_followups]:
                assert talking_points.ungrounded_terms(text, haystack) == [], (
                    f"batch {batch}: ungrounded term reached a student in {text!r}"
                )


def test_gate_a_talking_point_question_is_always_a_claim(now):
    """AC-15.6d — the question is evidence, not generation.

    §6.6 lets a model write the framing. What a company *asks* is knowledge,
    and knowledge comes from the corpus. A model that returned a plausible
    variant of a real question would have authored a fact about this company's
    process while appearing to follow every other rule.
    """
    company = Company(canonical_name="Acme")
    prompt = make_claim(
        company.id, BlockKind.questions_hr, "Why Acme?", last_confirmed_at=now
    )
    fact = make_claim(company.id, BlockKind.products, "Ships a CRM.", last_confirmed_at=now)

    proposal = {
        "points": [
            {
                "prompt_claim_id": str(prompt.id),
                # The model tries to reword the question it was given.
                "suggested_angle": "Lead with the CRM.",
                "grounding_claim_ids": [str(fact.id)],
                "likely_followups": [],
                "avoid_text": None,
                "avoid_grounding_claim_ids": [],
            }
        ]
    }
    outcome = talking_points.validate_proposal(proposal, company, [prompt], [fact], now=now)

    assert outcome.points[0].prompt == "Why Acme?"
    assert outcome.points[0].prompt_claim_id == prompt.id


def test_gate_company_stated_grounding_is_never_a_confirmed_talking_point(now):
    """AC-15.7b — a point built on the company's own words is an attribution.

    Official culture and growth material is strong evidence about what a
    company SAYS and weak evidence about whether it is true. A talking point
    built only on that inherits the stance, all the way through render.
    """
    company = Company(canonical_name="Acme")
    prompt = make_claim(company.id, BlockKind.questions_hr, "Why Acme?", last_confirmed_at=now)
    stated = make_claim(
        company.id,
        BlockKind.culture,
        "We invest heavily in mentorship.",
        stance=stance_for(SourceType.official, BlockKind.culture),
        last_confirmed_at=now,
    )
    assert stated.stance is Stance.company_stated

    outcome = talking_points.validate_proposal(
        {
            "points": [
                {
                    "prompt_claim_id": str(prompt.id),
                    "suggested_angle": "Ask what mentorship looks like day to day.",
                    "grounding_claim_ids": [str(stated.id)],
                    "likely_followups": [],
                    "avoid_text": None,
                    "avoid_grounding_claim_ids": [],
                }
            ]
        },
        company,
        [prompt],
        [stated],
        now=now,
    )

    assert outcome.points[0].stance is Stance.company_stated
    rendered = render_talking_points(outcome.points, {stated.id: stated, prompt.id: prompt}, now)
    assert rendered[0].stance is Stance.company_stated


def test_gate_a_stored_point_is_still_suppressed_when_its_grounding_ages(now):
    """AC-15.6e — generation does not weaken the read-time rule.

    A point can be perfectly valid the night it is written and unsafe to say
    out loud two weeks later. Writing rows must never become a way to route
    around the freshness rule that the five existing gates enforce.
    """
    company = Company(canonical_name="Acme")
    prompt = make_claim(company.id, BlockKind.questions_hr, "Why Acme?", last_confirmed_at=now)
    recent = make_claim(
        company.id,
        BlockKind.recent_work,
        "Shipped a platform release.",
        last_confirmed_at=now,
        ttl_days=14,
    )

    outcome = talking_points.validate_proposal(
        {
            "points": [
                {
                    "prompt_claim_id": str(prompt.id),
                    "suggested_angle": "Bring up the platform release.",
                    "grounding_claim_ids": [str(recent.id)],
                    "likely_followups": [],
                    "avoid_text": None,
                    "avoid_grounding_claim_ids": [],
                }
            ]
        },
        company,
        [prompt],
        [recent],
        now=now,
    )
    assert len(outcome.points) == 1

    later = now + timedelta(days=30)
    by_id = {recent.id: recent, prompt.id: prompt}
    assert render_talking_points(outcome.points, by_id, later) == []


def test_gate_one_stale_grounding_claim_sinks_the_whole_point(now):
    company = Company(canonical_name="Acme")
    fresh = make_claim(company.id, BlockKind.products, "Ships a CRM.", last_confirmed_at=now)
    stale = make_claim(
        company.id,
        BlockKind.recent_work,
        "Launched X.",
        last_confirmed_at=days_ago(now, 400),
        ttl_days=14,
    )
    point = _talking_point(company.id, [fresh.id, stale.id])
    rendered = render_talking_points([point], {fresh.id: fresh, stale.id: stale}, now)
    assert rendered == []


# ─────────────────────────────────────────────────────────────
#  AC-15.7 — official is not "verified"
# ─────────────────────────────────────────────────────────────


def test_gate_company_stated_claims_never_reach_confirmed(now):
    """Official culture/growth material can never be styled as verified fact."""
    company = Company(canonical_name="Acme")
    for block in (BlockKind.culture, BlockKind.growth):
        claim = make_claim(
            company.id,
            block,
            "We invest heavily in mentorship.",
            stance=stance_for(SourceType.official, block),
            last_confirmed_at=now,
        )
        assert claim.stance is Stance.company_stated

        # Even several independent official pages must not confirm it.
        sources = [
            make_source(claim, SourceType.official, extraction_validated=True, origin=f"url:{i}")
            for i in range(4)
        ]
        apply(claim, verify(claim, sources, now=now))
        assert claim.verification_state is not VerificationState.confirmed, block

        page = assemble_page(
            company=company, claims=[claim], sources_by_claim={claim.id: sources}, now=now
        )
        for fact_block in page.fact_blocks.values():
            for rendered in fact_block.claims:
                if rendered.stance is Stance.company_stated:
                    assert rendered.verification_state is not VerificationState.confirmed


def test_gate_no_company_stated_claim_is_confirmed_across_a_sweep(now):
    """Sweep every block: `company_stated` + `confirmed` must never co-occur."""
    company = Company(canonical_name="Acme")
    claims, sources = [], {}
    for block in BlockKind:
        claim = make_claim(
            company.id,
            block,
            f"official line on {block.value}",
            stance=stance_for(SourceType.official, block),
            last_confirmed_at=now,
        )
        srcs = [
            make_source(claim, SourceType.official, extraction_validated=True, origin=f"u{i}")
            for i in range(3)
        ]
        apply(claim, verify(claim, srcs, now=now))
        claims.append(claim)
        sources[claim.id] = srcs

    page = assemble_page(company=company, claims=claims, sources_by_claim=sources, now=now)
    offenders = [
        c
        for b in page.fact_blocks.values()
        for c in b.claims
        if c.stance is Stance.company_stated and c.verification_state is VerificationState.confirmed
    ]
    assert offenders == []


# ─────────────────────────────────────────────────────────────
#  AC-15.4 / AC-15.1 — provenance on every rendered fact
# ─────────────────────────────────────────────────────────────


def test_gate_every_rendered_fact_has_a_resolvable_source_and_date(now):
    """AC-15.1 — 100% of rendered facts carry a source and a date."""
    company = Company(canonical_name="Acme")
    claims, sources = [], {}
    for i, block in enumerate(BlockKind):
        claim = make_claim(company.id, block, f"fact {i}", last_confirmed_at=now)
        srcs = [make_source(claim, origin=f"candidate:{i}", retrieved_at=now)]
        apply(claim, verify(claim, srcs, now=now))
        claims.append(claim)
        sources[claim.id] = srcs

    page = assemble_page(company=company, claims=claims, sources_by_claim=sources, now=now)
    for block in page.fact_blocks.values():
        for rendered in block.claims:
            assert rendered.sources, f"{rendered.text} has no source"
            assert rendered.freshest_source_at is not None
            for source in rendered.sources:
                assert source["source_type"]
                assert source["retrieved_at"]


def test_gate_single_source_facts_are_marked_reported_for_the_community_tray(now):
    """AC-15.4 — one-source facts must be distinguishable so the UI can
    segregate them. A single rumour never looks like an established fact."""
    company = Company(canonical_name="Acme")
    claim = make_claim(company.id, BlockKind.process, "single report", last_confirmed_at=now)
    sources = [make_source(claim, origin="candidate:a", retrieved_at=now)]
    apply(claim, verify(claim, sources, now=now))

    page = assemble_page(
        company=company, claims=[claim], sources_by_claim={claim.id: sources}, now=now
    )
    rendered = page.fact_blocks[BlockKind.process].claims[0]
    assert rendered.corroboration_count == 1
    assert rendered.verification_state is VerificationState.reported


def test_gate_confidence_is_never_exposed_to_the_student(now):
    """The student sees `11 reports`, never `confidence = 0.8237`."""
    from backend_M15_Company_Guider.models import RenderedClaim

    assert "confidence" not in RenderedClaim.model_fields

    company = Company(canonical_name="Acme")
    claim = make_claim(company.id, BlockKind.process, "four rounds", last_confirmed_at=now)
    sources = [make_source(claim, origin="candidate:a", retrieved_at=now)]
    apply(claim, verify(claim, sources, now=now))
    page = assemble_page(
        company=company, claims=[claim], sources_by_claim={claim.id: sources}, now=now
    )
    payload = page.model_dump_json()
    assert "confidence" not in payload
    assert "entailment" not in payload
