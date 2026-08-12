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

import pytest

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
