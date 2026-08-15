"""Extraction validation — the guardrail (§6.8).

    source text -> "Candidates must have a minimum of 60% throughout
                    with no active backlogs."
    extracted   -> {min_percentage: 60, backlogs_allowed: 0}

§6.8: *"that extraction is re-checked against its source text before it becomes
a claim. Cheap, targeted, and it catches the one failure that matters: an
extractor inventing a number nobody wrote."*

Two stages, cheap first, and the ordering is the design:

**Stage 1 is deterministic and runs before any model call.** Every number in
the extracted JSON must appear in the source text under normalisation. A number
that is not in the page fails here, costs nothing, and never reaches a model.
This alone catches the failure the spec names.

**Stage 2 asks a model to point, then checks that the thing it pointed at
exists.** The validator must return `evidence` — an exact substring of the
source — and we verify that it really is a substring. If it is not, validation
fails no matter how confidently the model said "supported".

That inversion is the whole trick. We are not trusting a cheap model's
judgement; we are requiring a citation and then checking the citation
ourselves. Which is why the cheap tier is the right call here: model capability
is deliberately not load-bearing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .. import llm

#: §6.8: store a short excerpt, never page copies.
MAX_EXCERPT = 300

#: Values that are structural rather than claims about the world, so there is
#: nothing in the page to check them against.
_UNCHECKED_KEYS = frozenset({"unit", "currency", "source", "kind", "type"})

#: Fields whose meaning is carried by a phrase rather than a numeral. "no
#: active backlogs" contains no digit, so `backlogs_allowed: 0` would fail a
#: naive numeric check — and passing it through unchecked would be worse.
_PHRASE_TRIGGERS: dict[str, dict[str, tuple[str, ...]]] = {
    "backlogs_allowed": {
        "0": (
            "no active backlog",
            "no backlog",
            "zero backlog",
            "without backlog",
            "without any backlog",
            "nil backlog",
            "no standing arrear",
            "no arrear",
        ),
    },
    "bond_required": {
        "True": ("service agreement", "bond", "minimum service period"),
        "False": ("no bond", "no service agreement"),
    },
}

_NUMBER_WORDS = {
    "zero": "0",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
    "twelve": "12",
    "fifteen": "15",
    "twenty": "20",
    "twenty five": "25",
    "thirty": "30",
    "forty": "40",
    "fifty": "50",
    "sixty": "60",
    "sixty five": "65",
    "seventy": "70",
    "seventy five": "75",
    "eighty": "80",
    "ninety": "90",
    "hundred": "100",
}

_DIGITS = re.compile(r"\d")


@dataclass
class ValidationResult:
    """Whether an extraction may become a claim, and the sentence that says so."""

    validated: bool
    #: A literal substring of the source text, <=300 chars. Becomes
    #: `ClaimSource.excerpt`, so the source chip shows the sentence that
    #: actually supports the fact rather than the top of the page.
    evidence: str = ""
    reason: str = ""
    stage: str = ""
    checked: list[str] = field(default_factory=list)
    #: True when stage 2 could not run at all and the fact stands on stage 1
    #: alone. Such a source supports its claim but may not promote it to
    #: `confirmed` — §10 freezes promotion when validation is unavailable rather
    #: than defaulting to trust.
    degraded: bool = False


# ─────────────────────────────────────────────────────────────
#  STAGE 1 — deterministic
# ─────────────────────────────────────────────────────────────


def _normalise_source(text: str) -> str:
    """Lowercase, collapse whitespace, and spell out number words.

    Number words matter: a careers page that says "sixty percent" is stating
    the same requirement as one that says "60%", and rejecting the extraction
    would be a false negative that pushes a human to disable the check.
    """
    lowered = " ".join(text.lower().split())
    # Longest first, so "twenty five" beats "twenty".
    for word in sorted(_NUMBER_WORDS, key=len, reverse=True):
        if word in lowered:
            lowered = lowered.replace(word, _NUMBER_WORDS[word])
    return lowered


def _number_forms(value: Any) -> set[str]:
    """How this number might legitimately be written in prose."""
    text = str(value).strip().rstrip("%")
    forms = {text.lower(), text.replace(",", "").lower()}
    try:
        number = float(text.replace(",", ""))
    except ValueError:
        return {f for f in forms if f}
    if number.is_integer():
        forms.add(str(int(number)))
        forms.add(f"{int(number)}.0")
        forms.add(f"{int(number):,}")
    else:
        forms.add(str(number))
        forms.add(f"{number:.1f}")
    return {f for f in forms if f}


def check_against_source(structured: dict[str, Any], source_text: str) -> ValidationResult:
    """Stage 1. Every extracted value must be present in the page.

    Not "plausible" and not "consistent with" — present. An extractor that
    inferred a number from context has fabricated it as far as this module is
    concerned, because a student reading the source chip would not find it
    there either.
    """
    haystack = _normalise_source(source_text)
    checked: list[str] = []

    for key, value in (structured or {}).items():
        if value is None or key in _UNCHECKED_KEYS:
            continue

        triggers = _PHRASE_TRIGGERS.get(key, {}).get(str(value))
        if triggers:
            if not any(phrase in haystack for phrase in triggers):
                return ValidationResult(
                    False,
                    reason=f"{key}={value!r} has no supporting phrase in the source",
                    stage="deterministic",
                    checked=checked,
                )
            checked.append(key)
            continue

        if isinstance(value, bool):
            # A bare boolean with no trigger table entry is unverifiable text,
            # so it does not get to become a claim.
            return ValidationResult(
                False,
                reason=f"{key} is a boolean with no phrase to check it against",
                stage="deterministic",
                checked=checked,
            )

        if isinstance(value, int | float) or (isinstance(value, str) and _DIGITS.search(value)):
            if not any(form in haystack for form in _number_forms(value)):
                return ValidationResult(
                    False,
                    reason=f"{key}={value!r} does not appear in the source text",
                    stage="deterministic",
                    checked=checked,
                )
            checked.append(key)
            continue

        if isinstance(value, str):
            needle = " ".join(value.lower().split())
            if needle and needle not in haystack:
                return ValidationResult(
                    False,
                    reason=f"{key}={value!r} does not appear in the source text",
                    stage="deterministic",
                    checked=checked,
                )
            checked.append(key)
            continue

        if isinstance(value, list | dict):
            # Nested structures are checked element-wise, not accepted whole.
            nested = value if isinstance(value, dict) else dict(enumerate(value))
            nested_result = check_against_source(
                {str(k): v for k, v in nested.items()}, source_text
            )
            if not nested_result.validated:
                return nested_result
            checked.extend(f"{key}.{c}" for c in nested_result.checked)

    return ValidationResult(True, stage="deterministic", checked=checked)


# ─────────────────────────────────────────────────────────────
#  STAGE 2 — entailment, with a citation we verify ourselves
# ─────────────────────────────────────────────────────────────

ENTAILMENT_SYSTEM = """\
You check whether a sentence from a company's own web page supports a fact that
was extracted from it. You are the last check before that fact is shown to a
student as something the company stated, so a false "supported" is the
expensive mistake and a false "not supported" costs nothing.

You are given SOURCE (text taken verbatim from the page) and FACT (structured
data an extractor produced from it).

Answer two things.

supported   true only if SOURCE states the FACT. Not implies it, not is
            consistent with it, not would probably mean it - states it. If
            SOURCE says "we look for strong academics" and FACT says
            {min_percentage: 60}, that is false: the number is not there.

evidence    the exact span of SOURCE that states it, copied character for
            character. Do not paraphrase, do not correct spelling, do not tidy
            whitespace, do not add an ellipsis. If you cannot copy a span that
            states the fact, then supported is false and evidence is an empty
            string.

Your evidence is checked against SOURCE by exact string match. A span that does
not appear verbatim in SOURCE fails the whole validation regardless of what you
answered for supported, so copying carefully is the entire job.
"""

_ENTAILMENT_SCHEMA = {
    "type": "object",
    "properties": {
        "supported": {"type": "boolean"},
        "evidence": {"type": "string"},
    },
    "required": ["supported", "evidence"],
    "additionalProperties": False,
}


def _fallback_excerpt(structured: dict[str, Any], source_text: str) -> str:
    """The sentence a checked value appears in, for use as the excerpt.

    Used when there is no model available: stage 1 has already established
    that the values are present, so quoting the sentence they are present in
    is honest — it is the same span a reader would find.
    """
    flat = " ".join(source_text.split())
    sentences = re.split(r"(?<=[.!?])\s+", flat)

    # A string value long enough to span sentences — a culture statement, a
    # product blurb — is its own best excerpt, and no single sentence contains
    # it. Quote it from the page directly, in the page's own casing.
    #
    # Without this the loop below finds nothing and the excerpt falls through to
    # the top of the page, which is how a source chip ends up quoting the nav
    # bar underneath a claim drawn from the body. That is worse than useless:
    # the whole promise is that the quote is the evidence.
    for key, value in (structured or {}).items():
        if key in _UNCHECKED_KEYS or not isinstance(value, str) or len(value) < 40:
            continue
        position = flat.lower().find(value.lower())
        if position >= 0:
            return flat[position : position + MAX_EXCERPT]

    for key, value in (structured or {}).items():
        if value is None or key in _UNCHECKED_KEYS:
            continue
        forms = _number_forms(value) if not isinstance(value, bool) else set()
        forms.add(str(value).lower())
        for sentence in sentences:
            lowered = _normalise_source(sentence)
            if any(form and form in lowered for form in forms):
                return sentence[:MAX_EXCERPT]
    return flat[:MAX_EXCERPT]


def _degraded(
    structured: dict[str, Any],
    source_text: str,
    stage_one: ValidationResult,
    why: str,
) -> ValidationResult:
    """Stage 1 passed and stage 2 could not run. The extraction stands on it.

    §17.2: "Blocking ingestion entirely and waving it through are both worse
    than running the weaker-but-real check and saying so." This is the saying-so.

    `degraded=True` travels with the result to `ClaimSource`, where it stops the
    claim being promoted to `confirmed` on evidence that never got the second
    check — §10's rule that when validation is unavailable we freeze promotion
    rather than defaulting to trust.

    Note what this is NOT: a validator that *answered* and could not quote the
    source still fails, whatever it answered (AC-15.9b). This path is only for a
    validator that never answered at all.
    """
    return ValidationResult(
        True,
        evidence=_fallback_excerpt(structured, source_text),
        reason=f"deterministic only ({why})",
        stage="deterministic",
        checked=stage_one.checked,
        degraded=True,
    )


def validate_extraction(
    structured: dict[str, Any],
    source_text: str,
    *,
    client: llm.LLM | None = None,
) -> ValidationResult:
    """Both stages. The result decides `ClaimSource.extraction_validated`.

    A False here is not a soft signal: `verification.supports()` refuses the
    source, `verify()` finds nothing supporting the claim and returns
    `rejected`, and `build_fact_blocks` never renders a rejected claim. The
    fact does not reach a student.
    """
    if not source_text or not source_text.strip():
        return ValidationResult(False, reason="no source text", stage="deterministic")

    stage_one = check_against_source(structured, source_text)
    if not stage_one.validated:
        return stage_one

    client = client or llm.get_llm()
    if client.name == "null":
        # No model access. Stage 1 passed, which is the check §6.8 names, so
        # the extraction stands on it — with the excerpt drawn from the source
        # rather than invented. Degrading to the weaker-but-real check beats
        # both blocking ingestion and waving it through.
        return _degraded(structured, source_text, stage_one, "no model access")

    result = client.structured(
        job=llm.JOB_EXTRACTION_VALIDATION,
        system=ENTAILMENT_SYSTEM,
        user=f"SOURCE:\n{source_text[:4000]}\n\nFACT:\n{structured}",
        schema=_ENTAILMENT_SCHEMA,
        max_tokens=1024,
    )

    if not result.ok or result.data is None:
        # The validator never answered — a 429, a timeout, a dead provider.
        # That is the same situation as having no model configured, arriving
        # later, and it gets the same answer: stand on stage 1 and say so.
        #
        # Treating it as a refusal made a THROTTLED key strictly worse than no
        # key at all: the identical fact rendered with no provider configured
        # and was silently rejected with one that happened to be rate-limited.
        # A quota exhausted at 11 p.m. is not evidence about a careers page.
        return _degraded(structured, source_text, stage_one, result.reason or "validator down")

    if not result.data.get("supported"):
        return ValidationResult(
            False,
            reason="validator says the source does not state this",
            stage="entailment",
            checked=stage_one.checked,
        )

    evidence = str(result.data.get("evidence") or "").strip()
    if not evidence:
        return ValidationResult(
            False, reason="validator cited nothing", stage="entailment", checked=stage_one.checked
        )

    # The check that makes the validator's own honesty irrelevant.
    if not _is_substring(evidence, source_text):
        return ValidationResult(
            False,
            reason="cited evidence is not present in the source text",
            stage="entailment",
            checked=stage_one.checked,
        )

    return ValidationResult(
        True, evidence=evidence[:MAX_EXCERPT], stage="entailment", checked=stage_one.checked
    )


def _is_substring(needle: str, haystack: str) -> bool:
    """Substring under whitespace collapsing only.

    Whitespace is forgiven because HTML-to-text conversion is ours, not the
    model's, and a line break we introduced should not fail a correct citation.
    Nothing else is forgiven: no case folding, no punctuation stripping, no
    fuzzy match. The point is that the span is really there.
    """
    return " ".join(needle.split()) in " ".join(haystack.split())
