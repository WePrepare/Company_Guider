# M15 — Company Guider (frontend)

**Spec:** [`plan_in_depth/M15_Company_Guider.md`](../../../../plan_in_depth/M15_Company_Guider.md)

| | |
|---|---|
| Master plan | §41 |
| Phase | 3 |
| Owner | E3 |
| Depends on | M2, M4 |
| Feeds | M2, M5, M6, M10, M16 |

## Screens

| Route | Component | Spec |
|---|---|---|
| `/companies` | `CompanySearchPage` | §8 — search with alias resolution |
| `/companies/:id` | `CompanyPageView` | §2.3 — the living company page |
| `/companies/:id/submit` | `SubmissionFormPage` | §2.4 — the moat, ≤ 3 minutes |

## The page order is deliberate

**START HERE is above everything else**, because at 11 p.m. three days before a
drive that is the only section that matters. A comprehensive report that takes
twenty minutes to read has failed. Everything below it is for the student who
has a week.

Then, in order: the process, what they ask, student experiences, "Company says"
vs "Students report", talking points, company facts, your preparation.

## Rules this UI must not break

- **Single-source facts go in the `CommunityTray`, never inline.** One rumour
  must never look like an established fact.
- **Topic frequencies are raw counts.** `TopicFrequencyBars` renders
  "recursion — 24 reports", never "recursion — 70%".
- **Narratives render verbatim.** `ExperienceCard` shows the student's own
  words. Do not summarise them; that is the value claim extraction destroys.
- **Helpfulness orders cards and nothing else.** It must never influence what
  is shown as confirmed — a report can be helpful *because* it is an outlier
  warning that the process changed.
- **When preparation cannot be computed, say so.** The block explains that it
  needs M4 and three reports, rather than showing a number we cannot defend.

## Data

Talks to the M15 backend via `api.ts` (TanStack Query). Types in `types.ts`
mirror `backend/modules/M15_Company_Guider/models.py`; the backend's
`/openapi.json` is the arbiter if they drift.
