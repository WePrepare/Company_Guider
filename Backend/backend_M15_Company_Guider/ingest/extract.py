"""Targeted extraction from official pages (§6.8).

**The model returns structured fields and nothing else. It never writes a
sentence.** `Claim.text` is rendered from those fields by a template in this
file, so AC-15.5 — no model-authored text in a fact block — stays structurally
true on the official path exactly as it is on the corpus path. There is no
prose to police because there is no prose.

Every string field is additionally required to be a span of the source page
(enforced by `validate.check_against_source`), which means a string that
reaches a student is the company's own wording, quoted, rather than a model's
paraphrase of it.

What may be extracted is bounded by the trust matrix in `trust.py`, not by
this file's ambition. Official material is excellent evidence about office
locations and near-worthless evidence about interview difficulty, so there is
no `process`, `technical` or `questions_*` extraction here at all: those blocks
come from the corpus.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Any

from .. import llm
from ..models import BlockKind

#: Blocks official material may speak to, and the fields we will take from it.
#: `culture` and `growth` are here but `stance_for()` marks them
#: `company_stated`, so they render as "Company says" and can never be
#: confirmed (§6.2b, AC-15.7).
FIELD_SPECS: dict[BlockKind, dict[str, dict[str, Any]]] = {
    BlockKind.eligibility: {
        "min_percentage": {"anyOf": [{"type": "number"}, {"type": "null"}]},
        "min_cgpa": {"anyOf": [{"type": "number"}, {"type": "null"}]},
        "max_backlogs": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
        "backlogs_allowed": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
        "bond_months": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
    },
    BlockKind.locations: {"city": {"type": "string"}},
    BlockKind.products: {"name": {"type": "string"}},
    BlockKind.tech_stack: {"technology": {"type": "string"}},
    BlockKind.recent_work: {"headline": {"type": "string"}},
    BlockKind.culture: {"statement": {"type": "string"}},
    BlockKind.growth: {"statement": {"type": "string"}},
    BlockKind.compensation: {
        "package_lpa": {"anyOf": [{"type": "number"}, {"type": "null"}]},
    },
}

EXTRACTABLE_BLOCKS = tuple(FIELD_SPECS)

#: How many facts one page may contribute, per block and in total.
#:
#: A careers page listing thirty-six "office locations" is a language selector,
#: not thirty-six facts — that is what Accenture's page actually produced, and
#: every one of them cost a validation call. Capping does two jobs at once: it
#: keeps a menu from drowning a company page in near-duplicates, and it bounds
#: the per-page cost §11 budgets. Facts arrive in the model's own order, which
#: puts page-body content ahead of nav furniture often enough to be worth
#: keeping rather than sorting.
MAX_FACTS_PER_BLOCK = 5
MAX_FACTS_PER_PAGE = 20

#: Output budget for one page's extraction.
#:
#: A page yields a handful of small structured facts — a percentage, a city, a
#: product name — so the real output is a few hundred tokens. The old 4096 was
#: not headroom: providers count `max_tokens` toward the per-minute token limit
#: whether or not the model uses it, so on a 6000 TPM tier a single extraction
#: reserved most of the minute and the validation that follows it always 429'd.
#: Same lesson as `talking_points.MAX_OUTPUT_TOKENS`, learned twice (§17.5).
MAX_OUTPUT_TOKENS = 1024


@dataclass
class ExtractedFact:
    block: BlockKind
    structured: dict[str, Any]

    @property
    def text(self) -> str:
        return render_text(self.block, self.structured)


# ─────────────────────────────────────────────────────────────
#  DETERMINISTIC RENDERING  (this is why AC-15.5 holds here)
# ─────────────────────────────────────────────────────────────


def _number(value: Any) -> str:
    """Render a numeric field, or fall back to its literal text.

    `_types_match` should have dropped anything non-numeric long before this,
    and this is the second lock on the same door: rendering a sentence is not a
    place to raise. A `ValueError` here once ended an ingestion run with sixty
    companies left to fetch, because one page offered "₹2,264 crores" as a
    package. Whatever reaches here is still a value that was checked against the
    source, so showing it verbatim is honest even when it is not a number.
    """
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    return str(int(number)) if number.is_integer() else str(number)


def render_text(block: BlockKind, structured: dict[str, Any]) -> str:
    """Turn extracted fields into the sentence a student reads.

    Written here, by us, from values that were each checked against the source.
    No model contributed a word of it, which is what keeps "no model-authored
    text in a fact block" a property of the schema rather than a rule someone
    has to remember.
    """
    data = {k: v for k, v in (structured or {}).items() if v is not None}

    if block is BlockKind.eligibility:
        parts: list[str] = []
        if "min_percentage" in data:
            parts.append(f"minimum {_number(data['min_percentage'])}% throughout")
        if "min_cgpa" in data:
            parts.append(f"minimum CGPA {_number(data['min_cgpa'])}")
        if data.get("backlogs_allowed") == 0:
            parts.append("no active backlogs")
        elif "max_backlogs" in data:
            parts.append(f"at most {_number(data['max_backlogs'])} backlogs")
        if "bond_months" in data:
            parts.append(f"{_number(data['bond_months'])}-month service agreement")
        return "Stated eligibility: " + ("; ".join(parts) if parts else "unspecified") + "."

    if block is BlockKind.locations:
        return f"Office location: {data.get('city', '')}."
    if block is BlockKind.products:
        return f"Product: {data.get('name', '')}."
    if block is BlockKind.tech_stack:
        return f"Uses {data.get('technology', '')}."
    if block is BlockKind.recent_work:
        return f"Recent work: {data.get('headline', '')}."
    if block in (BlockKind.culture, BlockKind.growth):
        return str(data.get("statement", ""))
    if block is BlockKind.compensation:
        return f"Stated package: {_number(data['package_lpa'])} LPA."
    return ""


# ─────────────────────────────────────────────────────────────
#  PERSONAL DATA
# ─────────────────────────────────────────────────────────────

#: §6.8: no personal data about interviewers or employees, ever. Careers pages
#: are full of named people — leadership bios, "meet the team", quotes from
#: engineers — and none of it belongs in a company's interview page.
_PERSON_HINT = re.compile(
    r"\b(?:Mr|Mrs|Ms|Dr|Prof)\.?\s+[A-Z][a-z]+"
    r"|\b[A-Z][a-z]+\s+[A-Z][a-z]+\s*,\s*(?:CEO|CTO|COO|VP|Head|Director|Manager|Engineer)"
    r"|\b(?:says|said|according to)\s+[A-Z][a-z]+\s+[A-Z][a-z]+",
)


def names_a_person(text: str) -> bool:
    return bool(_PERSON_HINT.search(text or ""))


# ─────────────────────────────────────────────────────────────
#  THE CALL
# ─────────────────────────────────────────────────────────────

EXTRACTION_SYSTEM = """\
You pull specific structured facts out of a company's own web page. You do not
summarise the page, and you do not write prose - every field you return is
either a number that appears on the page or a span of text copied from it.

Rules:

  - Copy string values verbatim from the page. Do not tidy, expand, translate
    or rephrase them. A value that is not a literal span of the page is
    discarded downstream, so paraphrasing loses the fact entirely.
  - Return a number only if that number is written on the page. If the page
    says "strong academic record", there is no percentage - leave it null.
    Never infer, convert, average or round.
  - Omit a fact rather than guess at it. Returning nothing is a correct and
    common answer.
  - Never return anything about a named individual: no employees, no
    interviewers, no leadership, no quoted engineers. Company facts only.
  - Marketing language belongs in `culture` or `growth`, never in
    `eligibility`, `locations`, `products` or `compensation`.

Blocks:

  eligibility    cutoffs the company states: percentage, CGPA, backlogs, bond
  locations      cities the company says it has offices in
  products       named products the company says it builds
  tech_stack     technologies the company says it uses
  recent_work    something the company says it recently shipped or launched
  culture        what the company says about how it works
  growth         what the company says about its scale or trajectory
  compensation   a package figure the company itself publishes

Every fact you return is re-checked against this page before it is shown to
anyone. A number that is not on the page, or a string that is not a span of it,
is thrown away along with your claim to have found it.
"""


def build_schema(blocks: tuple[BlockKind, ...] = EXTRACTABLE_BLOCKS) -> dict:
    """One `anyOf` branch per block, so each block gets its own field set.

    No `minItems` / `maxItems` / `maxLength`: structured outputs reject those,
    and a schema the API refuses is a silent gap in a nightly run.
    """
    branches = []
    for block in blocks:
        fields = FIELD_SPECS[block]
        branches.append(
            {
                "type": "object",
                "properties": {
                    "block": {"type": "string", "enum": [block.value]},
                    **fields,
                },
                "required": ["block", *fields],
                "additionalProperties": False,
            }
        )

    return {
        "type": "object",
        "properties": {"facts": {"type": "array", "items": {"anyOf": branches}}},
        "required": ["facts"],
        "additionalProperties": False,
    }


def _declared_types(block: BlockKind, field: str) -> set[str]:
    """The JSON-Schema types `build_schema` promised for one field."""
    spec = FIELD_SPECS.get(block, {}).get(field)
    if not spec:
        return set()
    if "type" in spec:
        return {spec["type"]}
    return {branch.get("type") for branch in spec.get("anyOf", []) if branch.get("type")}


def _types_match(block: BlockKind, structured: dict[str, Any]) -> bool:
    """Drop a fact whose value is not the type its field was declared to be.

    A model that answers `package_lpa: "₹2,264 crores"` has read a revenue
    figure off the page and filed it as a salary. It is a mis-extraction twice
    over — wrong number, wrong field — and §12 names mis-extraction as the
    realistic failure mode of the official path, so the check belongs here
    rather than downstream.

    It used to be enforced by `float()` in the renderer, which is to say it was
    enforced by a ValueError that took the whole ingestion run down with it: one
    bad field on one page of one company ended a job with sixty still to fetch.
    A bad fact is a dropped fact, never a stopped run.
    """
    for field, value in structured.items():
        declared = _declared_types(block, field)
        if not declared:
            continue
        if value is None:
            if "null" not in declared:
                return False
            continue
        if "number" in declared and not isinstance(value, (int, float)):
            return False
        if "integer" in declared and not isinstance(value, int):
            return False
        if "string" in declared and "number" not in declared and not isinstance(value, str):
            return False
    return True


def extract_facts(
    source_text: str,
    *,
    client: llm.LLM | None = None,
    blocks: tuple[BlockKind, ...] = EXTRACTABLE_BLOCKS,
) -> tuple[list[ExtractedFact], llm.LLMResult]:
    """Ask for structured facts. Returns them plus the call record for telemetry."""
    client = client or llm.get_llm()
    result = client.structured(
        job=llm.JOB_EXTRACTION,
        system=EXTRACTION_SYSTEM,
        user=f"PAGE:\n{source_text[:4000]}",
        schema=build_schema(blocks),
        max_tokens=MAX_OUTPUT_TOKENS,
    )
    if not result.ok or result.data is None:
        return [], result

    allowed = {b.value for b in blocks}
    facts: list[ExtractedFact] = []
    per_block: Counter[BlockKind] = Counter()
    seen: set[tuple[BlockKind, str]] = set()

    for raw in result.data.get("facts") or []:
        if not isinstance(raw, dict):
            continue
        block_value = raw.get("block")
        if block_value not in allowed:
            continue
        block = BlockKind(block_value)
        structured = {k: v for k, v in raw.items() if k != "block" and v is not None}
        if not structured:
            continue
        if any(names_a_person(str(v)) for v in structured.values()):
            continue
        if not _types_match(block, structured):
            continue

        # The same value twice on one page is one fact. A page repeating its
        # own headline in a banner and again in the body must not look like
        # two independent statements of it.
        fingerprint = (block, repr(sorted((k, str(v).lower()) for k, v in structured.items())))
        if fingerprint in seen:
            continue
        seen.add(fingerprint)

        if per_block[block] >= MAX_FACTS_PER_BLOCK or len(facts) >= MAX_FACTS_PER_PAGE:
            continue
        per_block[block] += 1
        facts.append(ExtractedFact(block=block, structured=structured))

    return facts, result
