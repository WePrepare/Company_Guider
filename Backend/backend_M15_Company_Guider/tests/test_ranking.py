"""Likely-question ranking (§6.9, §17.9 · FR-15.10).

The property §12 asks for by name is **monotonicity in gap severity**: raising a
candidate's gap on a topic must never push that topic's question *down* the
page. It is the term that makes the ranking ours rather than a frequency list,
and it is the one that silently stops working when a weight is retuned.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from backend_M15_Company_Guider.models import BlockKind, Claim, ClaimSource, VerificationState
from backend_M15_Company_Guider.ranking import (
    GAP_BOOST,
    QUESTION_BLOCKS,
    gap_severity,
    rank_questions,
    role_match,
    topic_of,
    topics_of,
    worst_gap,
)

from .conftest import days_ago, make_claim, make_source


def _question(
    company_id: uuid.UUID,
    text: str,
    *,
    topic: str,
    block: BlockKind = BlockKind.questions_tech,
    corroboration: int = 1,
    state: VerificationState = VerificationState.confirmed,
    variant_id: uuid.UUID | None = None,
    confirmed_at: datetime | None = None,
):
    claim = make_claim(
        company_id,
        block=block,
        text=text,
        structured={"topic": topic},
        last_confirmed_at=confirmed_at,
    )
    claim.corroboration_count = corroboration
    claim.verification_state = state
    claim.drive_variant_id = variant_id
    return claim


def _sources(*claims_and_dates) -> dict[uuid.UUID, list[ClaimSource]]:
    out: dict[uuid.UUID, list[ClaimSource]] = {}
    for claim, retrieved_at in claims_and_dates:
        out[claim.id] = [make_source(claim, retrieved_at=retrieved_at)]
    return out


def test_gap_severity_lifts_a_question(company, now):
    """The last term, doing the only job it exists for.

    Equal frequency, so the gap is what separates them — which is the case
    §6.9's 0.10 weight can actually decide. See the ceiling test below.
    """
    recursion = _question(company.id, "Reverse a linked list", topic="recursion", corroboration=3)
    arrays = _question(company.id, "Rotate an array", topic="arrays", corroboration=3)
    claims = [arrays, recursion]
    sources = _sources((recursion, now), (arrays, now))

    # Tied on every term, so the deterministic tiebreak decides and the order is
    # the same on every request — a page that reshuffles on refresh reads as
    # broken, whatever the scores were.
    flat = rank_questions(claims, sources, now=now)
    assert [s.claim.text for s in flat] == ["Reverse a linked list", "Rotate an array"]
    assert flat[0].matches_gap is False

    # A candidate weak on recursion and strong on arrays sees it flip.
    ranked = rank_questions(
        claims, sources, candidate_mastery={"recursion": 0.1, "arrays": 0.95}, now=now
    )
    assert ranked[0].claim.text == "Reverse a linked list"
    assert ranked[0].matches_gap is True
    assert "recursion" in ranked[0].reason


def test_the_gap_lifts_a_comparable_question_over_a_more_common_one(company, now):
    """The multiplier doing what the additive term could not (§17.9b).

    5 reports against 7 is a real frequency gap, and a maximally-weak topic must
    be able to overcome it — otherwise the ranking is a frequency list wearing a
    personalisation label.
    """
    weak_topic = _question(company.id, "Your weakest", topic="recursion", corroboration=5)
    common = _question(company.id, "Slightly more common", topic="arrays", corroboration=7)
    sources = _sources((weak_topic, now), (common, now))

    assert [s.claim.text for s in rank_questions([weak_topic, common], sources, now=now)] == [
        "Slightly more common",
        "Your weakest",
    ]

    ranked = rank_questions(
        [weak_topic, common],
        sources,
        candidate_mastery={"recursion": 0.0, "arrays": 1.0},
        now=now,
    )
    assert ranked[0].claim.text == "Your weakest"


def test_a_gap_cannot_resurrect_a_question_the_company_barely_asks(company, now):
    """The property multiplying buys and adding could not (§17.9b).

    A near-zero likelihood stays near-zero however weak the student is, so
    nothing irrelevant is ever personalised onto the top of the page. This is
    the test that must fail if someone converts the boost back to a sum.
    """
    ancient = _question(
        company.id,
        "Asked once, years ago",
        topic="recursion",
        corroboration=1,
        confirmed_at=days_ago(now, 1400),
    )
    staple = _question(company.id, "Asked by everyone", topic="arrays", corroboration=20)
    sources = _sources((ancient, days_ago(now, 1400)), (staple, now))

    ranked = rank_questions(
        [ancient, staple],
        sources,
        candidate_mastery={"recursion": 0.0, "arrays": 1.0},
        now=now,
    )
    assert ranked[0].claim.text == "Asked by everyone"
    # Still flagged as the gap — the student sees the flag, just not the top
    # slot. Ranking orders; it never hides (§17.9).
    assert next(s for s in ranked if s.claim is ancient).matches_gap is True


def test_the_boost_is_bounded_and_proportional(company, now):
    """A maximally-weak topic is worth exactly `1 + GAP_BOOST`, no more.

    Pinned as a ratio rather than as two orderings because the bound is the
    safety argument: it is what lets §17.9b call 0.6 decisive-but-safe, and a
    future change to it should be a decision someone takes on purpose.
    """
    claim = _question(company.id, "One question", topic="recursion", corroboration=4)
    sources = _sources((claim, now))

    flat = rank_questions([claim], sources, now=now)[0].score
    boosted = rank_questions(
        [claim], sources, candidate_mastery={"recursion": 0.0}, now=now
    )[0].score

    assert boosted == pytest.approx(flat * (1 + GAP_BOOST))
    # Likelihood alone never exceeds 1, so the score never exceeds the bound.
    assert 0.0 < flat <= 1.0
    assert boosted <= 1.0 + GAP_BOOST


@pytest.mark.parametrize("theta", [1.0, 0.8, 0.6, 0.4, 0.2, 0.0])
def test_rank_is_monotonic_in_gap_severity(company, now, theta):
    """Lowering θ on a topic never lowers that question's position (§12).

    Asserted as a position, not a score: the score is internal and a test that
    pins it would fail on any reweighting, which is exactly the change this
    property is supposed to survive.
    """
    target = _question(company.id, "Explain recursion", topic="recursion")
    others = [
        _question(company.id, f"Question {i}", topic=f"topic{i}", corroboration=i + 2)
        for i in range(4)
    ]
    claims = [target, *others]
    sources = _sources(*((c, now) for c in claims))

    baseline = [s.claim.id for s in rank_questions(claims, sources, now=now)].index(target.id)
    with_gap = [
        s.claim.id
        for s in rank_questions(claims, sources, candidate_mastery={"recursion": theta}, now=now)
    ].index(target.id)

    assert with_gap <= baseline


def test_recency_outranks_a_stale_favourite(company, now):
    """A question asked twice this season beats one asked twice three years ago."""
    old = _question(
        company.id,
        "Old favourite",
        topic="strings",
        corroboration=2,
        confirmed_at=days_ago(now, 1100),
    )
    fresh = _question(
        company.id, "Asked this season", topic="dp", corroboration=2, confirmed_at=now
    )
    sources = _sources((old, days_ago(now, 1100)), (fresh, now))

    ranked = rank_questions([old, fresh], sources, now=now)
    assert ranked[0].claim.text == "Asked this season"


def test_a_claim_from_another_variant_scores_zero_on_role(company, now):
    """TCS NQT evidence must not be treated as TCS Digital evidence (§3.2.2)."""
    nqt = uuid.uuid4()
    digital = uuid.uuid4()

    mine = _question(company.id, "Ours", topic="arrays", variant_id=digital)
    theirs = _question(company.id, "Theirs", topic="arrays", variant_id=nqt)
    company_wide = _question(company.id, "Either", topic="arrays")

    assert role_match(mine, digital) == 1.0
    assert role_match(theirs, digital) == 0.0
    assert role_match(company_wide, digital) == 0.5
    # With no variant asked for, company-wide evidence is the safer default.
    assert role_match(company_wide, None) == 1.0
    assert role_match(mine, None) == 0.5

    sources = _sources((mine, now), (theirs, now), (company_wide, now))
    ranked = rank_questions([theirs, company_wide, mine], sources, variant_id=digital, now=now)
    assert [s.claim.text for s in ranked] == ["Ours", "Either", "Theirs"]


def test_ranking_orders_but_never_filters(company, now):
    """Every non-rejected question survives, however badly it scores (§17.9)."""
    good = _question(company.id, "Popular", topic="arrays", corroboration=9)
    weak = _question(
        company.id,
        "One student, long ago",
        topic="apl",
        corroboration=1,
        state=VerificationState.reported,
        confirmed_at=days_ago(now, 900),
    )
    sources = _sources((good, now), (weak, days_ago(now, 900)))

    ranked = rank_questions([good, weak], sources, now=now)
    assert len(ranked) == 2
    assert ranked[-1].claim.text == "One student, long ago"


def test_rejected_questions_are_never_ranked(company, now):
    """`rejected` is never rendered anywhere (§6.4)."""
    ok = _question(company.id, "Fine", topic="arrays")
    bad = _question(company.id, "Rejected", topic="arrays", state=VerificationState.rejected)
    sources = _sources((ok, now), (bad, now))

    ranked = rank_questions([ok, bad], sources, now=now)
    assert [s.claim.text for s in ranked] == ["Fine"]


def test_only_question_blocks_are_ranked(company, now):
    """`technical` is topic evidence, not a question (§6.5)."""
    process = make_claim(company.id, block=BlockKind.process, text="Four rounds")
    technical = make_claim(
        company.id, block=BlockKind.technical, text="Round 2 covered arrays",
        structured={"topic": "arrays"},
    )
    hr = _question(company.id, "Why us?", topic="motivation", block=BlockKind.questions_hr)

    ranked = rank_questions([process, technical, hr], _sources((hr, now)), now=now)
    assert [s.claim.block for s in ranked] == [BlockKind.questions_hr]
    assert set(QUESTION_BLOCKS) == {BlockKind.questions_tech, BlockKind.questions_hr}


def test_missing_m04_leaves_the_gap_term_flat(company, now):
    """No profile is a narrower answer, never an invented one (§10, Rule 2)."""
    assert gap_severity("recursion", None) == 0.0
    assert gap_severity(None, {"recursion": 0.2}) == 0.0
    # A topic M04 has never seen contributes nothing rather than a guess.
    assert gap_severity("apl", {"recursion": 0.2}) == 0.0

    a = _question(company.id, "A", topic="recursion", corroboration=5)
    b = _question(company.id, "B", topic="arrays", corroboration=2)
    sources = _sources((a, now), (b, now))

    without = [s.claim.text for s in rank_questions([a, b], sources, now=now)]
    with_empty = [
        s.claim.text for s in rank_questions([a, b], sources, candidate_mastery={}, now=now)
    ]
    assert without == with_empty == ["A", "B"]


def test_no_score_reaches_the_page(client, session, company, now):
    """The API exposes an ordering and a reason — never the arithmetic (§6.4)."""
    claim = _question(company.id, "Why this company?", topic="motivation",
                      block=BlockKind.questions_hr, corroboration=4)
    session.add(claim)
    session.commit()
    session.add(make_source(claim, retrieved_at=datetime.now(UTC) - timedelta(days=3)))
    session.commit()

    response = client.get(f"/v1/companies/{company.id}/questions")
    assert response.status_code == 200

    body = response.json()
    assert len(body) == 1
    assert body[0]["text"] == "Why this company?"
    assert body[0]["reason"]
    assert not {"score", "confidence", "trust", "source_trust"} & set(body[0])


def test_questions_endpoint_404s_for_an_unknown_company(client):
    assert client.get(f"/v1/companies/{uuid.uuid4()}/questions").status_code == 404


def test_page_carries_the_same_order_as_the_endpoint(client, session, company, now):
    """One ranking, two doors — a page that disagreed with its own endpoint
    would make "ranked for you" a per-screen accident."""
    for index, (text, topic, count) in enumerate(
        [("First", "arrays", 7), ("Second", "strings", 3), ("Third", "dp", 1)]
    ):
        claim = _question(company.id, text, topic=topic, corroboration=count)
        session.add(claim)
        session.commit()
        session.add(make_source(claim, origin=f"candidate:{index}"))
        session.commit()

    page = client.get(f"/v1/companies/{company.id}/page").json()
    listed = client.get(f"/v1/companies/{company.id}/questions").json()

    assert [q["text"] for q in page["ranked_questions"]] == [q["text"] for q in listed]
    assert [q["text"] for q in listed] == ["First", "Second", "Third"]


def test_a_question_carries_the_topics_of_the_round_it_came_from():
    """FR-15.10 was inert: question claims were built with only `round_kind`,
    so `topics_of()` returned nothing for every one of them, `gap_severity`
    was always 0, and the ranking looked fully wired while producing the same
    order for every student on the platform.

    Students tag the ROUND, not each question, so a question inherits its
    round's topics — all of them, because the corpus does not know which one
    it was about.
    """
    claim = Claim(
        company_id=uuid.uuid4(),
        block=BlockKind.questions_tech,
        text="Reverse a linked list",
        structured={"round_kind": "technical", "topics": ["recursion", "strings"]},
    )
    assert topics_of(claim) == ["recursion", "strings"]
    # Ambiguous, so no single topic is claimed.
    assert topic_of(claim) is None


def test_a_single_topic_round_names_its_topic():
    claim = Claim(
        company_id=uuid.uuid4(),
        block=BlockKind.questions_tech,
        text="Reverse a linked list",
        structured={"round_kind": "technical", "topics": ["recursion"], "topic": "recursion"},
    )
    assert topic_of(claim) == "recursion"


def test_the_worst_gap_wins_and_names_itself():
    """Max rather than mean: a question from a round covering recursion and
    strings is worth surfacing if the student is weak on EITHER, and averaging
    would let a strong topic hide a weak one."""
    gap, topic = worst_gap(["recursion", "strings"], {"recursion": 0.1, "strings": 0.95})

    assert topic == "recursion"
    assert gap == pytest.approx(0.9)


def test_no_measured_topic_is_no_boost_not_a_guessed_one():
    gap, topic = worst_gap(["recursion"], {})
    assert (gap, topic) == (0.0, None)
