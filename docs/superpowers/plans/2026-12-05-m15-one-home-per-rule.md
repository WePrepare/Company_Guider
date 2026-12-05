# M15 One Home Per Rule Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild the work of PRs #3 to #9 with each rule written once and tested.

**Architecture:** Restore the rename and port records by reverting their reverts. Then give role scoping, CORS, launcher identity and CI token access one definition each.

**Tech Stack:** Python 3.12, FastAPI, SQLModel, pytest, Windows PowerShell 5.1, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-05-m15-one-home-per-rule-design.md`

## Global Constraints
- Branch `revert/to-3-nov`, local only. No push.
- No change to the look of company pages. No splitting of `service.py`.
- Launcher scripts stay ASCII and run on Windows PowerShell 5.1.
- Never install anything from `github.com/MNEMOS-PREP`.
- Tests run from `Backend/` with `PYTHONPATH=.` in a scratch environment.
- Commits end with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`. Restored tests also credit `Co-Authored-By: Ansh Bajpai (AB05) <166643921+AnshBajpai05@users.noreply.github.com>`.

## Review Focus
- Regenerating one role's points: company-wide and other roles' points survive (Task 2).
- A role id with no rows of its own: only company-wide rows come back (Task 2).
- A tab opened by a sibling module's `pane.ps1`: still recognised and closable (Task 4).
- Service ids where one prefixes another (`m15` and `m15-api`): no false match (Task 4).
- `M15_CORS_ORIGINS` with spaces, trailing slash, `*` or `null`: cleaned or ignored (Task 3).

Unchanged on purpose: regenerating with no role selected still replaces all of a company's points.

---

### Task 1: Restore the rename and port records

**Files:** the files changed by commits `e436035`, `79f361b`, `bf159ad`, `6ac7f31`.

- [ ] Run `git revert --no-edit e436035 79f361b bf159ad 6ac7f31`, adding the trailer to each commit.
- [ ] Verify: `git diff origin/main -- PORTS.txt module.json dependencies.txt README.md Backend/pyproject.toml Backend/requirements.txt Frontend .github` prints nothing.

### Task 2: Role scoping

**Files:**
- Modify: `Backend/backend_M15_Company_Guider/service.py` (`_claims_for`, `get_company_page`, `claims_for_company`)
- Test: `Backend/backend_M15_Company_Guider/tests/test_variants_ratings_preparation.py` (from `origin/main`), `tests/test_role_scope.py` (new)

**Interfaces:** Produces `_role_scope(statement, column, variant_id: uuid.UUID | None)`, returning the statement unchanged for `None`, otherwise filtered to `column == variant_id OR column IS NULL`.

- [ ] Restore Ansh's test file with `git checkout origin/main -- <path>`.
- [ ] Add to `test_role_scope.py`, with a company holding a company-wide row and rows for roles A and B:
  - `test_claims_list_for_a_role_includes_company_wide`: `claims_for_company(variant_id=A)` texts equal {company, A}.
  - `test_a_role_with_no_rows_reads_only_company_wide`: result equals {company}.
  - `test_page_talking_points_for_a_role`: page points equal {company, A}.
  - `test_regenerating_a_role_keeps_other_points`: with a stubbed model returning a valid proposal, after `regenerate_talking_points(variant_id=A)` the company-wide and B points still exist and A's old point is gone.
- [ ] Run pytest on both files. Expected: scoping tests FAIL.
- [ ] Implement `_role_scope` and use it in the three readers. Leave `_submissions_for` and the regeneration delete exact.
- [ ] Run the full suite. Expected: all pass.
- [ ] Commit `M15: one rule for what a role view reads`.

### Task 3: CORS

**Files:**
- Create: `Backend/backend_M15_Company_Guider/cors.py`
- Modify: `Backend/backend_M15_Company_Guider/app.py`
- Test: `tests/test_clearance_cors.py` (from `origin/main`), `tests/test_cors.py` (new)

**Interfaces:** Produces `LOOPBACK_ORIGIN_REGEX = r"https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?"` and `cors_options(env: Mapping[str, str] | None = None) -> dict` with keys `allow_origin_regex: str` and `allow_origins: list[str]`.

- [ ] Restore Ansh's test file.
- [ ] Add tests:
  - `test_ipv6_loopback_is_granted`: preflight from `http://[::1]:5173` echoes that origin.
  - `test_extra_origins_are_cleaned`: `cors_options({"M15_CORS_ORIGINS": " https://a.example/ , *, null,"})["allow_origins"] == ["https://a.example"]`.
  - `test_no_setting_means_no_extra_origins`: `cors_options({})["allow_origins"] == []`.
- [ ] Run. Expected: FAIL.
- [ ] Implement `cors.py`; `app.py` passes `**cors_options()` to `CORSMiddleware`, other options unchanged.
- [ ] Run the full suite. Expected: all pass.
- [ ] Commit `M15: CORS origins defined in one place`.

### Task 4: Launcher process identity

**Files:**
- Create: `scripts/process.ps1`, `scripts/test_process.ps1`
- Modify: `scripts/launch.ps1`, `scripts/control.ps1`

**Interfaces:** Produces `Test-PaneCommandLine -CommandLine <string> -Id <string> -RunDir <string>` returning bool, and `Test-PaneAlive -ProcessId <int> -Id <string> -RunDir <string>` returning bool. Both scripts dot-source `process.ps1` and drop their own `Test-ProcessAlive`.

- [ ] Write `test_process.ps1`, exiting 1 on any failure. True: own pane; a sibling repo's `pane.ps1` with the same id and run dir; quoted run dir containing spaces. False: another id; id `m15` against `-Id m15-api`; another run dir; an unrelated command line mentioning `pane.ps1` without those arguments; empty command line; `Test-PaneAlive` for PID 0 and for the test's own PID.
- [ ] Run `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/test_process.ps1`. Expected: FAIL.
- [ ] Implement `process.ps1` (case-insensitive, regex-escaped values, command line from `Get-CimInstance Win32_Process`) and replace every call, including `Clear-StalePid` (id is the file's base name).
- [ ] Run the test again. Expected: exit 0. Parse all three scripts with `[System.Management.Automation.Language.Parser]::ParseFile`: no errors.
- [ ] Commit `Launcher: one check for whether a pane is ours`.

### Task 5: CI token

**Files:**
- Modify: `.github/workflows/news.yml`
- Test: `Backend/backend_M15_Company_Guider/tests/test_news_workflow.py` (new)

- [ ] Add tests on the workflow text: `secrets.WEPREPARE_READ_TOKEN` occurs once; it sits in the `Install the backend` step; `git config --global` is absent; `persist-credentials: false` is present.
- [ ] Run. Expected: FAIL.
- [ ] Remove the separate token step. The install step takes `READ_TOKEN` from the secret, fails with the existing `::error::` message if empty, exports `GIT_CONFIG_COUNT=3` with `GIT_CONFIG_KEY_n`/`VALUE_n` for the same three `insteadOf` rewrites, then runs `pip install -e Backend`.
- [ ] Run tests, and run that export block locally with `READ_TOKEN=dummy`: `git ls-remote --get-url https://github.com/o/r` shows the rewritten URL.
- [ ] Commit `CI: the read token reaches only the install step`.

### Task 6: Verify

- [ ] Full pytest suite, `ruff check` on changed Python files, launcher test, `git status` clean, nothing pushed.
