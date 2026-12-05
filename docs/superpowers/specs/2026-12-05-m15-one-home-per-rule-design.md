# M15: one home per rule

Date: 2026-12-05. Branch: `revert/to-3-nov` (local).

## Intent
PRs #3 to #9 were reverted so we can rebuild that work our way. The aim is better
code underneath: each rule written once, with its gaps closed and a test.

## Goals, non-goals, anti-goals
- Goals: one definition each for role scoping, launcher process identity, allowed
  CORS origins and CI token access.
- Non-goals: no change to the look of company pages, no splitting of `service.py`.
- Anti-goals: regenerating one role's talking points must never delete company-wide
  or other roles' points. The News run must keep working.

## Constraints
Local branch only, nothing pushed. Existing tests keep passing. Launcher scripts
stay ASCII and run on Windows PowerShell 5.1.

## Approaches
- A. Same fixes, gaps closed: quickest, but the repeated logic stays.
- **B. One home per rule (chosen):** closes the gaps and removes the repetition.
- C. B plus splitting `service.py`: large diff, likely to clash with later pushes.

## Design
1. **Role scoping.** One helper in `service.py` says which rows a role view reads:
   that role's plus company-wide ones, never another role's. Claims and talking
   points read through it. With no role selected, everything is read, as now.
   Regeneration deletes only the exact role's points. Experience reports stay per role.
2. **Launcher.** `scripts/process.ps1` holds the one process check, loaded by
   `launch.ps1` and `control.ps1`. A recorded PID counts only if its command line
   runs a `pane.ps1` with the same service id and the same `.run` directory.
   (Corrected while planning: tabs opened by sibling modules run the sibling's
   `pane.ps1` and report into this `.run` directory, so requiring this repo's copy
   would clear their PID files as stale. The review found that the control tab
   does not close sibling tabs, before or after this change.)
3. **CORS.** One module, `cors.py`, defines allowed origins: `localhost`,
   `127.0.0.1` and `[::1]` on any port. `M15_CORS_ORIGINS` (comma-separated, exact
   origins) can add more. `*` is ignored.
4. **CI token.** `news.yml` passes `WEPREPARE_READ_TOKEN` to git through environment
   variables on the install step only, not the global git config. The checkout keeps
   no credentials. The publish step uses the run's own token.
5. **Restored as they were.** The `WePrepare` name in the files #7 changed, and the
   port entries from #3, #6 and #8.

## Tests
Bring back Ansh's two test files (#5 and #9). Add: another role's rows stay hidden;
regeneration keeps company-wide points; `[::1]`, extra origins and `*`; the process
check against this service, another service and an unrelated process.

## Calls made by the builder (check these)
- `GET /v1/companies/{id}/claims?variant=` will also return company-wide claims,
  so it matches the page. Ansh's fix did not change it.
- Restored tests keep Ansh's authorship in the commit message.
- Helper and test names are left to the builder.

## Limit
The install step still runs dependency build code while the token is available.
Keeping the token read-only is what bounds that.
