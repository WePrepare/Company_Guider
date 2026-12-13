# M15 · Company Guider

Part of the [AI Interviewer](https://github.com/MNEMOS-PREP) platform. This repo holds one module and runs on its own, without the other modules.

Built on one rule: if we can't show where a fact came from, we don't show the fact.

Three days before a drive a student wants to know what the company asks, how many rounds there are, what the cutoff is, and whether they are ready. Today that comes from a WhatsApp forward and a senior who half-remembers. This is the reliable version.

| | |
|---|---|
| Ports | API 8115 · web 5215 ([PORTS.txt](PORTS.txt)) |
| API docs | http://127.0.0.1:8115/docs |
| Upstream health | http://127.0.0.1:8115/v1/deps |
| Spec | [plan_in_depth/M15_Company_Guider.md](plan_in_depth/M15_Company_Guider.md) |

## Run

```bat
start_company.bat
```

This opens one Windows Terminal window with a tab per service. The last tab is the control tab: it names what it is waiting for while services come up, then asks whether to close them. **Y** closes exactly what was opened, **N** leaves it running. Shutdown is by PID, never by window title. `start_all.bat` also starts any sibling module repo on disk, and a new service is one line in [`scripts/services.txt`](scripts/services.txt).

If pages look empty, seed the data with `python seed.py` in `Backend`, then open http://localhost:5215.

## Missing modules degrade, they don't break

M15 can use M04 (skill graph) and M02 (JD parser), and neither is required. When one is down the page still renders, the feature that needed it is switched off, and the page says which module it needed. A missing dependency narrows the scope of what we show, never the quality, and never silently.

Dependencies are declared in [`module.json`](module.json), explained in [`dependencies.txt`](dependencies.txt) and probed at request time. To point at a running instance, set `M04_BASE_URL`.

## Shared code

`@ai/core` and `ai-core` come from [Platform_Core](https://github.com/MNEMOS-PREP/Platform_Core), pinned by tag (v0.1.0). This module keeps working on that version until you deliberately bump it, run the tests and commit the bump. The provenance components belong to Platform_Core because what a sourced fact looks like is a platform contract.

## Layout

```
plan_in_depth/M15_Company_Guider.md   the spec
module.json, dependencies.txt         dependencies, machine and human readable

Backend/backend_M15_Company_Guider/
  app.py            runs this module on :8115
  router.py         API surface
  models.py         data contracts
  trust.py          source and block trust, TTLs
  verification.py   promotion rule
  ranking.py        likely-question ranking, weighted by your gaps
  submissions.py    submission pipeline
  assembly.py       page assembly, talking points
  talking_points.py generation: selection, schema, the five screens
  ingest/           robots, fetcher, extraction, two-stage validator
  llm.py            the only route to a model
  keys.py           credential loading and load splitting
  schema.py         additive schema repair on startup
  archive.py        placement-cell archive rules (pure)
  jobs/             offline runners (curate, archive, talking_points, official)
  service.py        orchestration over the database
  tests/            260 tests, 35 of them release gates

Frontend/frontend_M15_Company_Guider/
  src/ui/           tokens, app shell, command palette, primitives
  src/components/   the seven screens
  src/routes.tsx    mounted here or by the platform shell
```

Everything except `service.py` and `router.py` is pure logic over in-memory objects, so the rules test without a database.

## Test

```bat
cd Backend
python -m pytest -q
python -m pytest -m gate -q
```

Every test runs offline. `llm.get_llm()` is injectable and a session fixture forces `NullLLM`, so nothing can reach a model.

The 35 release gates encode the module's core contract, and any failure is a P0:

| Gate | Asserts |
|---|---|
| AC-15.1 | Rendered facts with a resolvable source and date: 100% |
| AC-15.4 | One-source facts outside the community tray: 0 |
| AC-15.5 | Model-authored text in a fact block: 0 |
| AC-15.6 | Talking points with a stale grounding claim: 0 |
| AC-15.6b | Ungrounded numbers or proper nouns in a generated suggestion: 0 |
| AC-15.6d | Talking-point questions that are not a reported claim: 0 |
| AC-15.7 | `company_stated` claims styled as confirmed: 0 |
| AC-15.8 | robots.txt, rate limit, quota, login walls, excerpt cap, personal data, takedown |
| AC-15.9 | Extracted facts that reach a student without surviving validation: 0 |

## The two AI jobs

Only two things here use a model, and both are tightly constrained.

**Talking points** are the one generated block. The question is a claim copied from the corpus and renders with its own provenance ("asked in 7 reports"). The model writes only the framing. Grounding claim ids are constrained to a JSON-Schema `enum` of the ids offered, so a hallucinated id can't be returned, and five deterministic screens drop any suggestion containing a number or proper noun that no grounding claim supports. Run with `python -m backend_M15_Company_Guider.jobs.talking_points --all` (add `--dry-run` to preview).

**Official extraction** pulls values such as `{min_percentage: 60}` from a careers page in two stages: a deterministic check that every number appears on the page, then an entailment call that must quote an exact span, which we verify is really there. Run with `python -m backend_M15_Company_Guider.jobs.official --plan` or `--all`, after setting `M15_CONTACT_URL`.

Neither needs a key to run the app. Without one, the generated block is omitted and the page says which feature is missing. Copy [`required_keys.txt`](required_keys.txt) to `keys.txt` to switch them on.

## What M15 hands to other modules

M15 feeds four modules but never calls them. It assembles the config and hands it over. Every response names `target_module` and `target_available`, and when the target is down the config is still returned with a sentence saying which module would have run it.

| Endpoint | Hands to | Carries |
|---|---|---|
| `POST /v1/companies/{id}/prep-plan` | M16 | Rounds, gap-ranked topics, weakest topics, days |
| `POST /v1/companies/{id}/mock` | M06 | The reported round format for this drive |
| `POST /v1/companies/{id}/drill` | M05 | Topic-matched practice targets |
| `GET /v1/companies/{id}/questions?ranked_for=` | M05 | Reported questions in ranked order |

To load a placement-cell export, use `python -m backend_M15_Company_Guider.jobs.archive --dry-run cell.csv` and then `--load`. Columns are `company, drive_date, campus, rounds, eligibility, package_lpa, questions`, with `rounds` and `questions` separated by `|`. Unknown companies are skipped and named, never created.

## The rules this module keeps

1. The user is never confused about what is happening. Every wait has a name, never a bare spinner.
2. A missing input is never a low score. No camera, mic or upstream module narrows the scope, never the score. We say "not measured", never 0.
3. Every number traces to something the student said or did. Without evidence, show qualitative feedback instead.
4. Official company material is authoritative about what the company says, not whether it is true. It renders as "Company says" beside what students report, and can never be marked confirmed.

If a behaviour isn't in the spec, change the spec first.
