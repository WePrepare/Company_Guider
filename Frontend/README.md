# `Frontend/`

Vite + React 19 + TypeScript, Tailwind v4, TanStack Query, organised as **npm
workspaces**. Stack decisions are in `AI_Interviewer_Master_Plan.md` §20.

```bash
npm install                                     # ONE install for every workspace
npm run dev                                     # M15 alone, :5215
npm run build                                   # builds every workspace
npm test                                        # typecheck + the contrast contract
npm run test:smoke                              # needs the dev server + API running
```

## Layout

```
frontend_M15_Company_Guider/   this repo's module. Runs alone on :5215.
tests/                         contrast.mjs (no deps), smoke.py (Playwright)
tsconfig.base.json             one compiler config, extended by each workspace
package.json                   the workspace root; the `frontend_*` glob lives here
```

One workspace, and it is worth saying so explicitly, because this file used to
document a `core/` and a `shell/` workspace **that have never existed on disk**.
Anyone who read it, ran `npm run dev` and expected a shell on :5173 got M15 on
:5215 instead, and anyone who went looking for
`core/src/components/Provenance.tsx` found nothing.

## Where the other pieces actually live

Three repositories, not three folders.

| | Repo | How this one gets it |
|---|---|---|
| **`@ai/core`** | `MNEMOS-PREP/Platform_Core` | npm git dependency, pinned by tag: `github:MNEMOS-PREP/Platform_Core#v0.7.0` |
| **the shell** | `Platform_Shell`, checked out beside this repo | it imports us; we never import it |
| **other modules** | one repo each (`Evaluation_Engine`, `Question_Intelligence`, …) | we never import them either — see §6.10 handoffs |

### The gotcha worth knowing before it bites

**`@ai/core` resolves two different ways depending on who is building.**

This repo installs it from a **git tag**, so what you get is whatever
`package-lock.json` pins — currently `v0.7.0` / `6b0a314`.

`Platform_Shell` does not install it at all. Its `vite.config.ts` and
`tsconfig.json` **alias `@ai/core` to `../Platform_Core/src/index.ts`** — your
local working copy, deliberately, so that a fix in core is live in the shell on
the next save with no publish or reinstall in between.

Both are reasonable and they can disagree. If a component behaves one way on
:5215 and another way on :5173, that is the first thing to check: the standalone
app is running the pinned tag and the shell is running your uncommitted edits.

Bump the pin in `package.json` **and** `package-lock.json` in the same commit.
That has been got wrong twice, and a lockfile that resolves a different commit
from the one package.json names is a bug nothing reports.

## Two ways to run, one set of components

The shell mounts every built module — that is what a student uses, and they
should never hop between ports to get from the company guider to a mock
interview. Each module *also* runs alone on its reserved port for focused
development. Dev servers proxy `/v1` and `/health` to the backend, so the
browser sees one origin and there is no CORS to think about. Ports come from
`PORTS.txt`.

Both mount the same `src/routes.tsx`, so what you fix in isolation is what
students get. The shell reaches it through **`src/index.ts`** — this module's
public surface, and the reason that file is curated rather than a barrel export.
Anything not exported there is private to this module.

`src/standalone.tsx` only supplies the providers the shell would otherwise own.
It also owns the routes that belong to *other* modules (`/mock`, `/practice`,
`/plan`), because inside the shell those modules own those paths and a module
claiming a sibling's route is how a shell breaks.

Running inside the shell changes exactly one thing: `AppShell` detects a host
via `HostShellContext` and **publishes** its rail contents instead of drawing
them, so the product has one rail rather than two. See `src/ui/embed.ts`.

## Why shared code lives in `@ai/core`

If each module owned a copy of `Provenance.tsx`, the copies would drift, and
"every fact shows its source" would quietly stop being true in whichever module
fell behind — while that module's own tests kept passing. One definition,
imported everywhere, versioned by tag.

Before building any screen that shows a fact, use these rather than inventing a
new treatment:

| Component | Use for |
|---|---|
| `SourceChip` | Any fact. Opens the full source list with dates. |
| `VerificationBadge` | Confirmed / community-reported / reports-disagree |
| `CommunityTray` | Single-source facts. **Never render these inline.** |
| `ContestedFact` | Two versions side by side with counts |
| `StaleBadge` | Old data — shown with its age, never silently |
| `CompanySaysVsStudentsReport` | Official claims beside lived experience |
| `MasteryBar` | Mastery. **Cannot render a number for a state that has none.** |
| `Icon` | Every glyph. There is no emoji in this platform. |

Three constraints they encode:

- **State is conveyed by text and structure, never colour alone.** The community
  tray is a real `<section>` with a real heading so it lands in the document
  outline for screen readers.
- **Counts, never percentages.** At n = 11 a percentage invents precision, and
  students read "70%" as a property of the company rather than of our sample.
- **Never a bare spinner.** `Spinner` takes a required label saying what is
  happening.

Core owns the **design tokens too**, including dark mode — the verification
palette, mastery, and the categorical / sequential / session-state /
agreement families that ten of the nineteen §8 specs need. A module overrides
what it genuinely re-skins (`src/ui/theme.css` does: type scale, surfaces, the
rail, depth) and inherits the rest. **Do not define dark mode in a module**;
that is how a palette comes to mean two things in two repos.

Core does **not** own chrome. `Layout` was removed in 0.7.0 — a module owns its
own frame, because M15's carries the current company and its sections, which is
real navigation that no shared header can know about.

## Tests

`tests/contrast.mjs` recomputes every colour pair that matters, in both themes,
from the tokens that actually ship — core is read out of `node_modules` because
that is what the browser gets. It exists because every accessibility defect in
this codebase was arithmetic that nobody had done: a dark primary button at
2.51:1, `.provenance` at 3.75:1, a stale claim's date at 2.20:1. Zero
dependencies, so it cannot be skipped for want of an install.

`tests/smoke.py` sweeps every route for a rendered heading, console errors,
duplicate DOM ids, stray emoji, loaded fonts, reachable phone navigation and a
working focus trap. Every assertion in it maps to a bug that really shipped.

## Adding a module frontend

Copy M15's `package.json`, `vite.config.ts`, `tsconfig.json` and `index.html`,
change the name and the port (`PORTS.txt`: web is `5200 + module number`, API is
`8100 + module number`). The `frontend_*` glob in the root `package.json` picks
the workspace up with no config change.

Do **not** add a `paths` mapping for `@ai/core`. M15's tsconfig used to carry
one pointing at a directory that did not exist, and it "worked" only because
TypeScript falls back to normal resolution when a mapped path misses — right up
until the day somebody creates that directory. Let `moduleResolution: "bundler"`
find the installed package.

To mount it in the shell, add the module to `MODULE_SRC` in
`Platform_Shell/vite.config.ts`, to `paths` in its `tsconfig.json`, and its
routes to `src/App.tsx`. The shell aliases module **source**, so there is
nothing to publish.
