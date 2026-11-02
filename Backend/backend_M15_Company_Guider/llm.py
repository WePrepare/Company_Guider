"""M15 — Company Guider · the module's only route to a language model.

Spec: plan_in_depth/M15_Company_Guider.md §6.6, §6.8, §11
Roster: AI_Interviewer_Master_Plan.md §47 (tiers, routing rules, API settings)

Three things this module exists to guarantee:

1. **One route.** Nothing else in M15 imports `anthropic`. Tier assignment is a
   config value, not a code change (master plan §47.1 routing rule 4), so a
   route can be re-pointed without touching the logic that uses it.

2. **Structured output or nothing.** Every call declares a JSON Schema and gets
   back parsed JSON or `None`. There is no regex parsing of model output
   anywhere in this codebase, which is what makes the callers' validation
   screens the *only* thing standing between a model and a claim — a small,
   auditable surface instead of a fuzzy one.

3. **No key is a degradation, not a failure.** With no `ANTHROPIC_API_KEY` this
   module hands back `NullLLM`: generation is switched off, the page still
   renders, and `CompanyPage.degraded` says which feature is missing and why.
   That is Rule 2 — a missing input narrows the SCOPE, never the quality, and
   never silently. It also means the whole test suite runs offline.

The model roster is the master plan's, not this module's invention:

    talking points        claude-sonnet-5    mid tier, "company-brief assembly"
    extraction            claude-haiku-4-5   cheap tier, "classification/extraction"
    extraction validation claude-haiku-4-5   same — and see §6.8: the validator
                                             must PROVE its answer with a literal
                                             substring, so model capability is
                                             deliberately not load-bearing there.
"""

from __future__ import annotations

import json
import logging
import os
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from ai_core.dependencies import DegradedFeature

from . import keys

log = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────
#  JOBS
# ─────────────────────────────────────────────────────────────

#: Every LLM call in this module names one of these. The name is what appears
#: in telemetry, so "what did the extraction path cost this week" is a GROUP BY
#: rather than an archaeology exercise.
JOB_TALKING_POINTS = "talking_points"
JOB_EXTRACTION = "extraction"
JOB_EXTRACTION_VALIDATION = "extraction_validation"

_JOB_ENV = {
    JOB_TALKING_POINTS: "M15_MODEL_TALKING_POINTS",
    JOB_EXTRACTION: "M15_MODEL_EXTRACTION",
    JOB_EXTRACTION_VALIDATION: "M15_MODEL_EXTRACTION_VALIDATION",
}

_JOB_DEFAULT = {
    JOB_TALKING_POINTS: "claude-sonnet-5",
    JOB_EXTRACTION: "claude-haiku-4-5",
    JOB_EXTRACTION_VALIDATION: "claude-haiku-4-5",
}

#: The tier split, expressed once. Master plan §47.1 routes generation to the
#: mid tier and classification/extraction to the cheap tier, and that intent
#: survives a change of provider: the strongest model available writes the one
#: thing a student reads, and the cheap fast one does the checking.
GENERATION_JOBS = frozenset({JOB_TALKING_POINTS})

#: Effort per job (master plan §47.1: high for evaluation/planning, medium for
#: routine work, low for classification). Ignored for models that do not take
#: the parameter — see `ModelProfile.supports_effort`.
_JOB_EFFORT = {
    JOB_TALKING_POINTS: "medium",
    JOB_EXTRACTION: "low",
    JOB_EXTRACTION_VALIDATION: "low",
}


def model_for(job: str) -> str:
    """Which model serves this job. Env overrides the roster default."""
    return os.getenv(_JOB_ENV.get(job, ""), "") or _JOB_DEFAULT.get(job, "claude-sonnet-5")


# ─────────────────────────────────────────────────────────────
#  MODEL PROFILES
# ─────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class ModelProfile:
    """What a given model will and will not accept.

    This table exists because the differences are not cosmetic and a wrong
    guess is a 400, not a warning:

    - `effort` is rejected outright by Haiku 4.5.
    - Adaptive thinking is a 4.6+ feature; on Haiku 4.5 the only thinking mode
      is the old fixed `budget_tokens`, which we do not want for classification
      anyway — so the cheap tier simply runs without thinking.
    - The minimum cacheable prefix differs by an order of magnitude (512 on
      Opus 5, 1024 on Sonnet 5, 4096 on Haiku 4.5). A prompt below it caches
      SILENTLY not at all: no error, `cache_creation_input_tokens: 0`, and a
      bill that quietly never improves. So we only set a cache breakpoint when
      the prefix can actually clear the bar.
    """

    supports_effort: bool
    supports_adaptive_thinking: bool
    cache_min_tokens: int
    #: USD per million tokens, list price.
    price_in: float
    price_out: float


_PROFILES: dict[str, ModelProfile] = {
    "claude-opus-5": ModelProfile(True, True, 512, 5.00, 25.00),
    "claude-sonnet-5": ModelProfile(True, True, 1024, 3.00, 15.00),
    "claude-haiku-4-5": ModelProfile(False, False, 4096, 1.00, 5.00),
}

#: Anything not in the table is treated as the most conservative option: no
#: effort, no thinking, no caching. Wrong-but-safe beats a 400 in a nightly job.
_FALLBACK_PROFILE = ModelProfile(False, False, 10**9, 3.00, 15.00)


def profile_for(model: str) -> ModelProfile:
    return _PROFILES.get(model, _FALLBACK_PROFILE)


def _usd_inr() -> float:
    try:
        return float(os.getenv("M15_USD_INR", "84.0"))
    except ValueError:
        return 84.0


def cost_inr(
    model: str, tokens_in: int, tokens_out: int, cached_in: int, cache_write: int
) -> float:
    """Rupee cost of one call, for the §11 budget.

    Cache reads bill at ~0.1x input, cache writes at ~1.25x. `tokens_in` here
    is the UNCACHED remainder, which is what the API reports — the total prompt
    is `tokens_in + cached_in + cache_write`.
    """
    profile = profile_for(model)
    usd = (
        tokens_in * profile.price_in
        + cached_in * profile.price_in * 0.1
        + cache_write * profile.price_in * 1.25
        + tokens_out * profile.price_out
    ) / 1_000_000
    return round(usd * _usd_inr(), 4)


# ─────────────────────────────────────────────────────────────
#  RESULT
# ─────────────────────────────────────────────────────────────


@dataclass
class LLMResult:
    """One call's outcome and its bill.

    `ok` is False for every non-success — no key, refusal, transport error,
    malformed JSON. Callers branch on `ok` and never on the presence of `data`,
    because "the model returned nothing useful" and "the model was never asked"
    must be handled identically: generate nothing, say why.
    """

    ok: bool
    data: dict[str, Any] | None = None
    model: str = ""
    job: str = ""
    reason: str = ""
    tokens_in: int = 0
    tokens_out: int = 0
    cached_in: int = 0
    cache_write: int = 0
    latency_ms: int = 0

    @property
    def cost_inr(self) -> float:
        return cost_inr(
            self.model, self.tokens_in, self.tokens_out, self.cached_in, self.cache_write
        )


class LLM(Protocol):
    """The whole interface. Deliberately one method wide."""

    name: str

    def structured(
        self,
        *,
        job: str,
        system: str,
        user: str,
        schema: dict[str, Any],
        max_tokens: int = 16_000,
    ) -> LLMResult: ...


# ─────────────────────────────────────────────────────────────
#  IMPLEMENTATIONS
# ─────────────────────────────────────────────────────────────


@dataclass
class NullLLM:
    """No API key configured.

    Not an error path — the configured state of every checkout that has not
    been given a key, including CI. Callers must already handle `ok=False`, so
    there is exactly one code path whether generation is switched off or a
    particular call failed.
    """

    name: str = "null"
    reason: str = "no ANTHROPIC_API_KEY configured"

    def structured(
        self,
        *,
        job: str,
        system: str,
        user: str,
        schema: dict[str, Any],
        max_tokens: int = 16_000,
    ) -> LLMResult:
        return LLMResult(ok=False, job=job, model="", reason=self.reason)


@dataclass
class AnthropicLLM:
    """The real thing.

    Structured outputs via `output_config.format`, not tool-call parsing and
    certainly not a regex. The schema travels with the request, so a response
    that does not match it is the API's problem rather than ours — which is
    what lets §6.6 constrain `grounding_claim_ids` to an enum of real claim IDs
    and make a hallucinated ID structurally impossible.
    """

    api_key: str
    name: str = "anthropic"
    _client: Any = field(default=None, repr=False)

    def _get_client(self) -> Any:
        if self._client is None:
            # Imported lazily so this module imports cleanly with the package
            # absent — which is the normal state of a checkout with no key.
            import anthropic

            self._client = anthropic.Anthropic(api_key=self.api_key)
        return self._client

    def structured(
        self,
        *,
        job: str,
        system: str,
        user: str,
        schema: dict[str, Any],
        max_tokens: int = 16_000,
    ) -> LLMResult:
        model = model_for(job)
        profile = profile_for(model)
        started = time.monotonic()

        kwargs: dict[str, Any] = {
            "model": model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": user}],
            "output_config": {"format": {"type": "json_schema", "schema": schema}},
        }

        # System prompt: stable prefix, so it is the cache breakpoint. Only
        # marked cacheable when it can actually clear this model's minimum —
        # below it, caching is a silent no-op.
        system_block: dict[str, Any] = {"type": "text", "text": system}
        if should_cache_system(system, model):
            system_block["cache_control"] = {"type": "ephemeral"}
        kwargs["system"] = [system_block]

        if profile.supports_adaptive_thinking:
            kwargs["thinking"] = {"type": "adaptive"}
        if profile.supports_effort:
            effort = _JOB_EFFORT.get(job)
            if effort:
                kwargs["output_config"]["effort"] = effort

        # No temperature / top_p / top_k: removed on current models, and a 400
        # in a nightly batch is a silent gap in tomorrow's pages.

        try:
            response = self._get_client().messages.create(**kwargs)
        except Exception as exc:  # noqa: BLE001 — an outage must not become ours
            log.warning("llm call failed job=%s model=%s: %s", job, model, exc)
            return LLMResult(
                ok=False,
                job=job,
                model=model,
                reason=f"{type(exc).__name__}: {exc}",
                latency_ms=int((time.monotonic() - started) * 1000),
            )

        latency_ms = int((time.monotonic() - started) * 1000)
        usage = getattr(response, "usage", None)
        result = LLMResult(
            ok=False,
            job=job,
            model=getattr(response, "model", model),
            latency_ms=latency_ms,
            tokens_in=getattr(usage, "input_tokens", 0) or 0,
            tokens_out=getattr(usage, "output_tokens", 0) or 0,
            cached_in=getattr(usage, "cache_read_input_tokens", 0) or 0,
            cache_write=getattr(usage, "cache_creation_input_tokens", 0) or 0,
        )

        # Check why it stopped BEFORE reading content. A refusal returns a
        # perfectly successful HTTP 200 with empty content; indexing content[0]
        # is how that becomes a 500 in somebody's page load.
        stop_reason = getattr(response, "stop_reason", None)
        if stop_reason == "refusal":
            details = getattr(response, "stop_details", None)
            result.reason = f"refusal:{getattr(details, 'category', None)}"
            return result
        if stop_reason == "max_tokens":
            result.reason = "truncated at max_tokens"
            return result

        text = next(
            (
                block.text
                for block in getattr(response, "content", [])
                if getattr(block, "type", "") == "text"
            ),
            "",
        )
        if not text:
            result.reason = f"no text block (stop_reason={stop_reason})"
            return result

        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as exc:
            result.reason = f"unparseable JSON: {exc}"
            return result

        if not isinstance(parsed, dict):
            result.reason = "response was not a JSON object"
            return result

        result.ok = True
        result.data = parsed
        return result


#: Identifies the caller. See the comment at the request site: a default
#: urllib User-Agent is a Cloudflare 403 that reads as an auth failure.
USER_AGENT = "M15-CompanyGuider/0.1 (AI-Interviewer)"

#: Long enough for a 70b model on a cold route, short enough that an
#: unreachable provider fails over instead of stalling a nightly batch.
REQUEST_TIMEOUT = float(os.getenv("M15_LLM_TIMEOUT", "45"))


@dataclass
class OpenAICompatProvider:
    """An OpenAI-compatible chat endpoint plus its pool of keys.

    NVIDIA NIM and Groq both speak the OpenAI chat-completions dialect, which
    means one client covers both and swapping either is a config change.
    """

    name: str
    base_url: str
    model: str
    ring: keys.KeyRing
    #: Rupees per million tokens, in/out. Both providers are effectively free
    #: at student volumes; the numbers exist so §11's budget report is not
    #: silently zero and a cost regression is still visible.
    price_in: float = 0.0
    price_out: float = 0.0

    def __bool__(self) -> bool:
        return bool(self.ring) and bool(self.model)

    @classmethod
    def nvidia(cls) -> OpenAICompatProvider:
        return cls(
            name="nvidia",
            base_url="https://integrate.api.nvidia.com/v1",
            model=os.getenv("NVIDIA_MODEL", "meta/llama-3.3-70b-instruct"),
            ring=keys.KeyRing.from_env("NVIDIA_API_KEYS", "NVIDIA_API_KEY"),
        )

    @classmethod
    def groq(cls) -> OpenAICompatProvider:
        return cls(
            name="groq",
            base_url="https://api.groq.com/openai/v1",
            model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
            ring=keys.KeyRing.from_env("GROQ_API_KEYS", "GROQ_API_KEY"),
        )


@dataclass
class OpenAICompatLLM:
    """NVIDIA NIM / Groq, over the OpenAI chat-completions dialect.

    **A weaker schema guarantee, and it matters.** The Anthropic path
    constrains `grounding_claim_ids` to an enum of real claim ids, so a
    hallucinated id cannot be produced. These providers support
    `response_format` with a JSON schema but enforcement varies by model, so
    here the enum is a strong hint rather than a hard wall.

    Which is exactly why `talking_points.validate_proposal` re-checks every id
    against the offered set instead of trusting the schema. The five screens
    were never the belt to the schema's braces - they are the load-bearing
    part, and this is the configuration that proves it.

    Keys round-robin per request: the rate limit is per key, so a pool is a
    pool of quota (see keys.KeyRing).
    """

    provider: OpenAICompatProvider
    name: str = ""

    def __post_init__(self) -> None:
        self.name = self.provider.name

    def structured(
        self,
        *,
        job: str,
        system: str,
        user: str,
        schema: dict[str, Any],
        max_tokens: int = 16_000,
    ) -> LLMResult:
        import json as _json
        import urllib.error
        import urllib.request

        model = os.getenv(_JOB_ENV.get(job, ""), "").strip() or self.provider.model
        started = time.monotonic()

        body = {
            "model": model,
            "max_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": job, "schema": schema, "strict": True},
            },
        }

        if self.provider.name == "nvidia" and "nemotron-3" in model:
            # These are reasoning models: left on, they spend the whole token
            # budget thinking and time out on a job that needs one JSON object.
            body["chat_template_kwargs"] = {"enable_thinking": False}

        result = LLMResult(ok=False, job=job, model=f"{self.provider.name}/{model}")

        # One retry, on a different key and a laxer response_format. Not a
        # retry storm: a 400 here is almost always "this model does not enforce
        # json_schema", and a 429 is this key's minute rather than the pool's.
        for attempt in (0, 1):
            if attempt == 1:
                body["response_format"] = {"type": "json_object"}
                body["messages"][0]["content"] = (
                    system
                    + "\n\nReturn ONLY a JSON object matching this schema:\n"
                    + _json.dumps(schema)
                )

            try:
                api_key = self.provider.ring.next()
            except RuntimeError:
                result.reason = "no keys configured"
                return result

            request = urllib.request.Request(
                f"{self.provider.base_url}/chat/completions",
                data=_json.dumps(body).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    # Not decoration. urllib defaults to `Python-urllib/3.x`,
                    # which Cloudflare rejects with error 1010 - an HTTP 403
                    # that looks exactly like a bad API key and is not one.
                    "User-Agent": USER_AGENT,
                },
            )
            try:
                with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
                    payload = _json.loads(response.read())
                break
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")[:200]
                result.reason = f"http_{exc.code} ({keys.redact(api_key)}): {detail}"
                if attempt == 1 or exc.code not in (400, 422, 429):
                    result.latency_ms = int((time.monotonic() - started) * 1000)
                    return result
            except Exception as exc:  # noqa: BLE001 - an outage must not become ours
                result.reason = f"{type(exc).__name__}: {exc}"
                result.latency_ms = int((time.monotonic() - started) * 1000)
                return result
        else:  # pragma: no cover - the loop always breaks or returns
            return result

        result.latency_ms = int((time.monotonic() - started) * 1000)
        usage = payload.get("usage") or {}
        result.tokens_in = usage.get("prompt_tokens", 0) or 0
        result.tokens_out = usage.get("completion_tokens", 0) or 0

        choices = payload.get("choices") or []
        if not choices:
            result.reason = "no choices in response"
            return result

        message = choices[0].get("message") or {}
        text = (message.get("content") or "").strip()
        if not text:
            result.reason = f"empty content (finish_reason={choices[0].get('finish_reason')})"
            return result

        # Some models wrap JSON in a ```json fence despite response_format.
        if text.startswith("```"):
            text = text.split("\n", 1)[-1].rsplit("```", 1)[0].strip()

        try:
            parsed = _json.loads(text)
        except _json.JSONDecodeError as exc:
            result.reason = f"unparseable JSON: {exc}"
            return result

        if not isinstance(parsed, dict):
            result.reason = "response was not a JSON object"
            return result

        result.ok = True
        result.data = parsed
        return result


@dataclass
class RoutedLLM:
    """Two providers, split by what the job costs to get wrong.

    Generation goes to the strongest model configured, because a talking point
    is the one thing on the page a student reads that a model wrote.
    Extraction and validation go to the cheap fast one, because §6.8's
    validator has to quote a span we then check ourselves - model capability is
    deliberately not load-bearing there.
    """

    generation: OpenAICompatProvider
    classification: OpenAICompatProvider
    name: str = "routed"

    def structured(
        self,
        *,
        job: str,
        system: str,
        user: str,
        schema: dict[str, Any],
        max_tokens: int = 16_000,
    ) -> LLMResult:
        primary = self.generation if job in GENERATION_JOBS else self.classification
        secondary = self.classification if job in GENERATION_JOBS else self.generation

        result = OpenAICompatLLM(provider=primary).structured(
            job=job, system=system, user=user, schema=schema, max_tokens=max_tokens
        )
        if result.ok or primary is secondary or not secondary:
            return result

        # Fail over rather than produce nothing. A provider can be unreachable
        # from one network and fine from another - a corporate proxy, a region,
        # a DNS route - and a company page should not lose its talking points
        # because the preferred endpoint was unreachable from this machine.
        # The reason from the first attempt is kept: a silent failover is how
        # you end up not noticing a provider has been dead for a week.
        log.warning(
            "llm failover %s -> %s for %s: %s",
            primary.name,
            secondary.name,
            job,
            result.reason,
        )
        fallback = OpenAICompatLLM(provider=secondary).structured(
            job=job, system=system, user=user, schema=schema, max_tokens=max_tokens
        )
        if fallback.ok:
            fallback.reason = f"failover from {primary.name}: {result.reason[:80]}"
        return fallback


def _rough_tokens(text: str) -> int:
    """Cheap token estimate, used only to decide whether caching can engage.

    Deliberately approximate and deliberately not `tiktoken` (which is the
    wrong tokeniser for these models). An estimate is enough for a yes/no on a
    breakpoint; nothing downstream depends on the number.
    """
    return max(1, len(text) // 4)


def should_cache_system(system: str, model: str) -> bool:
    """Is a cache breakpoint on this system prompt worth setting?

    Only when the prefix clears the model's minimum. Below it the API caches
    nothing and says nothing: no error, `cache_creation_input_tokens: 0`, and
    a bill that never improves.

    The minimum is NOT monotonic across models — 512 on Opus 5, 1024 on Sonnet
    5, 4096 on Haiku 4.5 — so the same prompt can cache on one route and not on
    the next. That is a fact to encode, not to pad a prompt around: writing
    filler to clear a cache bar makes the prompt worse and saves fractions of a
    rupee, and this module's prompts are short because short is correct.
    """
    return _rough_tokens(system) >= profile_for(model).cache_min_tokens


# ─────────────────────────────────────────────────────────────
#  RESOLUTION
# ─────────────────────────────────────────────────────────────

_cached: LLM | None = None


def get_llm(*, refresh: bool = False) -> LLM:
    """The module's LLM, resolved from whatever keys are configured.

    Order is quality first, then availability:

        Anthropic     the master plan's roster, and strict JSON schema
                      support - which is what makes a hallucinated claim id
                      structurally impossible rather than merely caught.
        NVIDIA NIM    OpenAI-compatible, a strong open model, per-key rate
                      limits that a pool of keys multiplies.
        Groq          fast and cheap; on its own it serves every job.
        nothing       NullLLM. Generation is off, the page still renders, and
                      it says which feature is missing and why.

    With both OpenAI-compatible providers configured they SPLIT by job rather
    than one winning: NVIDIA writes the talking points, Groq does the
    extraction and the validation. That is master plan §47.1's tier routing
    surviving a change of provider - the strongest model available writes the
    one thing a student reads, and the cheap fast one does the checking.
    """
    global _cached
    if _cached is not None and not refresh:
        return _cached

    keys.load_keys()

    anthropic_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if anthropic_key:
        _cached = AnthropicLLM(api_key=anthropic_key)
        return _cached

    nvidia = OpenAICompatProvider.nvidia()
    groq = OpenAICompatProvider.groq()

    if nvidia and groq:
        _cached = RoutedLLM(generation=nvidia, classification=groq)
    elif nvidia or groq:
        _cached = OpenAICompatLLM(provider=nvidia or groq)
    else:
        _cached = NullLLM()
    return _cached


def set_llm(llm: LLM | None) -> None:
    """Inject an implementation. Tests use this; nothing else should."""
    global _cached
    _cached = llm


def is_available() -> bool:
    return get_llm().name != "null"


# ─────────────────────────────────────────────────────────────
#  DEGRADATION
# ─────────────────────────────────────────────────────────────

#: Features that are switched off when there is no model access. Same shape as
#: a missing upstream module, because it is the same situation: an input we do
#: not have, a feature we therefore do not show, and a sentence saying so.
#: Never an empty box.
_LLM_FEATURES: dict[str, tuple[str, str]] = {
    JOB_TALKING_POINTS: (
        "Interview talking points",
        "Interview talking points — needs model access, which isn't configured. "
        "Every fact on this page is unaffected: they come from student reports, "
        "not from a model.",
    ),
}


def degraded_features(jobs: Sequence[str] = (JOB_TALKING_POINTS,)) -> list[DegradedFeature]:
    """What to tell the student when generation is switched off."""
    if is_available():
        return []
    out: list[DegradedFeature] = []
    for job in jobs:
        feature, explanation = _LLM_FEATURES.get(job, (job, f"{job} needs model access."))
        out.append(
            DegradedFeature(
                feature=feature,
                needs_module="LLM",
                needs_module_name="Language model access",
                explanation=explanation,
            )
        )
    return out
