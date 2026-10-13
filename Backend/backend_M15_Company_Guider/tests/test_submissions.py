"""Submission pipeline — spec §6.7, EC-15.21 / EC-15.22 / EC-15.23."""

from __future__ import annotations

import uuid
from datetime import date, timedelta

from backend_M15_Company_Guider.models import (
    BlockKind,
    Difficulty,
    ExperienceRating,
    ExperienceSubmissionIn,
    Outcome,
    RoundKind,
    SubmittedRoundIn,
)
from backend_M15_Company_Guider.submissions import (
    check_low_effort,
    check_plausibility,
    consistency_with_peers,
    extract_claims,
    find_duplicate,
    screen_narrative,
    to_rows,
    verify_submission,
)

TODAY = date(2026, 8, 13)
CANDIDATE = uuid.uuid4()
COMPANY = uuid.uuid4()


def _payload(**overrides) -> ExperienceSubmissionIn:
    base = dict(
        candidate_id=CANDIDATE,
        company_id=COMPANY,
        drive_date=date(2026, 8, 1),
        campus="Coimbatore",
        rounds=[
            SubmittedRoundIn(
                index=1,
                kind=RoundKind.written_test,
                duration_min=180,
                topics=["recursion", "strings"],
                remembered_questions=["Print a diamond pattern"],
                difficulty=Difficulty.medium,
            ),
            SubmittedRoundIn(index=2, kind=RoundKind.technical, duration_min=45, topics=["dbms"]),
            SubmittedRoundIn(
                index=3,
                kind=RoundKind.hr,
                duration_min=20,
                topics=["hr"],
                remembered_questions=["Why this company?"],
            ),
        ],
        outcome=Outcome.selected,
    )
    base.update(overrides)
    return ExperienceSubmissionIn(**base)


def test_clean_submission_has_no_flags():
    assert check_plausibility(_payload(), TODAY) == []


def test_future_drive_date_is_flagged():
    payload = _payload(drive_date=TODAY + timedelta(days=10))
    assert "drive_date_in_future" in check_plausibility(payload, TODAY)


def test_too_many_rounds_is_flagged():
    rounds = [SubmittedRoundIn(index=i, kind=RoundKind.technical) for i in range(1, 12)]
    flags = check_plausibility(_payload(rounds=rounds), TODAY)
    assert any(f.startswith("round_count_out_of_range") for f in flags)


def test_implausible_duration_is_flagged():
    payload = _payload(rounds=[SubmittedRoundIn(index=1, kind=RoundKind.coding, duration_min=5000)])
    flags = check_plausibility(payload, TODAY)
    assert any(f.startswith("implausible_duration") for f in flags)


def test_unknown_topic_is_flagged_not_rejected():
    """Students name things we haven't seen yet — flag for review, never reject."""
    payload = _payload(
        rounds=[SubmittedRoundIn(index=1, kind=RoundKind.coding, topics=["quantum yodelling"])]
    )
    flags = check_plausibility(payload, TODAY)
    assert "unknown_topic:quantum yodelling" in flags


def test_ratings_only_submission_is_accepted():
    """EC-15.21 — a rating is worth more than an abandoned form."""
    payload = _payload(rounds=[], ratings=ExperienceRating(overall=4))
    assert check_low_effort(payload) == []


def test_completely_empty_submission_is_flagged():
    payload = _payload(rounds=[], narrative=None, tip=None)
    assert "empty_submission" in check_low_effort(payload)


def test_narrative_naming_an_interviewer_is_flagged():
    """EC-15.22 — no personal data about interviewers, ever."""
    flags = screen_narrative("The interviewer Ramesh was very helpful throughout.")
    assert "possible_personal_name" in flags


def test_abusive_narrative_is_flagged_for_review():
    """EC-15.23 — verbatim rendering makes this a publication decision."""
    assert "possible_abuse" in screen_narrative("This company is a total scam.")


def test_ordinary_narrative_passes_clean():
    assert screen_narrative("The technical round focused heavily on my project.") == []


def test_duplicate_detection_matches_candidate_company_and_date():
    payload = _payload()
    flags, consistency, _ = verify_submission(payload, [], [], TODAY)
    submission, _ = to_rows(payload, flags, consistency)
    assert find_duplicate(payload, [submission]) is submission

    other_date = _payload(drive_date=date(2026, 9, 1))
    assert find_duplicate(other_date, [submission]) is None


def test_deleted_submissions_are_not_duplicates():
    payload = _payload()
    submission, _ = to_rows(payload, [], 1.0)
    submission.deleted_at = TODAY
    assert find_duplicate(payload, [submission]) is None


def test_matching_round_shape_scores_high():
    payload = _payload()
    peers = [("written_test", "technical", "hr")]
    assert consistency_with_peers(payload, peers) > 0.9


def test_lone_outlier_is_flagged_not_rejected():
    """A process can change mid-drive — they might be right (§6.7)."""
    payload = _payload(rounds=[SubmittedRoundIn(index=1, kind=RoundKind.gd)])
    peers = [("written_test", "technical", "hr")] * 5
    flags, consistency, _ = verify_submission(payload, [], peers, TODAY)
    assert consistency < 0.4
    assert any(f.startswith("structure_outlier") for f in flags)
    # Flagged, but still a valid submission that gets stored.
    submission, _ = to_rows(payload, flags, consistency)
    assert submission.verification_flags


def test_no_peers_means_no_consistency_penalty():
    assert consistency_with_peers(_payload(), []) == 1.0


def test_extract_claims_covers_process_topics_and_questions():
    payload = _payload()
    submission, rounds = to_rows(payload, [], 1.0)
    pairs = extract_claims(submission, rounds)
    blocks = {claim.block for claim, _ in pairs}

    assert BlockKind.process in blocks
    assert BlockKind.technical in blocks
    assert BlockKind.questions_tech in blocks
    assert BlockKind.questions_hr in blocks

    process = next(c for c, _ in pairs if c.block is BlockKind.process)
    assert process.structured["round_count"] == 3


def test_hr_questions_are_routed_to_the_hr_block():
    payload = _payload()
    submission, rounds = to_rows(payload, [], 1.0)
    pairs = extract_claims(submission, rounds)
    hr = [c for c, _ in pairs if c.block is BlockKind.questions_hr]
    assert [c.text for c in hr] == ["Why this company?"]


def test_the_page_reads_a_claim_in_words_and_the_identity_is_untouched():
    """2026-10-13: a single-round report showed "The process has 1 rounds:
    written_test." The page now says it in words; the stored text, which is
    how a second report finds the first, stays exactly as it was."""
    from backend_M15_Company_Guider.assembly import readable_text

    one_round = _payload(
        rounds=[SubmittedRoundIn(index=1, kind=RoundKind.written_test, topics=["recursion"])]
    )
    submission, rounds = to_rows(one_round, [], 1.0)
    pairs = extract_claims(submission, rounds)
    process = next(c for c, _ in pairs if c.block is BlockKind.process)
    technical = next(c for c, _ in pairs if c.block is BlockKind.technical)

    assert process.text == "The process has 1 rounds: written_test."  # identity, unchanged
    assert readable_text(process) == "The process has 1 round: written test."
    assert readable_text(technical) == "Round 1 (written test) covers recursion."

    submission, rounds = to_rows(_payload(), [], 1.0)
    process = next(c for c, _ in extract_claims(submission, rounds) if c.block is BlockKind.process)
    assert readable_text(process) == "The process has 3 rounds: written test, technical, HR."


def test_narrative_and_tip_are_never_extracted_into_claims():
    """§3.2.3 — the narrative is rendered verbatim, never ground into claims."""
    payload = _payload(
        narrative="I over-prepared for the wrong thing.",
        tip="Practise writing code on paper.",
    )
    submission, rounds = to_rows(payload, [], 1.0)
    texts = [claim.text for claim, _ in extract_claims(submission, rounds)]
    assert "I over-prepared for the wrong thing." not in texts
    assert "Practise writing code on paper." not in texts


def test_claim_sources_use_candidate_level_origin():
    """Independence is per student, so one candidate cannot self-corroborate."""
    payload = _payload()
    submission, rounds = to_rows(payload, [], 1.0)
    for _, source in extract_claims(submission, rounds):
        assert source.origin_key == f"candidate:{submission.candidate_id}"


def test_ratings_are_carried_onto_the_row():
    payload = _payload(ratings=ExperienceRating(interviewer_behaviour=4, overall=5))
    submission, _ = to_rows(payload, [], 1.0)
    assert submission.rating_interviewer_behaviour == 4
    assert submission.rating_overall == 5
    assert submission.rating_mentorship is None


def test_topics_are_normalised_to_lowercase():
    payload = _payload(
        rounds=[SubmittedRoundIn(index=1, kind=RoundKind.coding, topics=["  Recursion "])]
    )
    _, rounds = to_rows(payload, [], 1.0)
    assert rounds[0].topics == ["recursion"]
