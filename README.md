# AI Interviewer

Placement preparation built on one rule: **if we cannot show you where a fact
came from, we do not show you the fact.**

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
window; answer **Y** to close everything it opened, **N** to leave it running.

```bat
start.bat m15      :: run M15 alone (API :8115, web :5215)
start.bat check    :: verify prerequisites, launch nothing
```

First time, or any time pages look empty:

```bat
cd Backend
.venv\Scripts\python seed.py
```

Then open **http://localhost:5173**.

| | |
|---|---|
| Web app | http://localhost:5173 |
| API | http://127.0.0.1:8000 |
| API docs | http://127.0.0.1:8000/docs |
| What's built | http://127.0.0.1:8000/v1/modules |

Ports are allocated in [`PORTS.txt`](PORTS.txt) — take one from there rather
than picking your own.

---

## Layout

One folder per module in each tree, with the **same name everywhere**:

```
plan_in_depth/M15_Company_Guider.md        the spec — source of truth
sys_design/M15_Company_Guider/             design docs
Backend/backend_M15_Company_Guider/        the API
Frontend/frontend_M15_Company_Guider/      the UI
```

```
Backend/
  core/                        shared: settings, db session, module registry
  gateway/                     mounts all 19 module routers on :8000
  backend_MNN_*/               one package per module
    app.py                       runs this module alone on its reserved port
    router.py models.py service.py tests/
  seed.py  pyproject.toml

Frontend/                      npm workspaces — ONE install for everything
  core/                        shared UI, incl. the provenance components
  shell/                       the student's app on :5173, mounts every module
  frontend_MNN_*/              one app per module, runs alone on its port
```

**Each module runs two ways and behaves identically either way.** Alone on its
reserved port while you work on it, or mounted into the gateway and shell that
students use. The standalone entrypoints only add the providers the
gateway/shell would otherwise own — there is no separate build.

Shared code lives in `Backend/core` and `Frontend/core` so nineteen copies of
it cannot drift apart. That matters most for the provenance components: if each
module owned a copy of "how a sourced fact looks", the guarantee would quietly
die.

---

## Status

**M15 Company Guider is built end to end.** Everything else is specified, has a
package and a route, and reports honestly that it is not implemented yet.

| | |
|---|---|
| Backend tests | 91 passing, 13 of them release gates |
| Frontend | 2 apps building, typechecked |
| Modules mounted | 19 |
| Modules implemented | 1 (M15) |

```bat
cd Backend
.venv\Scripts\python -m pytest -q          :: all tests
.venv\Scripts\python -m pytest -m gate -q  :: release-blocking gates only
.venv\Scripts\python -m ruff check .

cd ..\Frontend
npm run build
npx tsc --noEmit -p tsconfig.base.json
```

---

## The three rules

Every module obeys these. They are in `plan_in_depth/README.md` and they are
not negotiable.

1. **The user is never confused about what is happening.** Every wait has a
   name and an honest estimate. Never a bare spinner.
2. **A missing input is never a low score.** No camera, no mic, no GitHub —
   that narrows the *scope* of what we measure, never the *score*. The report
   says "not measured", never `0`.
3. **Every number the user sees traces to something they said or did.** If you
   cannot show the evidence, show qualitative feedback instead.

M15 adds a fourth that the rest of the platform inherits: **official company
material is authoritative about what the company *says*, not about whether it
is true.** It renders as "Company says", beside what students actually report,
and it can never be marked confirmed.

---

## Adding a module

1. Read its spec in `plan_in_depth/`.
2. Fill in `Backend/backend_<Module>/` — `models.py` (§5), `service.py` (§6),
   `router.py` (§7), `tests/` (§12). The router is already mounted, and
   `app.py` already runs it standalone.
3. Create `Frontend/frontend_<Module>/` by copying M15's `package.json`,
   `vite.config.ts`, `tsconfig.json` and `index.html`, changing the name and
   port. It is picked up by the `frontend_*` workspace glob automatically.
4. Add its routes to `Frontend/shell/src/App.tsx`.
5. Flip `implemented=True` in `Backend/core/modules_meta.py` and `live: true`
   in `Frontend/core/src/lib/modules.ts`.

If a behaviour is not in the spec, change the spec first. The plan documents
are the source of truth; the code is their implementation.
