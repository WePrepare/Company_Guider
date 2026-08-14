"""M15 — Company Guider · talking-point generation.

Spec: plan_in_depth/M15_Company_Guider.md §6.6

This is the one place in V1 where a model is allowed to write something a
student reads, and §6.6 is precise about why that is safe here and nowhere
else: the failure mode of a generated *fact* is a student walking into a drive
misinformed; the failure mode of generated *coaching* is a student reading a
mediocre suggestion and ignoring it.

So the model is given a menu, never a blank page:

    prompts     the QUESTION is a claim, copied verbatim. Students reported it,
                so it renders with its own provenance — "asked 7 of 8 reports".
                A model is never asked what a company might ask.
    grounding   the facts it may build on, each already through the §6.4
                promotion rule and the §6.3 TTLs.

and it may author exactly three things: the suggested angle, the likely
follow-ups, and the "don't say" line. Framing, never knowledge.

Everything below is pure logic over in-memory objects — no database, no
network — so the rules are tested directly. `service.py` does the I/O.

Two layers stand between the model and a stored row:

1. **The schema.** `grounding_claim_ids` is constrained to a JSON-Schema
   `enum` of exactly the claim IDs we offered, so a hallucinated ID cannot be
   returned at all. Structural, not policed.
2. **Five screens** (`validate_proposal`), of which the load-bearing one is
   the number/name screen: any digit or proper noun in generated text must
   appear in the claims that point is grounded on. That is the fact-link idea
   at a tenth of the cost, and it catches the only failure that matters here —
   a plausible number or product name the model supplied itself.
"""

from __future__ import annotations

import json
import re
import uuid
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime

from .models import (
    BlockKind,
    Claim,
    Company,
    Stance,
    TalkingPoint,
    VerificationState,
)
from .trust import is_stale

# ─────────────────────────────────────────────────────────────
#  SELECTION LIMITS
# ─────────────────────────────────────────────────────────────

#: Facts offered to the model. Capped because §11 budgets one cached call per
#: company, and because a longer menu buys nothing: the best-corroborated
#: dozen claims are what a student can actually use in twenty minutes.
MAX_GROUNDING = 12

#: Questions offered. More than this and the model starts padding.
MAX_PROMPTS = 8

#: Below this, generate nothing. A page with two facts on it does not get
#: coaching invented on top of it — that is how a thin page starts looking
#: authoritative, which is the failure this module exists to prevent.
MIN_GROUNDING_CLAIMS = 3

#: Points kept per company. The student reads three before the drive.
MAX_POINTS = 6

#: Grounding claims per point. Beyond this the "every fact traces to a claim"
#: promise stops being checkable by a human reading the card.
MAX_GROUNDING_PER_POINT = 4

MAX_FOLLOWUPS = 3

#: Output budget for one company's generation.
#:
#: Six points of two sentences each, with follow-ups, is well under 2000
#: tokens. The number is small on purpose: providers count `max_tokens` toward
#: the per-minute token limit whether or not the model uses it, so an
#: optimistic 16000 here is not headroom - it is a 413 that reads as "the
#: request was too large" when the request was in fact tiny.
MAX_OUTPUT_TOKENS = 3000

#: Where a question comes from.
QUESTION_BLOCKS = frozenset({BlockKind.questions_hr, BlockKind.questions_tech})

#: What a point may be grounded on. Deliberately excludes `compensation` and
#: `eligibility`: "bring up their CTC band" is not coaching, and a cutoff is a
#: fact to read, not an angle to take.
GROUNDING_BLOCKS = frozenset(
    {
        BlockKind.products,
        BlockKind.tech_stack,
        BlockKind.recent_work,
        BlockKind.locations,
        BlockKind.growth,
        BlockKind.culture,
        BlockKind.process,
        BlockKind.technical,
        BlockKind.tips,
    }
)


# ─────────────────────────────────────────────────────────────
#  SELECTION
# ─────────────────────────────────────────────────────────────


def _eligible(claim: Claim, now: datetime) -> bool:
    """Usable as input to generation at all.

    A rejected or stale claim is not merely ranked lower — it must never be
    offered, because a point built on it would be suppressed at render time
    anyway (§6.6) and we would have paid for the call.
    """
    if claim.verification_state is VerificationState.rejected:
        return False
    if claim.is_stale or is_stale(claim.block, claim.last_confirmed_at, now):
        return False
    return bool(claim.text and claim.text.strip())


def _rank_key(claim: Claim) -> tuple:
    return (
        claim.verification_state is not VerificationState.confirmed,
        -claim.corroboration_count,
        claim.contradiction_count,
        -_aware(claim.last_confirmed_at).timestamp(),
    )


def _aware(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


def select_prompt_claims(claims: Sequence[Claim], now: datetime) -> list[Claim]:
    """The questions worth preparing for, best-corroborated first."""
    candidates = [c for c in claims if c.block in QUESTION_BLOCKS and _eligible(c, now)]
    candidates.sort(key=_rank_key)
    return candidates[:MAX_PROMPTS]


def select_grounding_claims(claims: Sequence[Claim], now: datetime) -> list[Claim]:
    """The facts a point may be built on — strongest first, but spread across blocks.

    Ranking alone gives a bad menu, and it is worth being precise about why.
    A company with four rounds and three topics each produces a dozen
    `technical` claims ("Round 2 covers arrays") that all rank identically,
    and they crowd out the single `products` claim and the single `culture`
    claim entirely. The model then writes four variations on "revise arrays"
    and nothing about the company — technically grounded, and useless three
    days before a drive.

    So the menu round-robins across blocks: every block that has anything gets
    its best claim before any block gets its second. Same cap, same ranking
    within a block, a menu you can actually build an answer from.
    """
    candidates = [c for c in claims if c.block in GROUNDING_BLOCKS and _eligible(c, now)]
    candidates.sort(key=_rank_key)

    by_block: dict[BlockKind, list[Claim]] = {}
    for claim in candidates:
        by_block.setdefault(claim.block, []).append(claim)

    # Blocks in order of their strongest claim, so a company whose best
    # evidence is its process still leads with the process.
    order = sorted(by_block, key=lambda b: _rank_key(by_block[b][0]))

    out: list[Claim] = []
    depth = 0
    while len(out) < MAX_GROUNDING and any(len(v) > depth for v in by_block.values()):
        for block in order:
            if len(out) >= MAX_GROUNDING:
                break
            bucket = by_block[block]
            if len(bucket) > depth:
                out.append(bucket[depth])
        depth += 1
    return out


# ─────────────────────────────────────────────────────────────
#  THE HAYSTACK  (what a generated sentence is allowed to mention)
# ─────────────────────────────────────────────────────────────

_TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9'+#./_-]*|\d[\d.,/%-]*")

#: Words that may legitimately be capitalised mid-sentence without naming
#: anything about the company. Kept small on purpose: a word that is not here
#: and not in the grounding is a proper noun the model supplied itself, and the
#: safe move is to drop the suggestion.
_ALLOWED_CAPITALISED = frozenset(
    {
        "i",
        "i'm",
        "i've",
        "i'd",
        "i'll",
        "you",
        "your",
        "they",
        "their",
        "them",
        "we",
        "our",
        "us",
        "it",
        "its",
        "this",
        "that",
        "these",
        "those",
        "the",
        "a",
        "an",
        "and",
        "but",
        "or",
        "so",
        "if",
        "when",
        "why",
        "what",
        "how",
        "who",
        "where",
        "which",
        "do",
        "don't",
        "do not",
        "avoid",
        "say",
        "talk",
        "ask",
        "build",
        "focus",
        "lead",
        "mention",
        "prepare",
        "practise",
        "practice",
        "explain",
        "describe",
        "likely",
        "follow",
        "answer",
        "question",
        "round",
        "rounds",
        "interview",
        "interviewer",
        "hr",
        "tech",
        "technical",
        "project",
        "projects",
        "team",
        "role",
        "company",
        "be",
        "have",
        "keep",
        "make",
        "show",
        "use",
        "start",
        "then",
        "because",
        "for",
        "with",
        "about",
        "into",
        "over",
        "one",
        "two",
        "three",
    }
)


def _normalise_number(token: str) -> set[str]:
    """Forms a number might legitimately take in prose vs in a claim."""
    raw = token.strip().rstrip(".,")
    plain = raw.replace(",", "").replace("%", "")
    forms = {raw.lower(), plain.lower()}
    try:
        value = float(plain)
    except ValueError:
        return {f for f in forms if f}
    if value.is_integer():
        forms.add(str(int(value)))
        forms.add(f"{int(value)}.0")
    else:
        forms.add(str(value))
    return {f for f in forms if f}


def build_haystack(claims: Iterable[Claim], company: Company | None = None) -> str:
    """Everything a generated sentence is permitted to reference, lowercased.

    Claim text plus every value inside `structured`, because a round count or
    a topic lives there rather than in the sentence. The company's own name
    and aliases are included: naming the company you are interviewing at is
    not a fabrication risk.
    """
    parts: list[str] = []
    for claim in claims:
        parts.append(claim.text or "")
        if claim.structured:
            parts.append(json.dumps(claim.structured, default=str))
    if company is not None:
        parts.append(company.canonical_name)
        parts.extend(company.aliases or [])
        parts.append(company.sector)
        parts.append(company.hq)
    return " ".join(p for p in parts if p).lower()


def ungrounded_terms(text: str, haystack: str) -> list[str]:
    """Terms in generated prose that the grounding does not support.

    Two classes, and both are the same failure wearing different clothes:

    - **digits** — a number nobody wrote. This is the one §6.8 calls "the one
      failure that matters", and it matters just as much inside coaching.
    - **proper nouns** — a capitalised word mid-sentence that appears in no
      grounding claim. That is a product, a person or a place the model
      supplied from training data.

    Returns the offending terms so the rejection is recorded with a reason
    rather than a shrug.
    """
    offenders: list[str] = []

    for match in _TOKEN.finditer(text):
        # The token regex allows '.' inside so that "3.5" and "node.js" stay
        # whole; a trailing one is sentence punctuation, not part of the term.
        token = match.group(0).rstrip(".,'")
        if not token:
            continue

        preceding = text[: match.start()].rstrip()
        sentence_start = (not preceding) or preceding[-1] in ".!?:;\n"

        if any(ch.isdigit() for ch in token):
            if not any(form and form in haystack for form in _normalise_number(token)):
                offenders.append(token)
            continue

        if token[0].isupper() and not sentence_start:
            lowered = token.lower()
            if lowered in _ALLOWED_CAPITALISED:
                continue
            if lowered not in haystack:
                offenders.append(token)

    return offenders


# ─────────────────────────────────────────────────────────────
#  PROMPTS AND SCHEMA
# ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """\
You write interview preparation coaching for final-year engineering students in
India who are about to sit a campus placement drive. You are one component of a
product whose single rule is: if we cannot show a student where a fact came
from, we do not show them the fact.

Read that rule carefully, because it constrains you more than it looks.

WHAT YOU ARE GIVEN

You receive two lists about one company.

QUESTIONS are real questions that students reported being asked at this
company, each with an id and a count of how many independent reports mentioned
it. You do not invent questions. You choose which of these are worth building
preparation around.

FACTS are claims about the company that have already passed this product's
verification rules. Each has an id, a source type, and a corroboration count.
These are the only things you know about this company. You know nothing else.
Anything you believe you remember about this company from elsewhere is, for
the purposes of this task, not knowledge — it is a liability.

WHAT YOU PRODUCE

For each question you choose, you write:

  suggested_angle    One or two sentences telling the student what to build
                     their answer around. This is coaching: a direction, a
                     structure, an emphasis.
  likely_followups   Questions an interviewer would plausibly ask next. These
                     are about conversational structure, not about company
                     facts.
  avoid_text         Optional. One sentence naming something students should
                     NOT say, but only when a FACT supports it — for example a
                     reported tip saying a particular answer landed badly.
                     Leave it null far more often than you fill it in.

THE RULE THAT MATTERS

Every company-specific thing you write must trace to a FACT you were given, and
you must list the ids of the facts it traces to in grounding_claim_ids.

Concretely, this means:

  - Do not name a product, technology, office, person, programme, funding
    round, client or initiative unless it appears in a FACT you were given.
  - Do not state a number - a headcount, a percentage, a package, a year, a
    round count, a duration - unless that number appears in a FACT you were
    given.
  - Do not characterise the company's culture, values, growth or hiring
    philosophy unless a FACT says so.
  - If you cannot ground a suggestion, do not soften it. Drop it and write a
    different one, or return fewer points.

Generic interview craft needs no grounding and is welcome: how to structure an
answer, how to open, what to have a concrete example ready for, how to handle a
follow-up. That is your job. Company knowledge is not — that comes from the
facts.

A downstream validator checks every number and every proper noun in your output
against the facts you were given. Anything it cannot find is deleted along with
the suggestion that contained it, so an ungrounded flourish does not make the
output richer; it makes it shorter.

TONE

Write to a tired final-year student at 11 p.m. three days before the drive.
Direct, concrete, no preamble, no encouragement, no exclamation marks. Say the
thing. A suggestion they can act on in one sitting beats a paragraph about
mindset.

Do not write more points than you can ground well. Three strong points are the
product working; six padded ones are the product failing quietly.
"""


def build_user_prompt(
    company: Company,
    prompt_claims: Sequence[Claim],
    grounding_claims: Sequence[Claim],
) -> str:
    """The company-specific half of the request.

    Kept strictly after the system prompt so the cached prefix stays byte
    identical across every company in a batch run — that is what makes the
    §11 budget of one cached call per company hold.
    """
    lines: list[str] = [f"COMPANY: {company.canonical_name}"]
    if company.sector or company.hq:
        lines.append(f"({' · '.join(p for p in (company.sector, company.hq) if p)})")

    lines.append("")
    lines.append("QUESTIONS students reported being asked:")
    for claim in prompt_claims:
        reports = claim.corroboration_count or 1
        lines.append(f'  id={claim.id}  reports={reports}  "{claim.text.strip()}"')

    lines.append("")
    lines.append("FACTS you may build on (and nothing else):")
    for claim in grounding_claims:
        bits = [f"id={claim.id}", f"block={claim.block.value}"]
        if claim.stance is Stance.company_stated:
            bits.append("source=the company says this about itself")
        else:
            bits.append(f"reports={claim.corroboration_count or 1}")
        lines.append(f"  {'  '.join(bits)}")
        lines.append(f"      {claim.text.strip()}")
        if claim.structured:
            lines.append(f"      data: {json.dumps(claim.structured, default=str)}")

    lines.append("")
    lines.append(
        f"Return at most {MAX_POINTS} points, each grounded on at most "
        f"{MAX_GROUNDING_PER_POINT} facts and at most {MAX_FOLLOWUPS} follow-ups."
    )
    return "\n".join(lines)


def build_schema(
    prompt_claims: Sequence[Claim],
    grounding_claims: Sequence[Claim],
) -> dict:
    """The response schema — and the first of the two safety layers.

    `prompt_claim_id` and every entry of `grounding_claim_ids` are constrained
    to an `enum` of exactly the ids we offered. A claim id the model invented
    is not rejected downstream; it cannot be produced. That is worth more than
    any amount of instruction text.

    Note what is deliberately absent: `minItems`, `maxItems`, `maxLength`.
    Structured outputs do not support those constraints, and a schema the API
    rejects is a 400 in a nightly batch — a silent gap in tomorrow's pages.
    Counts are enforced in `validate_proposal` instead.
    """
    prompt_ids = [str(c.id) for c in prompt_claims]
    grounding_ids = [str(c.id) for c in grounding_claims]

    return {
        "type": "object",
        "properties": {
            "points": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "prompt_claim_id": {"type": "string", "enum": prompt_ids},
                        "suggested_angle": {"type": "string"},
                        "grounding_claim_ids": {
                            "type": "array",
                            "items": {"type": "string", "enum": grounding_ids},
                        },
                        "likely_followups": {"type": "array", "items": {"type": "string"}},
                        "avoid_text": {"anyOf": [{"type": "string"}, {"type": "null"}]},
                        "avoid_grounding_claim_ids": {
                            "type": "array",
                            "items": {"type": "string", "enum": grounding_ids},
                        },
                    },
                    "required": [
                        "prompt_claim_id",
                        "suggested_angle",
                        "grounding_claim_ids",
                        "likely_followups",
                        "avoid_text",
                        "avoid_grounding_claim_ids",
                    ],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["points"],
        "additionalProperties": False,
    }


# ─────────────────────────────────────────────────────────────
#  VALIDATION
# ─────────────────────────────────────────────────────────────


@dataclass
class Rejection:
    screen: str
    detail: str

    def as_dict(self) -> dict:
        return {"screen": self.screen, "detail": self.detail}


@dataclass
class ValidationOutcome:
    points: list[TalkingPoint] = field(default_factory=list)
    rejections: list[Rejection] = field(default_factory=list)
    proposed: int = 0


def validate_proposal(
    proposal: Mapping,
    company: Company,
    prompt_claims: Sequence[Claim],
    grounding_claims: Sequence[Claim],
    *,
    drive_variant_id: uuid.UUID | None = None,
    model: str = "",
    now: datetime | None = None,
) -> ValidationOutcome:
    """Turn a model proposal into rows we are willing to store, or explain why not.

    Five screens. A point that fails any of them is dropped whole, with the
    reason recorded — nothing is repaired, because a suggestion we had to
    correct is a suggestion we did not need.
    """
    now = now or datetime.now(UTC)
    prompts_by_id = {str(c.id): c for c in prompt_claims}
    grounding_by_id = {str(c.id): c for c in grounding_claims}

    outcome = ValidationOutcome()
    raw_points = proposal.get("points") or []
    if not isinstance(raw_points, list):
        outcome.rejections.append(Rejection("malformed", "points was not a list"))
        return outcome

    outcome.proposed = len(raw_points)
    seen_prompts: set[str] = set()

    for index, raw in enumerate(raw_points):
        if not isinstance(raw, Mapping):
            outcome.rejections.append(Rejection("malformed", f"point {index} was not an object"))
            continue

        label = f"point {index}"

        # ── screen 1: the prompt is a claim we offered, and we copy it ──────
        #
        # The question text is NEVER taken from the model. We look it up. A
        # model that echoed a subtly different question would otherwise have
        # authored a fact about what this company asks.
        prompt_id = str(raw.get("prompt_claim_id") or "")
        prompt_claim = prompts_by_id.get(prompt_id)
        if prompt_claim is None:
            outcome.rejections.append(
                Rejection("prompt_not_offered", f"{label}: prompt_claim_id {prompt_id!r}")
            )
            continue
        if prompt_id in seen_prompts:
            outcome.rejections.append(
                Rejection("duplicate_prompt", f"{label}: {prompt_claim.text[:60]!r}")
            )
            continue

        angle = str(raw.get("suggested_angle") or "").strip()
        if not angle:
            outcome.rejections.append(Rejection("empty_angle", label))
            continue

        # ── screen 2: grounding exists, was offered, and is not empty ───────
        #
        # An ungrounded point that names company facts is exactly what this
        # module exists to prevent, and `render_talking_points` would drop it
        # at read time anyway. Refusing it here keeps the table honest.
        ground_ids = [str(g) for g in (raw.get("grounding_claim_ids") or [])]
        if not ground_ids:
            outcome.rejections.append(Rejection("ungrounded", label))
            continue
        if any(g not in grounding_by_id for g in ground_ids):
            unknown = [g for g in ground_ids if g not in grounding_by_id]
            outcome.rejections.append(Rejection("grounding_not_offered", f"{label}: {unknown}"))
            continue
        ground_ids = ground_ids[:MAX_GROUNDING_PER_POINT]
        ground_claims = [grounding_by_id[g] for g in ground_ids]

        # ── screen 3: freshness at write time ───────────────────────────────
        #
        # Selection already filtered stale claims, but a batch run can straddle
        # a TTL boundary. Writing a point we know is already suppressed would
        # leave a row that never renders and nobody can explain.
        if any(is_stale(c.block, c.last_confirmed_at, now) or c.is_stale for c in ground_claims):
            outcome.rejections.append(Rejection("stale_grounding", label))
            continue

        # ── screen 4: no number and no proper noun the grounding lacks ──────
        #
        # The load-bearing screen. Everything else is bookkeeping; this is the
        # one that stops a fabricated fact reaching a student.
        haystack = build_haystack(ground_claims, company)
        followups = [str(f).strip() for f in (raw.get("likely_followups") or []) if str(f).strip()]
        followups = followups[:MAX_FOLLOWUPS]

        offenders = ungrounded_terms(angle, haystack)
        for followup in followups:
            offenders.extend(ungrounded_terms(followup, haystack))
        if offenders:
            outcome.rejections.append(
                Rejection("ungrounded_term", f"{label}: {sorted(set(offenders))}")
            )
            continue

        # ── the avoid line: same screens, but it fails alone ────────────────
        #
        # "Don't say X" is separable advice. If its grounding is missing or its
        # wording is ungrounded we drop the line and keep the point, rather
        # than losing good coaching to a weak footnote.
        avoid_text = raw.get("avoid_text")
        avoid_text = str(avoid_text).strip() if avoid_text else ""
        avoid_ids = [str(g) for g in (raw.get("avoid_grounding_claim_ids") or [])]
        avoid_ids = [g for g in avoid_ids if g in grounding_by_id]
        if avoid_text:
            avoid_claims = [grounding_by_id[g] for g in avoid_ids]
            avoid_ok = bool(avoid_ids) and not any(
                is_stale(c.block, c.last_confirmed_at, now) or c.is_stale for c in avoid_claims
            )
            if avoid_ok:
                avoid_offenders = ungrounded_terms(
                    avoid_text, build_haystack(avoid_claims, company)
                )
                if avoid_offenders:
                    avoid_ok = False
                    terms = sorted(set(avoid_offenders))
                    outcome.rejections.append(
                        Rejection("avoid_ungrounded_term", f"{label}: {terms}")
                    )
            elif not avoid_ids:
                outcome.rejections.append(Rejection("avoid_ungrounded", label))
            if not avoid_ok:
                avoid_text = ""
                avoid_ids = []

        # ── screen 5: stance ────────────────────────────────────────────────
        #
        # Not a rejection. A point built entirely on the company describing
        # itself is an attribution, so it is stored as one and renders as
        # "Company says" — never with a check mark (§6.2b, AC-15.7).
        stance = (
            Stance.company_stated
            if all(c.stance is Stance.company_stated for c in ground_claims)
            else Stance.fact
        )

        seen_prompts.add(prompt_id)
        outcome.points.append(
            TalkingPoint(
                company_id=company.id,
                drive_variant_id=drive_variant_id,
                prompt=prompt_claim.text.strip(),
                prompt_claim_id=prompt_claim.id,
                suggested_angle=angle,
                grounding_claim_ids=ground_ids,
                likely_followups=followups,
                avoid_text=avoid_text or None,
                avoid_grounding_claim_ids=avoid_ids,
                stance=stance,
                # The OLDEST grounding confirmation: staleness is decided by
                # the weakest link, because that is the fact that makes the
                # point unsafe to say out loud.
                freshest_grounding_at=min(_aware(c.last_confirmed_at) for c in ground_claims),
                generated_by=model,
                generated_at=now,
            )
        )

        if len(outcome.points) >= MAX_POINTS:
            break

    return outcome
