# M15 — Company Guider

Part of the [AI Interviewer](https://github.com/MNEMOS-PREP) platform. **This
repo holds one module.** It clones, installs and runs on its own — you do not
need the other eighteen to work on it.

Built on one rule: **if we cannot show you where a fact came from, we do not
show you the fact.**

Three days before a drive a student wants to know what the company actually
asks, how many rounds, what the cutoff is, and whether they are ready. Today
that comes from a WhatsApp forward and a senior who half-remembers. This is the
reliable version.

---

## Run it

```bat
start_company.bat     this module only     API :8115 · web :5215
start_all.bat         everything           + any sibling module repo on disk
```

Both open **one** Windows Terminal window, one tab per service, and the **last
tab is the control tab**: it names what it is waiting for while each service
comes up, then asks. **Y** closes exactly what was opened, **N** leaves it
running. `start.bat` still works — it dispatches (`start.bat`, `start.bat
company`, `start.bat check`).

Shutdown is **by PID, never by window title**: on Windows 11 a console
window's title belongs to the terminal host, so a title-matched `taskkill`
takes down the whole terminal. Each tab reports its own PID to `.run\`, and
the control tab kills those trees.

Adding a service is [one line in `scripts/services.txt`](scripts/services.txt);
nothing else changes.

First time, or any time pages look empty:

```bat
cd Backend
.venv\Scripts\python seed.py
```

Then open **http://localhost:5215**.

| | |
|---|---|
| Web | http://localhost:5215 |
| API | http://127.0.0.1:8115 |
| API docs | http://127.0.0.1:8115/docs |
| Upstream health | http://127.0.0.1:8115/v1/deps |

Ports come from [`PORTS.txt`](PORTS.txt) — every module has a reserved pair.

### From scratch

```bat
cd Backend
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python seed.py

cd ..\Frontend
npm install
```

---

## Missing modules degrade, they don't break

M15 can use **M04** (skill graph) and **M02** (JD parser). Neither is required.
When one is down, the page still renders — the feature that needed it is
switched off and the page **says which module it needed**:

```
⚠ One part of this page is unavailable
  Your preparation — needs M04 Skill Graph & MNEMOS Memory, which isn't running.
```

That's Rule 2 applied to services rather than to students: **a missing
dependency narrows the SCOPE of what we show, never the quality, and never
silently.** An empty box teaches a student the product is broken; a sentence
teaches them one piece is unavailable and the rest is trustworthy.

Declared in [`module.json`](module.json), explained in
[`dependencies.txt`](dependencies.txt), probed at request time. Check any time:

```bash
curl http://127.0.0.1:8115/v1/deps
```

Point at a running instance without editing anything:

```bat
set M04_BASE_URL=http://127.0.0.1:8104
```

---

## Shared code is a dependency, not a copy

```
@ai/core   github:MNEMOS-PREP/Platform_Core#v0.1.0
ai-core    git+https://github.com/MNEMOS-PREP/Platform_Core@v0.1.0#subdirectory=python
```

[Platform_Core](https://github.com/MNEMOS-PREP/Platform_Core) (public) holds the
provenance components, the dependency machinery, DB wiring and the module
registry. **Pinned by tag on purpose** — this module keeps working on v0.1.0
until you deliberately bump it, run the tests, and commit the bump. Nineteen
repos on different versions is fine; they move on *your* schedule, not on
someone else's merge.

The provenance components in particular are a platform contract, not module
code. Nineteen copies would drift, and "every fact shows its source" would
quietly stop being true in whichever repo fell behind.

---

## Layout

```
plan_in_depth/M15_Company_Guider.md   the spec — source of truth
module.json                           dependencies, machine-readable
dependencies.txt                      dependencies, for humans

Backend/backend_M15_Company_Guider/
  app.py          runs this module on :8115
  router.py       §7 API surface
  models.py       §5 data contracts
  trust.py        §6.2 source × block trust, §6.3 TTLs
  verification.py §6.4 promotion rule
  ranking.py      §6.9 likely-question ranking, weighted by your gaps
  submissions.py  §6.7 the submission pipeline
  assembly.py     §6.5/§6.6 page assembly, talking points
  talking_points.py §6.6 generation: selection, schema, the five screens
  ingest/         §6.8 robots, fetcher, extraction, the two-stage validator
  llm.py          the ONLY route to a model; provider, tiers, telemetry
  keys.py         credential loading and multi-key load splitting
  schema.py       additive schema repair on startup
  archive.py      §6.x placement-cell archive rules (FR-15.15), pure
  jobs/           offline runners — nothing here is on a request path
                  curate.py loads the hand-curated source table
                  archive.py imports a placement-cell export
  service.py      orchestration over the database
  tests/          254 tests, 35 of them release gates

Frontend/frontend_M15_Company_Guider/
  src/ui/         the design layer: tokens, app shell, ⌘K, primitives
  src/components/ the seven screens
  src/routes.tsx  mounted here, or by the platform shell
```

`ui/` is module-local on purpose. The **provenance** components come from
`@ai/core` because what a sourced fact looks like is a platform contract and a
nineteenth copy is how it drifts. Layout and chrome are not a contract, so the
design can move without a version bump in another repo.

Everything except `service.py` and `router.py` is pure logic over in-memory
objects, so the rules test without a database.

---

## Checks

```bat
cd Backend
.venv\Scripts\python -m pytest -q          :: 254 tests
.venv\Scripts\python -m pytest -m gate -q  :: 35 release gates
.venv\Scripts\python -m ruff check .

cd ..\Frontend
npm run build
npx tsc --noEmit -p tsconfig.base.json
```

Every test runs **offline**. `llm.get_llm()` is injectable and a session fixture
forces `NullLLM`, so nothing here can reach a model — a suite that needed a key
would be a suite nobody else can run.

The gates encode the module's core contract. Any failure is a P0:

| Gate | Asserts |
|---|---|
| AC-15.5 | No model-authored text in a fact block — **0** |
| AC-15.6 | Talking points with a stale grounding claim — **0** |
| AC-15.7 | `company_stated` claims styled as confirmed — **0** |
| AC-15.4 | One-source facts outside the community tray — **0** |
| AC-15.1 | Rendered facts with a resolvable source + date — **100%** |
| AC-15.6b | Ungrounded numbers or proper nouns in a generated suggestion — **0** |
| AC-15.6d | Talking-point questions that are not a reported claim — **0** |
| AC-15.8 | robots.txt · rate limit · quota · login walls · excerpt cap · personal data · takedown |
| AC-15.9 | Extracted facts that reach a student without surviving validation — **0** |

---

## The two AI jobs

Only two things in this module use a model, and the interesting part of both is
what stops them:

**Talking points** (§6.6) — the one generated block. The *question* is a claim
copied from the corpus, so it renders with its own provenance ("asked in 7
reports"); the model writes only the framing. Grounding claim ids are
constrained to a JSON-Schema `enum` of the exact ids offered, so a hallucinated
id cannot be returned — and behind that, five deterministic screens drop any
suggestion containing a number or proper noun that no grounding claim supports.

```bat
.venv\Scripts\python -m backend_M15_Company_Guider.jobs.talking_points --all
.venv\Scripts\python -m backend_M15_Company_Guider.jobs.talking_points --all --dry-run
```

**Official extraction** (§6.8) — pulling `{min_percentage: 60}` out of a
careers page. Two stages, cheap first: a deterministic check that every number
actually appears on the page (so an invented one never reaches a model), then
an entailment call that must quote an exact span, which we verify is really
there. We do not trust the validator; we make it point, then check.

```bat
set M15_CONTACT_URL=https://your-college.edu/ai-interviewer/contact
.venv\Scripts\python -m backend_M15_Company_Guider.jobs.official --plan
.venv\Scripts\python -m backend_M15_Company_Guider.jobs.official --all
```

Neither needs a key to run the app. With none configured the page renders, the
generated block is omitted, and it says which feature is missing and why — the
same rule a missing upstream module follows. Copy
[`required_keys.txt`](required_keys.txt) to `keys.txt` to switch them on.

---

## What M15 hands to other modules

M15 has no `depends_on` it cannot live without, but it **feeds** four modules.
It never calls them — it assembles the config and hands it over, so a missing
module narrows what a student can do next without breaking this page.

| Endpoint | Hands to | Carries |
|---|---|---|
| `POST /v1/companies/{id}/prep-plan` `{days}` | **M16** | rounds, gap-ranked topics, weakest topics, days |
| `POST /v1/companies/{id}/mock` | **M06** | the reported round format for this drive |
| `POST /v1/companies/{id}/drill` | **M05** | topic-matched practice targets |
| `GET /v1/companies/{id}/questions?ranked_for=` | **M05** | reported questions in §6.9's order |

Every response names `target_module` and `target_available`. When the target
is down the config is still returned with a sentence saying which module would
have run it — the alternative was a button that looked live and did nothing.

Loading a placement-cell export (FR-15.15, the cold-start answer for the
process half of the page):

```bat
.venv\Scripts\python -m backend_M15_Company_Guider.jobs.archive --dry-run cell_2026.csv
.venv\Scripts\python -m backend_M15_Company_Guider.jobs.archive --load    cell_2026.csv
```

Columns: `company, drive_date, campus, rounds, eligibility, package_lpa,
questions` — `rounds` and `questions` are `|`-separated. Unknown companies are
**skipped and named, never created**: company identity is §3.2.2's one
expensive mistake, and one drive is one source however many lines it occupies.

---

## The rules this module keeps

1. **The user is never confused about what is happening.** Every wait has a
   name. Never a bare spinner.
2. **A missing input is never a low score.** No camera, no mic, no upstream
   module — that narrows the *scope*, never the *score*. We say "not
   measured", never `0`.
3. **Every number traces to something the student said or did.** If you cannot
   show the evidence, show qualitative feedback instead.
4. **Official company material is authoritative about what the company *says*,
   not about whether it is true.** It renders as "Company says", beside what
   students report, and can never be marked confirmed.

If a behaviour is not in the spec, change the spec first.
