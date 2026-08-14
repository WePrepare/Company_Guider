"""Talking-point generation — spec §6.6.

The gate tests live in test_gates.py. These cover the machinery underneath
them: which claims are offered to a model, what the schema constrains, and
what each of the five validation screens rejects.
"""

from __future__ import annotations

import uuid

import pytest

from backend_M15_Company_Guider import llm, service, talking_points
from backend_M15_Company_Guider.models import (
    BlockKind,
    Stance,
    VerificationState,
)
from backend_M15_Company_Guider.trust import ttl_days_for

from .conftest import StubLLM, days_ago, make_claim, make_source


def _fact(company_id, block, text, **kw):
    kw.setdefault("ttl_days", ttl_days_for(block) or 3650)
    return make_claim(company_id, block, text, **kw)


_DEFAULT_ANGLE = "Build the answer around their low-code platform."


def _proposal(prompt_id, grounding_ids, angle=_DEFAULT_ANGLE, **kw):
    point = {
        "prompt_claim_id": str(prompt_id),
        "suggested_angle": angle,
        "grounding_claim_ids": [str(g) for g in grounding_ids],
        "likely_followups": kw.get("followups", ["What interests you about that?"]),
        "avoid_text": kw.get("avoid_text"),
        "avoid_grounding_claim_ids": [str(g) for g in kw.get("avoid_ids", [])],
    }
    return {"points": [point]}


# ─────────────────────────────────────────────────────────────
#  SELECTION
# ─────────────────────────────────────────────────────────────


def test_prompts_come_from_the_corpus_not_the_model(company, now):
    """The question is a claim. A model is never asked what a company asks."""
    asked_often = _fact(
        company.id, BlockKind.questions_hr, "Why Zoho and not a bigger company?",
        last_confirmed_at=now,
    )
    asked_often.corroboration_count = 7
    asked_once = _fact(
        company.id, BlockKind.questions_hr, "What are your hobbies?", last_confirmed_at=now
    )
    asked_once.corroboration_count = 1
    a_fact = _fact(company.id, BlockKind.products, "Ships a CRM.", last_confirmed_at=now)

    prompts = talking_points.select_prompt_claims([asked_once, a_fact, asked_often], now)

    assert [p.text for p in prompts] == [
        "Why Zoho and not a bigger company?",
        "What are your hobbies?",
    ]
    assert a_fact not in prompts


def test_stale_and_rejected_claims_are_never_offered(company, now):
    fresh = _fact(company.id, BlockKind.products, "Ships a CRM.", last_confirmed_at=now)
    stale = _fact(
        company.id, BlockKind.recent_work, "Launched X.",
        last_confirmed_at=days_ago(now, 400), ttl_days=14,
    )
    rejected = _fact(company.id, BlockKind.products, "Invented.", last_confirmed_at=now)
    rejected.verification_state = VerificationState.rejected

    offered = talking_points.select_grounding_claims([fresh, stale, rejected], now)

    assert offered == [fresh]


def test_one_noisy_block_cannot_crowd_out_the_others(company, now):
    """A four-round drive produces a dozen identical-ranking `technical`
    claims. Ranked purely by strength they fill the whole menu and the model
    writes four variations on "revise arrays" — grounded, and useless."""
    noisy = [
        _fact(
            company.id,
            BlockKind.technical,
            f"Round {i} covers topic {i}.",
            last_confirmed_at=now,
        )
        for i in range(20)
    ]
    product = _fact(company.id, BlockKind.products, "Ships a CRM.", last_confirmed_at=now)
    culture = _fact(
        company.id, BlockKind.culture, "Small teams, heavy ownership.", last_confirmed_at=now
    )

    offered = talking_points.select_grounding_claims([*noisy, product, culture], now)

    assert product in offered
    assert culture in offered
    assert len(offered) == talking_points.MAX_GROUNDING
    blocks = {c.block for c in offered}
    assert {BlockKind.technical, BlockKind.products, BlockKind.culture} <= blocks


def test_compensation_and_eligibility_are_not_grounding(company, now):
    """A cutoff is a fact to read, not an angle to take."""
    pay = _fact(
        company.id, BlockKind.compensation, "Package offered: 9.0 LPA.", last_confirmed_at=now
    )
    cutoff = _fact(company.id, BlockKind.eligibility, "60% throughout.", last_confirmed_at=now)

    assert talking_points.select_grounding_claims([pay, cutoff], now) == []


# ─────────────────────────────────────────────────────────────
#  SCHEMA
# ─────────────────────────────────────────────────────────────


def test_schema_enumerates_the_offered_claim_ids(company, now):
    """A hallucinated claim id is not caught downstream — it cannot be produced."""
    prompt = _fact(company.id, BlockKind.questions_hr, "Why us?", last_confirmed_at=now)
    fact = _fact(company.id, BlockKind.products, "Ships a CRM.", last_confirmed_at=now)

    schema = talking_points.build_schema([prompt], [fact])
    item = schema["properties"]["points"]["items"]

    assert item["properties"]["prompt_claim_id"]["enum"] == [str(prompt.id)]
    assert item["properties"]["grounding_claim_ids"]["items"]["enum"] == [str(fact.id)]
    assert item["additionalProperties"] is False


def test_schema_uses_no_unsupported_constraints(company, now):
    """`minItems` / `maxLength` are not supported by structured outputs.

    A schema the API rejects is a 400 in a nightly batch, which shows up as a
    silent gap in tomorrow's pages rather than as an error anyone sees.
    """
    prompt = _fact(company.id, BlockKind.questions_hr, "Why us?", last_confirmed_at=now)
    fact = _fact(company.id, BlockKind.products, "Ships a CRM.", last_confirmed_at=now)

    rendered = repr(talking_points.build_schema([prompt], [fact]))
    for unsupported in ("minItems", "maxItems", "minLength", "maxLength", "minimum", "maximum"):
        assert unsupported not in rendered


def test_cache_breakpoint_is_only_set_when_it_would_do_something():
    """Cache minimums are not monotonic: 512 on Opus 5, 1024 on Sonnet 5,
    4096 on Haiku 4.5. Below the bar the API caches nothing and says nothing.

    So the breakpoint is a decision, not a habit. The talking-point system
    prompt happens to clear Opus 5's bar and not Sonnet 5's — which is fine and
    is NOT a reason to pad it: the saving on a hundred-company batch is a
    fraction of a rupee, and a padded prompt is a worse prompt.
    """
    assert llm.should_cache_system("short", "claude-sonnet-5") is False
    assert llm.should_cache_system("x" * 20_000, "claude-sonnet-5") is True
    assert llm.should_cache_system("x" * 20_000, "claude-haiku-4-5") is True
    assert llm.should_cache_system("x" * 5_000, "claude-haiku-4-5") is False
    assert llm.should_cache_system(talking_points.SYSTEM_PROMPT, "claude-opus-5") is True


# ─────────────────────────────────────────────────────────────
#  THE NUMBER / PROPER-NOUN SCREEN
# ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Build around their low-code platform.", []),
        ("They have 4000 engineers.", ["4000"]),
        ("Mention their work with Salesforce.", ["Salesforce"]),
        ("They run a 3 round process.", []),
        ("Their Bengaluru office is growing.", ["Bengaluru"]),
        ("You should lead with a project.", []),
        ("Zoho refuses outside funding.", []),
    ],
)
def test_ungrounded_terms(company, now, text, expected):
    grounding = [
        _fact(
            company.id, BlockKind.products,
            "Builds an in-house low-code platform and refuses outside funding.",
            last_confirmed_at=now,
        ),
        _fact(
            company.id, BlockKind.process, "The process has 3 rounds.",
            structured={"round_count": 3}, last_confirmed_at=now,
        ),
    ]
    haystack = talking_points.build_haystack(grounding, company)
    assert talking_points.ungrounded_terms(text, haystack) == expected


def test_numbers_in_structured_data_count_as_grounding(company, now):
    """A round count lives in `structured`, not in the sentence."""
    claim = _fact(
        company.id, BlockKind.process, "The process has four rounds.",
        structured={"round_count": 4}, last_confirmed_at=now,
    )
    haystack = talking_points.build_haystack([claim], company)
    assert talking_points.ungrounded_terms("Expect 4 rounds.", haystack) == []


def test_sentence_initial_capitals_are_not_proper_nouns(company, now):
    claim = _fact(company.id, BlockKind.products, "Ships a CRM.", last_confirmed_at=now)
    haystack = talking_points.build_haystack([claim], company)
    assert talking_points.ungrounded_terms("Ships matter. Practise the pitch.", haystack) == []


# ─────────────────────────────────────────────────────────────
#  VALIDATION SCREENS
# ─────────────────────────────────────────────────────────────


@pytest.fixture(name="menu")
def menu_fixture(company, now):
    prompt = _fact(
        company.id, BlockKind.questions_hr, "Why Zoho and not a bigger company?",
        last_confirmed_at=now,
    )
    prompt.corroboration_count = 7
    platform = _fact(
        company.id, BlockKind.products,
        "Builds an in-house low-code platform and refuses outside funding.",
        last_confirmed_at=now,
    )
    tip = _fact(
        company.id, BlockKind.tips, "Saying you applied for the location landed badly.",
        last_confirmed_at=now,
    )
    return {"prompts": [prompt], "grounding": [platform, tip]}


def _validate(proposal, company, menu, now, **kw):
    return talking_points.validate_proposal(
        proposal, company, menu["prompts"], menu["grounding"], now=now, **kw
    )


def test_a_clean_proposal_is_accepted(company, menu, now):
    outcome = _validate(
        _proposal(menu["prompts"][0].id, [menu["grounding"][0].id]), company, menu, now
    )
    assert len(outcome.points) == 1
    point = outcome.points[0]
    assert point.prompt == "Why Zoho and not a bigger company?"
    assert point.prompt_claim_id == menu["prompts"][0].id
    assert point.stance is Stance.fact


def test_prompt_text_is_copied_from_the_claim_not_the_model(company, menu, now):
    """A model that echoed a subtly different question would have authored a
    fact about what this company asks."""
    proposal = _proposal(menu["prompts"][0].id, [menu["grounding"][0].id])
    outcome = _validate(proposal, company, menu, now)
    assert outcome.points[0].prompt == menu["prompts"][0].text


def test_unoffered_prompt_is_rejected(company, menu, now):
    outcome = _validate(_proposal(uuid.uuid4(), [menu["grounding"][0].id]), company, menu, now)
    assert outcome.points == []
    assert outcome.rejections[0].screen == "prompt_not_offered"


def test_ungrounded_point_is_rejected(company, menu, now):
    outcome = _validate(_proposal(menu["prompts"][0].id, []), company, menu, now)
    assert outcome.points == []
    assert outcome.rejections[0].screen == "ungrounded"


def test_unoffered_grounding_is_rejected(company, menu, now):
    outcome = _validate(_proposal(menu["prompts"][0].id, [uuid.uuid4()]), company, menu, now)
    assert outcome.points == []
    assert outcome.rejections[0].screen == "grounding_not_offered"


def test_invented_number_is_rejected(company, menu, now):
    outcome = _validate(
        _proposal(
            menu["prompts"][0].id, [menu["grounding"][0].id],
            angle="Mention that they employ 12000 people.",
        ),
        company, menu, now,
    )
    assert outcome.points == []
    assert outcome.rejections[0].screen == "ungrounded_term"
    assert "12000" in outcome.rejections[0].detail


def test_invented_product_name_is_rejected(company, menu, now):
    outcome = _validate(
        _proposal(
            menu["prompts"][0].id, [menu["grounding"][0].id],
            angle="Talk about their Creator suite.",
        ),
        company, menu, now,
    )
    assert outcome.points == []
    assert outcome.rejections[0].screen == "ungrounded_term"


def test_ungrounded_followup_sinks_the_point(company, menu, now):
    outcome = _validate(
        _proposal(
            menu["prompts"][0].id, [menu["grounding"][0].id],
            followups=["How would you extend their Analytics product?"],
        ),
        company, menu, now,
    )
    assert outcome.points == []
    assert outcome.rejections[0].screen == "ungrounded_term"


def test_duplicate_prompt_is_rejected(company, menu, now):
    proposal = _proposal(menu["prompts"][0].id, [menu["grounding"][0].id])
    proposal["points"].append(dict(proposal["points"][0]))
    outcome = _validate(proposal, company, menu, now)
    assert len(outcome.points) == 1
    assert outcome.rejections[0].screen == "duplicate_prompt"


def test_stale_grounding_is_rejected_at_write_time(company, menu, now):
    """Selection filtered these, but a batch run can straddle a TTL boundary."""
    stale = _fact(
        company.id, BlockKind.recent_work, "Launched a new platform.",
        last_confirmed_at=days_ago(now, 400), ttl_days=14,
    )
    menu["grounding"].append(stale)
    outcome = _validate(_proposal(menu["prompts"][0].id, [stale.id]), company, menu, now)
    assert outcome.points == []
    assert outcome.rejections[0].screen == "stale_grounding"


def test_avoid_line_fails_alone_and_the_point_survives(company, menu, now):
    """"Don't say X" is separable advice — losing it must not lose the coaching.

    Note "Hyderabad", not "Chennai": the company's own HQ is in the haystack by
    design, because naming the company you are interviewing at is not a
    fabrication risk. An invented second office is.
    """
    outcome = _validate(
        _proposal(
            menu["prompts"][0].id, [menu["grounding"][0].id],
            avoid_text="Don't mention their Hyderabad campus.",
            avoid_ids=[menu["grounding"][1].id],
        ),
        company, menu, now,
    )
    assert len(outcome.points) == 1
    assert outcome.points[0].avoid_text is None
    assert outcome.rejections[0].screen == "avoid_ungrounded_term"


def test_grounded_avoid_line_is_kept(company, menu, now):
    outcome = _validate(
        _proposal(
            menu["prompts"][0].id, [menu["grounding"][0].id],
            avoid_text="Don't say you applied for the location.",
            avoid_ids=[menu["grounding"][1].id],
        ),
        company, menu, now,
    )
    assert outcome.points[0].avoid_text == "Don't say you applied for the location."


def test_company_stated_grounding_makes_the_point_an_attribution(company, now):
    """Official culture material can never render as a verified fact."""
    prompt = _fact(company.id, BlockKind.questions_hr, "Why us?", last_confirmed_at=now)
    stated = _fact(
        company.id, BlockKind.culture, "We invest heavily in mentorship.",
        stance=Stance.company_stated, last_confirmed_at=now,
    )
    outcome = talking_points.validate_proposal(
        _proposal(prompt.id, [stated.id], angle="Ask what mentorship looks like in practice."),
        company, [prompt], [stated], now=now,
    )
    assert outcome.points[0].stance is Stance.company_stated


def test_freshest_grounding_at_is_the_oldest_link(company, menu, now):
    """Staleness is decided by the weakest link, not the strongest."""
    older = _fact(
        company.id, BlockKind.process, "The process has 3 rounds.",
        last_confirmed_at=days_ago(now, 30),
    )
    menu["grounding"].append(older)
    outcome = _validate(
        _proposal(menu["prompts"][0].id, [menu["grounding"][0].id, older.id]),
        company, menu, now,
    )
    assert outcome.points[0].freshest_grounding_at == days_ago(now, 30)


# ─────────────────────────────────────────────────────────────
#  SERVICE / DEGRADATION
# ─────────────────────────────────────────────────────────────


def _seed_generatable(session, company, now):
    prompt = _fact(
        company.id, BlockKind.questions_hr, "Why Zoho and not a bigger company?",
        last_confirmed_at=now,
    )
    prompt.corroboration_count = 7
    facts = [
        _fact(
            company.id,
            BlockKind.products,
            "Builds an in-house low-code platform.",
            last_confirmed_at=now,
        ),
        _fact(company.id, BlockKind.process, "The process has 3 rounds.", last_confirmed_at=now),
        _fact(
            company.id,
            BlockKind.tips,
            "Read their engineering blog first.",
            last_confirmed_at=now,
        ),
    ]
    for claim in [prompt, *facts]:
        session.add(claim)
        session.add(make_source(claim, retrieved_at=now))
    session.commit()
    return prompt, facts


def test_no_key_generates_nothing_and_records_why(session, company, now):
    prompt, _ = _seed_generatable(session, company, now)
    run = service.regenerate_talking_points(session, company.id, now=now)
    assert run is not None
    assert run.ok is False
    assert "ANTHROPIC_API_KEY" in run.reason


def test_no_key_degrades_the_page_instead_of_leaving_a_gap(session, company, now):
    _seed_generatable(session, company, now)
    page = service.get_company_page(session, company.id, now=now)
    assert page is not None
    assert page.talking_points == []
    assert [d.needs_module for d in page.degraded] == ["LLM"]
    assert "student reports" in page.degraded[0].explanation


def test_thin_corpus_generates_nothing_without_calling_a_model(session, company, now):
    claim = _fact(company.id, BlockKind.products, "Ships a CRM.", last_confirmed_at=now)
    session.add(claim)
    session.commit()

    stub = StubLLM()
    llm.set_llm(stub)
    run = service.regenerate_talking_points(session, company.id, now=now)

    assert run.reason == "insufficient_grounding"
    assert stub.calls == [], "a thin page must not cost anything"


def test_generation_persists_and_records_the_run(session, company, now):
    prompt, facts = _seed_generatable(session, company, now)
    stub = StubLLM(_proposal(prompt.id, [facts[0].id], angle="Lead with the low-code platform."))
    llm.set_llm(stub)

    run = service.regenerate_talking_points(session, company.id, now=now)

    assert run.ok is True
    assert run.accepted == 1
    assert run.proposed == 1
    page = service.get_company_page(session, company.id, now=now)
    assert len(page.talking_points) == 1
    assert page.talking_points[0].prompt_corroboration == 7
    assert page.degraded == []


def test_generation_records_the_bill(session, company, now):
    prompt, facts = _seed_generatable(session, company, now)
    llm.set_llm(StubLLM(_proposal(prompt.id, [facts[0].id], angle="Lead with the platform.")))
    service.regenerate_talking_points(session, company.id, now=now)

    from sqlmodel import select

    from backend_M15_Company_Guider.models import ModelCall

    calls = list(session.exec(select(ModelCall)))
    assert len(calls) == 1
    assert calls[0].job == llm.JOB_TALKING_POINTS
    assert calls[0].tokens_in == 100


def test_regeneration_replaces_rather_than_merges(session, company, now):
    prompt, facts = _seed_generatable(session, company, now)
    llm.set_llm(StubLLM(_proposal(prompt.id, [facts[0].id], angle="First angle.")))
    service.regenerate_talking_points(session, company.id, now=now)

    llm.set_llm(StubLLM(_proposal(prompt.id, [facts[1].id], angle="Second angle.")))
    service.regenerate_talking_points(session, company.id, now=now)

    page = service.get_company_page(session, company.id, now=now)
    assert [p.suggested_angle for p in page.talking_points] == ["Second angle."]


def test_a_refusal_is_recorded_and_nothing_is_written(session, company, now):
    _seed_generatable(session, company, now)
    llm.set_llm(StubLLM(ok=False, reason="refusal:cyber"))

    run = service.regenerate_talking_points(session, company.id, now=now)

    assert run.ok is False
    assert run.reason == "refusal:cyber"
    page = service.get_company_page(session, company.id, now=now)
    assert page.talking_points == []


def test_model_roster_follows_the_master_plan():
    """Tiers come from master plan §47.1, and stay a config value."""
    assert llm.model_for(llm.JOB_TALKING_POINTS) == "claude-sonnet-5"
    assert llm.model_for(llm.JOB_EXTRACTION) == "claude-haiku-4-5"


def test_haiku_takes_neither_effort_nor_adaptive_thinking():
    """Both are 400s on Haiku 4.5, and a 400 in a nightly job is a silent gap."""
    profile = llm.profile_for("claude-haiku-4-5")
    assert profile.supports_effort is False
    assert profile.supports_adaptive_thinking is False


def test_unknown_model_falls_back_to_the_safe_profile():
    profile = llm.profile_for("some-model-that-ships-next-year")
    assert profile.supports_effort is False
    assert profile.cache_min_tokens > 100_000


def test_generate_endpoint_returns_the_run(client, session, company, now):
    _seed_generatable(session, company, now)
    response = client.post(f"/v1/admin/companies/{company.id}/talking-points/generate")
    assert response.status_code == 200
    assert response.json()["ok"] is False  # no key configured, and it says so


def test_generate_endpoint_404s_for_an_unknown_company(client):
    response = client.post(f"/v1/admin/companies/{uuid.uuid4()}/talking-points/generate")
    assert response.status_code == 404
