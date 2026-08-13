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
start.bat
```

Opens the API and the web app in their own windows and stays as the control
window; **Y** closes everything it opened, **N** leaves it running.
`start.bat check` verifies prerequisites without launching.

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
  submissions.py  §6.7 the submission pipeline
  assembly.py     §6.5/§6.6 page assembly, talking points
  service.py      orchestration over the database
  tests/          98 tests, 13 of them release gates

Frontend/frontend_M15_Company_Guider/
  src/components/ the three screens
  src/routes.tsx  mounted here, or by the platform shell
```

Everything except `service.py` and `router.py` is pure logic over in-memory
objects, so the rules test without a database.

---

## Checks

```bat
cd Backend
.venv\Scripts\python -m pytest -q          :: 98 tests
.venv\Scripts\python -m pytest -m gate -q  :: 13 release gates
.venv\Scripts\python -m ruff check .

cd ..\Frontend
npm run build
npx tsc --noEmit -p tsconfig.base.json
```

The gates encode the module's core contract. Any failure is a P0:

| Gate | Asserts |
|---|---|
| AC-15.5 | No model-authored text in a fact block — **0** |
| AC-15.6 | Talking points with a stale grounding claim — **0** |
| AC-15.7 | `company_stated` claims styled as confirmed — **0** |
| AC-15.4 | One-source facts outside the community tray — **0** |
| AC-15.1 | Rendered facts with a resolvable source + date — **100%** |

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
