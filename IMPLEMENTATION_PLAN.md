# M15 — Implementation plan

Four workstreams, in the order they should be built. Written against the code
that exists today (98 tests, 13 gates, all green) and
`plan_in_depth/M15_Company_Guider.md` as the source of truth.

**Repo rule that governs this document:** *if a behaviour is not in the spec,
change the spec first.* §6 of this plan lists every spec amendment each
workstream needs, and those edits land in the same commit as the code.

| # | Workstream | Spec | Est. | Depends on |
|---|---|---|---|---|
| A | Launchers: `start_all.bat` + `start_company.bat` | — (tooling) | 0.5 d | nothing |
| B | Talking-point generation | §6.6 | 2 d | A (comfort), LLM client |
| C | Official-source extraction + validation | §6.8 | 3 d | B's LLM client |
| D | Full UI redesign, new screens | §2.3, §8 | 4–5 d | C for the admin screen |

Total ≈ 10 working days. A is deliberately first: you will run it two hundred
times while building B–D.

---

## 0. Decisions taken

Recording these so they are not re-litigated mid-build.

**0.1 — Launcher naming.** `start_all.bat` (unified) and `start_company.bat`
(this module alone). `start.bat` survives as a six-line dispatcher, because
`README.md`, `PORTS.txt`, `dependencies.txt` and two `ErrorNote` components in
the frontend all tell the user to type `start.bat`. Breaking that to rename a
file is a bad trade.

**0.2 — One window, not five.** All panes live in one Windows Terminal window;
the **last tab is the control tab** and owns shutdown. Shutdown stays
**PID-based** — the existing comment block in `start.bat` explains why
(`taskkill /FI "WINDOWTITLE eq …"` can take down the whole terminal host on
Windows 11), and that lesson does not get un-learned.

**0.3 — Model roster comes from the master plan, not from defaults.**
`AI_Interviewer_Master_Plan.md` §47.1 already assigns tiers, and routing rule 4
says tier assignment must be a config value rather than a code change:

| Job | Model | Why (§47.1) | Notes |
|---|---|---|---|
| Talking points | `claude-sonnet-5` | mid tier: "company-brief assembly" | adaptive thinking, `effort: medium` |
| Official extraction | `claude-haiku-4-5` | cheap tier: "classification/extraction" | **no `effort`, no thinking** — both error on Haiku 4.5 |
| Extraction validation | `claude-haiku-4-5` | same | model capability is *not* load-bearing here — see C.4 |

Overridable per job via `M15_MODEL_TALKING_POINTS` / `M15_MODEL_EXTRACTION`.
If any of these ever produces work a student sees as a score, §47.1 routing
rule 1 forces it to mid tier or above — talking points already are.

**0.4 — Platform_Core gets bumped to v0.3.0.** Workstream D changes `Layout`,
`Card`, `Button` and the token file, all of which live in
`MNEMOS-PREP/Platform_Core`, pinned at v0.2.0 (frontend) / v0.1.0 (backend —
note the two are already out of step). There is no local checkout, so D starts
by cloning it. Iteration happens against a `file:` override; the tag is cut
once M15's screens are green.

**0.5 — No API key is a degradation, not a failure.** Same rule as a missing
upstream module: the page renders, the generated block is omitted, and the page
says why. `llm.py` returns `NullLLM` when `ANTHROPIC_API_KEY` is unset, and
`CompanyPage.degraded` carries a `DegradedFeature` for it. This also keeps the
entire test suite offline.

---

## A. Launchers

### A.1 What gets built

```
start.bat                 dispatcher  (no args -> all;  company|m15 -> module;  check)
start_all.bat             every service this repo runs + any sibling module repos
start_company.bat         M15 only: API 8115, web 5215, control
scripts\_engine.bat       the single implementation both launchers call
scripts\services.txt      the service table  (add a row, get a tab)
scripts\control.bat       the control tab: health table, then the Y/N prompt
scripts\_pane.ps1         writes its own PID to .run\<id>.pid, then execs the service
.run\                     PID files  (gitignored)
```

Two scripts, one engine. `start_company.bat` is `_engine.bat` filtered to
`m15-*`; `start_all.bat` is `_engine.bat` unfiltered plus sibling discovery.

### A.2 The service table

`scripts\services.txt` — pipe-delimited, comments allowed. Adding a service is
adding a line; no batch is edited.

```
# id      | label     | cwd      | command                                                                            | url                      | health
m15-api   | M15 API   | Backend  | .venv\Scripts\python.exe -m uvicorn backend_M15_Company_Guider.app:app --reload --port 8115 | http://127.0.0.1:8115 | /health
m15-web   | M15 Web   | Frontend | npm run dev                                                                        | http://localhost:5215    |
```

### A.3 One window — the mechanism

Do **not** build one giant `wt … ; new-tab … ; new-tab …` command line; the
`;` separators need escaping through both `cmd` and PowerShell and it is
unreadable. Instead, name the window and add tabs to it one call at a time:

```
wt -w ai-interviewer new-tab --title "M15 API" -d "<cwd>" powershell -NoProfile -File scripts\_pane.ps1 -Id m15-api -Cmd "<command>"
```

The first call creates the window; each later call lands in the same one. Tabs
appear in call order, so the control tab — added last — is the last tab.

`_pane.ps1` is four lines: write `$PID` to `.run\<id>.pid`, then invoke the
command. The service runs as a child of that PowerShell process, so
`taskkill /PID <pid> /T /F` takes the tree — the same shutdown the current
`start.bat` already does, just sourced from a file instead of a `for /f`
capture (which is impossible once `wt` owns the process tree).

The launcher polls for each `.run\<id>.pid` to appear (2 s timeout) so it can
report `[pid 1234]` or `FAILED to launch`, exactly as today.

**Fallback:** if `where wt` fails (Windows 10 without Terminal), fall back to
the current `Start-Process cmd -PassThru` path — separate windows, same PID
files, same control logic. Detected once, reported in the header.

### A.4 The control tab

Owns everything the current control window owns, plus a readiness table —
Rule 1, every wait has a name:

```
  M15 · Company Guider

  service     url                        pid     state
  M15 API     http://127.0.0.1:8115      12440   ready       (health ok in 2.4s)
  M15 Web     http://localhost:5215      18332   ready
  M04         http://127.0.0.1:8104      -       not running -> "Your preparation" is off

  Close all service windows? (Y/N):
```

- polls each `health` path until 200 or 30 s, printing what it is waiting for
- prints the `/v1/deps` result, so the degraded banner is explained *before*
  the student-facing page shows it
- **Y** → `taskkill /PID <pid> /T /F` for every `.run\*.pid`, delete the files,
  exit (each tab closes as its process dies)
- **N** → leave running, print the PIDs and the `taskkill` line
- unknown answer → re-prompt, as today

### A.5 `start_all.bat` and sibling repos

`start_all` launches every row in the table, then reads `module.json`'s
`depends_on[].repo`, derives the folder name from the URL's last segment, and
looks for `..\<Name>\scripts\_engine.bat`:

- found → call it with `--attach ai-interviewer`, so M04 and M02 land as tabs
  in the *same* window and their PIDs join `.run\`
- present but no engine → skip with `[skip] M04 found but has no launcher —
  start it yourself`
- absent → nothing (this is the normal case, and it is not an error)

That turns "demonstrate graceful degradation" into a one-key operation: run
`start_company` for the degraded page, `start_all` for the complete one.

### A.6 Checks

`start_all.bat check` / `start.bat check` keep today's behaviour (verify
prerequisites, launch nothing) and additionally validate `services.txt` parses
and that no two rows claim the same port.

---

## B. Talking-point generation (§6.6)

The rendering, the staleness suppression and five gate tests already exist in
`assembly.py:render_talking_points`. Nothing writes rows. This fills that hole
and **adds nothing to the read path** — every existing guarantee still holds
because generation is a *writer* behind the same gate.

### B.1 New files

```
Backend/backend_M15_Company_Guider/
  llm.py                 provider interface, telemetry, NullLLM
  talking_points.py      pure logic: selection, prompt build, validation
  jobs/__init__.py
  jobs/talking_points.py CLI + Batch API runner
```

`talking_points.py` stays pure over in-memory objects, like `trust.py` /
`verification.py` / `submissions.py`. `service.py` keeps the DB I/O. That is
what makes B testable without a database *and* without a network.

### B.2 `llm.py` — the one place that talks to Anthropic

```python
class LLM(Protocol):
    def structured(self, *, job: str, system: str, user: str,
                   schema: dict, model: str | None = None,
                   company_id: uuid.UUID | None = None) -> dict | None: ...

def get_llm() -> LLM:          # AnthropicLLM if key present, else NullLLM
def llm_degraded() -> list[DegradedFeature]
```

- SDK: `anthropic` (add to `pyproject.toml`). Structured output via
  `output_config={"format": {"type": "json_schema", "schema": …}}` — the raw
  schema path, not `messages.parse()`, because B.4 needs a *dynamic* enum the
  Pydantic path cannot express. The result is then validated by a Pydantic
  model client-side, so we get both.
- `stop_reason` is checked **before** `content` is read. A `refusal` returns
  `None` and the job records it; it never raises into a request.
- Prompt caching: `cache_control: {"type": "ephemeral"}` on the system block.
  Sonnet 5's minimum cacheable prefix is **1024 tokens** — verify the rules
  prompt clears it with `client.messages.count_tokens` and assert it in a test,
  otherwise the cache silently never fills. Do **not** bother caching the
  Haiku 4.5 extraction prompt in C: its minimum is 4096 tokens and our prompt
  will not reach it.
- No `temperature` / `top_p` / `top_k` (removed on Sonnet 5).
- `max_tokens=16000`, non-streaming (offline job, nobody is watching).
- Telemetry row per call in `m15_model_call` — the master plan §46 `model_calls`
  shape, module-scoped: `job, model, tokens_in, tokens_out, cached_in,
  cost_inr, latency_ms, ok, company_id, created_at`. `cache_read_input_tokens`
  is logged specifically so a cache that stops working is visible rather than
  merely expensive.
- `NullLLM.structured` returns `None` and logs once.
- `StubLLM` (test double, in `tests/`) returns canned payloads. **No test in
  this repo ever opens a socket.**

### B.3 Selection — the LLM is handed a menu, never a blank page

Deterministic, no model involved:

1. **Prompts** (the questions) come from the corpus, not the model. Candidate
   prompts are `questions_hr` / `questions_tech` claims, ranked by
   `corroboration_count` then recency, `verification_state != rejected`, not
   stale. A talking point's `prompt` is therefore *itself a sourced fact* —
   "asked 7/8 reports", with a source chip — which is a strictly stronger
   position than §6.6's example implies.
2. **Grounding claims** are non-rejected, non-stale claims from
   `products, tech_stack, recent_work, locations, growth, culture, process,
   technical`, ranked by `(state, corroboration, freshness)`, capped at 12.
3. If fewer than 3 grounding claims survive, **generate nothing** and record
   `reason: insufficient_grounding`. A company page with two facts does not get
   coaching invented on top of it.

### B.4 Generation — hallucinated IDs made structurally impossible

The request schema constrains `grounding_claim_ids` to an `enum` of exactly the
UUIDs we just offered:

```python
"grounding_claim_ids": {
  "type": "array", "minItems": 1,
  "items": {"type": "string", "enum": [str(c.id) for c in offered]}
}
```

JSON-Schema `enum` is supported by structured outputs, so a claim ID the model
invented cannot be returned at all. `prompt_claim_id` is constrained the same
way. What the model is allowed to author is exactly three fields:
`suggested_angle`, `likely_followups`, `avoid.text` — framing, never knowledge.

`additionalProperties: false` everywhere; `required` on every field.

### B.5 Validation — five deterministic screens, applied before persistence

In `talking_points.py`, pure, unit-tested:

| # | Screen | Failure action |
|---|---|---|
| 1 | every `grounding_claim_id` ∈ offered set (belt to the schema's braces) | drop point |
| 2 | `prompt` is **looked up by ID**, never taken from model output | — (structural) |
| 3 | `grounding_claim_ids` non-empty | drop point |
| 4 | **number/name screen**: every digit-bearing token and every capitalised non-sentence-initial token in `suggested_angle` / `likely_followups` / `avoid.text` must appear in the concatenated text + `structured` values of its grounding claims, modulo a stoplist of generic words | drop point, record the offending token |
| 5 | stance: if *every* grounding claim is `company_stated`, the point is persisted with `stance=company_stated` and the UI renders it as "Company says" | reclassify, never drop |

Screen 4 is the cheap version of a fact-link check, at the granularity §6.6
asks for (one claim per suggestion). It catches the only failure that matters
here: a plausible number or product name the model supplied itself.

Every drop is written to `m15_generation_run` with its reason. Generation gets
the same provenance discipline the facts get.

### B.6 Persistence and refresh

- `service.regenerate_talking_points(session, company_id, variant_id=None)`:
  delete existing rows for that (company, variant), insert the survivors,
  commit. Never mutates claims.
- `freshest_grounding_at` is set to **min(`last_confirmed_at`)** across
  grounding claims — the oldest link is what decides staleness. The field name
  is kept for schema stability and the semantics are documented in §5 (see
  amendment 6.3).
- Triggers: (a) `POST /v1/admin/companies/{id}/talking-points/generate`,
  (b) `python -m backend_M15_Company_Guider.jobs.talking_points --all`,
  (c) nightly Batch API run — `client.messages.batches.create` with
  `custom_id = str(company_id)`, 50% discount, per master plan §47.1 ("Batch
  API for all offline work … bulk company-brief refreshes"). Results are keyed
  by `custom_id`, never by position.
- **Not** in the request path. §11 budgets 6 s / ₹2 per company, cached; a
  student's page load never triggers generation.

### B.7 Tests (target: +18, of which 4 are gates)

Gates:
- `AC-15.6b` — no persisted talking point references a claim outside its
  offered set (property test, 100 generated batches against `StubLLM`)
- `AC-15.6c` — no persisted talking point contains a number absent from its
  grounding claims
- `AC-15.7b` — a point grounded solely on `company_stated` claims never renders
  with confirmed styling
- `AC-15.5b` — `render_talking_points` still omits a point the moment any
  grounding claim goes stale, *after* generation has run (the existing five
  gates keep passing unchanged)

Unit: selection ranking, insufficient-grounding refusal, each of the five
screens, `NullLLM` path leaves the page renderable with a `degraded` entry,
refusal `stop_reason` handled, batch result keyed by `custom_id`.

---

## C. Official-source extraction (§6.8)

The receiving end already exists and is already safe:
`verification.supports()` rejects any `official`/`web` source whose
`extraction_validated` is not `True`, which drops the claim to `rejected`,
which `build_fact_blocks` never renders. **We are filling a hole in a chain
that is already wired.** That is why C is mostly ingestion plumbing plus one
carefully built validator.

### C.1 New files

```
Backend/backend_M15_Company_Guider/ingest/
  __init__.py
  robots.py     robots.txt fetch, parse, cache, honour — no exceptions
  fetcher.py    rate limit, daily quota, UA, timeouts, size cap
  extract.py    LLM extraction, one strict schema per block
  validate.py   THE GUARDRAIL — two stages, see C.4
  pipeline.py   orchestration: curated URL -> claim + validated source
Backend/backend_M15_Company_Guider/jobs/official.py    CLI runner
```

### C.2 Compliance, enforced in code and in a gate test

Every line of §6.8's box becomes an assertion:

| Rule | Implementation | Test |
|---|---|---|
| robots.txt honoured, always, incl. careers paths | `robots.can_fetch(url)` called by `fetcher.get()`; there is no other fetch entry point | fake transport asserts robots requested first; a `Disallow: /careers` blocks the careers fetch |
| curated domains only, no open crawl | URL host must equal `OfficialSources.official_domain` or a subdomain | off-domain URL raises |
| no login-walled content | redirects to a host with `login`/`signin` path or a 401/403 → abort, mark source unusable | asserted |
| 1 req / domain / 10 s, max 200 / day / domain | `m15_fetch_log` rows + a check in `fetcher.get()` | clock-injected test |
| UA identifies project + contact URL | `M15-CompanyGuider/0.1 (+<M15_CONTACT_URL>)`; refuses to fetch if the env var is unset | asserted |
| store excerpt ≤300 chars, URL, timestamp — **not** page copies | `ClaimSource.excerpt = text[:300]`; no column anywhere holds page bodies | schema test asserts no field >300 is persisted |
| no personal data about interviewers/employees | person-name screen on extracted text, reusing `submissions._NAME_HINT`; a hit voids the extraction | asserted |
| takedown honoured within 7 days | `m15_takedown` table + `POST /v1/admin/takedown` + a job that purges claims/sources for the URL and blocks re-fetch | test asserts purge removes claim, source and excerpt |

All of these carry `@pytest.mark.gate`. The spec calls this the "CI compliance
check" (build order, day 10) — this is it.

### C.3 Extraction

Per block, a strict tool schema. Only blocks where official material is
ingestible per the `_TRUST` matrix in `trust.py`:

```
eligibility   {min_percentage, min_cgpa, max_backlogs, backlogs_allowed, bond_months}
locations     {city, country}
products      {name, description<=120}
tech_stack    {technology}
recent_work   {headline<=120, dated_on}
growth        {statement<=160}         -> stance=company_stated via stance_for()
culture       {statement<=160}         -> stance=company_stated via stance_for()
compensation  {package_lpa, band}      official only — web is None in the matrix
```

`stance_for(SourceType.official, block)` already returns `company_stated` for
culture/growth, and `verify()` already caps those at `reported`. No new code —
just do not bypass the helpers.

Input to the model is one page chunk (≤4000 chars) at a time; the chunk text is
retained in memory only, and only the matched ≤300-char excerpt is persisted.

### C.4 Validation — the part that has to be right

§6.8: *"that extraction is re-checked against its source text before it becomes
a claim. Cheap, targeted, and it catches the one failure that matters: an
extractor inventing a number nobody wrote."*

Two stages, cheap first:

**Stage 1 — deterministic, no model call.**
Every numeric value in the extracted JSON must appear literally in the source
chunk under normalisation: `60` matches `60%`, `60 %`, `60 percent`, `sixty
percent`; `6.0` matches `6` and `6.0` for CGPA. Every boolean/enum must have a
trigger phrase present (`backlogs_allowed: 0` requires `no …backlog` /
`zero backlog` / `without backlog`). **A number that is not in the text fails
here and never reaches a model.** This alone catches the failure §6.8 names.

**Stage 2 — entailment with a proof, only for what survives stage 1.**
`claude-haiku-4-5`, structured output:

```json
{"supported": true, "evidence": "<exact substring of the source text>"}
```

The returned `evidence` is then checked to be a **literal substring** of the
source chunk. If it is not, the validation fails regardless of what the model
said. That inverts the trust relationship: we are not believing the validator,
we are asking it to point, and then checking that the thing it pointed at
exists. Model capability stops being load-bearing, which is why cheap tier is
the right call here.

Outcome → `ClaimSource.extraction_validated = True | False`, then
`service.reverify_company()`. A `False` makes the claim `rejected` and it is
never rendered. `excerpt` is set to the validated `evidence` (≤300 chars), so
the source chip shows the sentence that actually supports the fact.

### C.5 Admin surface (spec §7 already lists these)

```
GET    /v1/admin/companies/{id}/official        curated URLs
PUT    /v1/admin/companies/{id}/official        curate (5 min per company)
POST   /v1/admin/companies/{id}/official/fetch  robots-checked refresh
POST   /v1/admin/takedown                       correction / removal
GET    /v1/admin/fetch-log?domain=              quota + robots audit
```

`origin_key` for official sources stays **publisher, not page** —
`origin_key_for()` already returns `host:<netloc>`, so four pages on
`careers.acme.com` remain one source and cannot corroborate each other. Do not
"fix" that.

### C.6 What C explicitly does not build

§6.8b's open-licensed question banks. Those go to M5 and must never enter M15's
"what they ask" block — the moment they do we have manufactured exactly the
confident wrongness this module exists to prevent. No `licence` /
`attribution` columns are added, because nothing licensed is ingested here.

### C.7 Tests (target: +26, of which 8 are gates)

The eight compliance gates in C.2, plus: numeric normalisation table,
stage-1 rejection of an invented number, stage-2 rejection when `evidence` is
not a substring, a `company_stated` block never reaching `confirmed` through
the official path, quota exhaustion, robots re-check TTL, takedown purge, and
an end-to-end fixture: careers-page HTML → `{min_percentage: 60,
backlogs_allowed: 0}` → validated → rendered with a source chip and a date.

---

## D. Full UI redesign, new screens

Chosen scope: app-shell redesign (sidebar + command palette), company
dashboard, new routes, plus the design-system work in Platform_Core.

### D.1 Platform_Core v0.3.0 — do this first, and locally

There is no local checkout today. Order of operations:

1. `git clone https://github.com/MNEMOS-PREP/Platform_Core ../Platform_Core`
2. In `Frontend/package.json`, temporarily point `"@ai/core": "file:../../Platform_Core"`
   so both repos iterate together without tagging anything.
3. Build D.2 and D.3 against the local copy.
4. When M15's screens are green: tag `v0.3.0`, push, restore the
   `github:MNEMOS-PREP/Platform_Core#v0.3.0` spec in `Frontend/package.json`,
   run `npm run build` + `npx tsc --noEmit`, commit the bump.
5. Bump the backend pin from **v0.1.0 → v0.3.0** in the same commit. Those two
   are currently out of step and it will bite someone.

**What goes in core (platform contract):** tokens, `Layout`/`AppShell`,
`Card`, `Button`, `Tabs`, `Rail`, `CommandPalette`, `Skeleton`, `StatTile`, and
every provenance component. **What stays in M15:** all three—now five—screens
and anything that knows what a drive is. The line is the one
`dependencies.txt` already draws; do not move it.

### D.2 Design system (core)

- **Type scale**: a real modular scale replacing the current three sizes;
  display / heading / body / caption / mono, with `text-wrap: balance` kept.
- **Colour**: keep the verification palette exactly as-is — it is the platform's
  core UI contract (confirmed / reported / contested / company) and the gates
  depend on the semantics. Everything *around* it (canvas, surface, line,
  brand) gets re-cut for a denser, less generic surface.
- **Elevation + motion**: two elevation steps, one 150 ms ease for state
  changes, all behind `prefers-reduced-motion` (already respected in
  `styles.css`).
- **Dark mode**: tokens defined on bare `:root`, redefined under
  `@media (prefers-color-scheme: dark)` and `[data-theme="dark"]`.
- **Non-negotiable, carried forward from `styles.css`:** colour is never the
  only signal. Every verification state keeps its text label and border. A
  student on a monochrome display or a screen reader must still tell a
  confirmed fact from a rumour. Any new component that encodes state in colour
  alone fails review.

### D.3 New information architecture

```
/                             -> /companies
/companies                    search  (redesigned)
/companies/:id                company dashboard  (was: one long scroll)
/companies/:id/questions      what they ask  — topics, ranked questions
/companies/:id/prep           your preparation + START HERE actions
/companies/:id/experiences    the corpus, verbatim
/companies/:id/submit         submission form  (kept, restyled)
/admin/companies/:id/sources  curated official sources  (needs C.5)
/admin/queue                  submission review queue   (endpoint exists)
```

The current `CompanyPageView.tsx` is 379 lines rendering eight sections in one
column. Splitting it is the redesign: the dashboard keeps START HERE, the
degraded banner, the process block and a rail of stat tiles, and links out to
the three detail routes.

**Sidebar + `⌘K` palette** in core's `AppShell`; the palette searches companies
via the existing `/v1/companies?q=` endpoint and jumps to routes. Nav items
come from each module's `nav.ts` (M15's already exists), so the shell is
correct when the platform shell mounts M15 later.

### D.4 Screens, concretely

**Search** — the screen in the screenshot. Logo tiles, sector/size/campus
filters, "companies your batch is sitting for" first, recent searches,
full keyboard navigation, a real skeleton instead of a centred spinner, and
`data_sufficiency` shown per row so a student knows before clicking whether
there is anything there.

**Company dashboard** — stat rail (`report count`, `rounds`, `cutoff`,
`selection rate` where known), START HERE promoted to a hero card, the degraded
banner above the fold as today, process block as a proper stepper, and
section cards that link to the detail routes.

**Talking points (B)** — its own card with the sourced question as the heading
("*Why Zoho and not a bigger company?*" · asked 7/8 reports · source chip),
the generated angle indented under `→`, follow-ups, and the "don't say" line
from `avoid`. A `company_stated`-stance point renders in the company palette
with a "Company says" label — never a check mark.

**Official sources admin (C)** — the curation screen from build-order day 9:
the five URLs per company, last fetch, robots status, quota remaining, the
extracted facts with their validation result, and a one-click re-fetch. This is
the screen that makes C's compliance visible instead of buried in a log.

### D.5 Checks

`npm run build` and `npx tsc --noEmit -p tsconfig.base.json` stay green. The
five backend gates that assert *rendering* semantics
(AC-15.4 / 15.7 community tray and company-stated styling) are backend tests
and keep passing; the corresponding frontend behaviour is asserted by reading
`CompanyPageView` against them during review — if the redesign moves a
one-source claim out of `CommunityTray`, that is a P0 regardless of what the
Python suite says.

---

## 5. Sequencing

```
day 1        A   launchers                              <- you use these all week
day 1–2      B1  llm.py + telemetry + StubLLM + NullLLM degradation
day 2–4      B2  talking points: selection, schema, five screens, gates
day 4–7      C   ingestion: robots, fetcher, extract, validate, admin, gates
day 5–9      D1  Platform_Core v0.3.0 (parallel — no backend dependency)
day 7–11     D2  screens (needs B for the talking-point card, C for admin)
day 11       —   spec amendments, README/PORTS/dependencies refresh, tag bump
```

D1 is the only thing that can run in parallel, and it is deliberately placed
there: it has no backend dependency, so it absorbs any slip in C.

The UI is last on purpose. Redesigning the company page before B and C exist
means redesigning it twice — the talking-point card and the source-curation
screen are new *data*, not new decoration. If you want the visual change
sooner, pull D1 forward; it is already scheduled to overlap.

---

## 6. Spec amendments (land in the same commits)

`plan_in_depth/M15_Company_Guider.md` is the source of truth, so these are
prerequisites, not paperwork:

1. **§6.6** — the talking-point `prompt` is a *sourced claim*, not model output;
   the model chooses which sourced question to build on and authors only the
   angle, follow-ups and "don't say". Add the `avoid` field. Add the five
   validation screens. State that a point grounded solely on `company_stated`
   claims inherits that stance.
2. **§6.8** — record the two-stage validator (deterministic numeric check,
   then substring-proof entailment) and the fetch-log / takedown tables.
3. **§5** — additive fields: `TalkingPoint.{stance, avoid_text,
   avoid_grounding_claim_ids, prompt_claim_id, generated_by, generated_at}`;
   `RenderedTalkingPoint.{stance, avoid, prompt_source}`. Define
   `freshest_grounding_at` as min(`last_confirmed_at`) across grounding claims.
   New tables `m15_fetch_log`, `m15_takedown`, `m15_model_call`,
   `m15_generation_run`. **Additive only** — `GET /v1/companies/{id}/page` is
   a contract five modules read.
4. **§7** — add `POST /v1/admin/companies/{id}/talking-points/generate` and
   `GET /v1/admin/fetch-log`.
5. **§11** — per-operation model tier, effort, and caching, with the note that
   Haiku 4.5 takes neither `effort` nor adaptive thinking.
6. **§8** — the new routes and the shell redesign.
7. **§13** — the twelve new gates (4 from B, 8 from C), added to the table in
   `README.md` alongside the existing five.

---

## 7. Risks, and what is done about each

| Risk | Mitigation |
|---|---|
| A model invents a company fact inside a talking point | Grounding IDs are schema-enumerated (impossible to invent); screen 4 rejects any number or proper noun not present in grounding text; gate test over 100 batches |
| The extraction validator rubber-stamps a fabricated number | Stage 1 is deterministic and runs first — a number absent from the page never reaches a model. Stage 2 must produce a literal substring, which we verify ourselves |
| Cost drifts past §11's ₹2/₹3 budget | `m15_model_call` telemetry per job; Batch API 50% for the nightly run; prompt caching with a `count_tokens` test guarding the 1024-token minimum so the cache actually fills |
| Tests start needing a network | `get_llm()` is injectable; `StubLLM` in `tests/`; a session-scoped fixture that fails any test which constructs a real client |
| Platform_Core bump breaks the other 18 repos | It cannot — every repo is pinned by tag and moves on its own schedule. That is the whole point of the pinning, and it is why we tag v0.3.0 rather than tracking `main` |
| Redesign quietly breaks a rendering guarantee | AC-15.4 / AC-15.7 are read as a review checklist against the new `CompanyPageView`; a one-source claim outside the community tray is a P0 |
| `wt.exe` absent on a marker's machine | Detected; falls back to the current separate-window behaviour with identical PID-file shutdown |

---

## 8. Definition of done

- `start_all.bat` and `start_company.bat` bring the stack up in one window,
  last tab prompts, **Y** closes exactly what was opened and nothing else
- `python -m backend_M15_Company_Guider.jobs.talking_points --all` populates
  talking points for every seeded company, and every rendered point traces
  every company-specific term to a claim
- `POST /v1/admin/companies/{id}/official/fetch` turns a real careers page into
  `{min_percentage: 60, backlogs_allowed: 0}`, validated against the source
  text, rendered with a source chip and a date — and an invented number is
  rejected before it becomes a claim
- 98 → ~142 tests, 13 → 25 gates, `ruff` clean, `tsc --noEmit` clean
- The spec was edited first, in every case
