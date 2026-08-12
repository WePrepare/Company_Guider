# `Frontend/`

Vite + React 19 + TypeScript, Tailwind v4, TanStack Query, organised as **npm
workspaces**. Stack decisions are in `AI_Interviewer_Master_Plan.md` §20.

```bash
npm install                                   # ONE install for every workspace
npm run dev                                   # the shell, :5173
npm run dev --workspace @ai/m15-company-guider  # M15 alone, :5215
npm run build                                 # builds every workspace
npx tsc --noEmit -p tsconfig.base.json
```

## Layout

```
core/                          @ai/core — shared by every module
  src/components/Provenance.tsx   the trust contract; read this first
  src/components/Shell.tsx        layout, loading, error, placeholder states
  src/lib/                        api client, formatting, module registry
  src/styles.css                  design tokens
shell/                         the student's app on :5173
frontend_M15_Company_Guider/   one app per module, runs alone on :5215
```

Dev servers proxy `/v1` and `/health` to the backend, so the browser sees one
origin and there is no CORS to think about. Ports come from `PORTS.txt`.

## Two ways to run, one set of components

The shell mounts every built module — that is what a student uses, and they
should never hop between ports to get from the company guider to a mock
interview. Each module *also* runs alone on its reserved port for focused
development.

Both import the same `src/` and the same `@ai/core`. A module's standalone
entrypoint (`src/standalone.tsx`) only supplies the providers the shell would
otherwise own, so debugging in isolation exercises the real code.

## Why shared code lives in `core/`

If each module owned a copy of `Provenance.tsx`, the copies would drift, and
"every fact shows its source" would quietly stop being true in whichever module
fell behind. One definition, imported everywhere.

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

Three constraints they encode:

- **State is conveyed by text and structure, never colour alone.** The community
  tray is a real `<section>` with a real heading so it lands in the document
  outline for screen readers.
- **Counts, never percentages.** At n = 11 a percentage invents precision, and
  students read "70%" as a property of the company rather than of our sample.
- **Never a bare spinner.** `Spinner` takes a required label saying what is
  happening.

## Adding a module frontend

Copy M15's `package.json`, `vite.config.ts`, `tsconfig.json` and `index.html`,
change the name and the port (see `PORTS.txt`), then add its routes to
`shell/src/App.tsx`. The `frontend_*` workspace glob picks it up with no config
change.
