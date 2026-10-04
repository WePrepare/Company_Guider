# Running the AI Interviewer platform on your machine

Follow these steps in order and you will have the same app running locally: the same
screens, the same features, the same code. Allow about 30–40 minutes the first time,
most of it installs.

**What will not be the same is the data.** Every module keeps its data in a local
SQLite file inside its `Backend` folder, and those files are not in git. Your copy
starts with the demo data from step 6 and grows from what you do. Don't ask anyone
for their `.db` files: they hold real resumes and contact details.

---

## 0. Before you start

You need:

| Tool | Version | Check with |
|---|---|---|
| Windows 10 or 11 | — | the start scripts are `.bat` + PowerShell (Mac/Linux: see the end) |
| Git | any recent | `git --version` |
| Python | **3.11** (3.11.8 is what the team uses) | `py -3.11 --version` |
| Node.js | 20 or newer (the team uses 24) | `node --version` |
| Windows Terminal | optional | nicer tabs; everything works without it |

**GitHub access.** Eight of the nine repos are private, under the `MNEMOS-PREP`
organisation. Ask the org owner to invite your GitHub account, then **accept the
invite** (github.com → notifications, or the invite email). If a clone says
`Repository not found`, it is this step. The first clone opens a browser window to
sign in to GitHub; that is Git Credential Manager, and it remembers you after that.

**Use Command Prompt (`cmd`), not PowerShell**, for every command below. They use
`cd /d`, `mklink` and `for %R`, which PowerShell doesn't have.

---

## 1. Which repos to clone

Nine repos. Nothing else is needed today.

| Repo | Folder name on disk | What it is |
|---|---|---|
| `Platform_Core` | `Platform_Core` | shared code every module uses (public) |
| `Platform_Shell` | `Platform_Shell` | the one web app you open at `localhost:5173` |
| `resume-ingestion` | `resume-ingestion` | M01 resume upload, review, library |
| `jd-parser-coverage` | `jd-parser-coverage` | M02 job descriptions |
| `Memory` | `Memory` | M04 skill graph |
| `Question_Intelligence` | `Question_Intelligence` | M05 question bank (backend only) |
| `Mock_Interview_Engine` | `Mock_Interview_Engine` | M06 mock interview |
| `Evaluation_Engine` | `Evaluation_Engine` | M13 answer scoring |
| `Company_Guider` | **`Final_Year_Project`** (+ a link named `Company_Guider`) | M15 companies |

Do **not** clone the other ten module repos (`GitHub_Analyzer`, `Live_Coding`,
`Voice_Engine` and so on). Nothing is built in them yet.

Two things here break silently if you get them wrong:

- **Folder names must match the table exactly.** The shell finds each module by its
  folder name next to it. A renamed folder means a missing module, with no error.
- **M15 needs two names.** The shell looks for `Final_Year_Project`; the start
  scripts look for `Company_Guider`. So clone it as `Final_Year_Project` and add a
  directory link `Company_Guider` pointing at it (step 2 does this).

---

## 2. Clone

Pick one short folder for everything. These steps use `C:\mnemos`; any path works if
you change it everywhere.

```bat
mkdir C:\mnemos
cd /d C:\mnemos

git clone -b main https://github.com/MNEMOS-PREP/Platform_Core.git
git clone -b main https://github.com/MNEMOS-PREP/Platform_Shell.git
git clone -b main https://github.com/MNEMOS-PREP/resume-ingestion.git
git clone -b main https://github.com/MNEMOS-PREP/jd-parser-coverage.git
git clone -b main https://github.com/MNEMOS-PREP/Memory.git
git clone -b main https://github.com/MNEMOS-PREP/Question_Intelligence.git
git clone -b main https://github.com/MNEMOS-PREP/Mock_Interview_Engine.git
git clone -b main https://github.com/MNEMOS-PREP/Evaluation_Engine.git
git clone -b main https://github.com/MNEMOS-PREP/Company_Guider.git Final_Year_Project

mklink /J Company_Guider Final_Year_Project
```

**Keep `-b main` on every line.** Each repo also has a `todo` branch that holds only
the module's plan, and `Mock_Interview_Engine`'s default branch on GitHub *is*
`todo`. Without `-b main` you get a folder with no code in it. (Already cloned without
it? `git -C Mock_Interview_Engine checkout main`.)

`mklink /J` makes a directory junction and doesn't need admin rights. It should
print `Junction created for Company_Guider <<===>> Final_Year_Project`.

---

## 3. Install the backends (Python)

Each module gets its own virtual environment in its `Backend\.venv` folder.
`pip install` also downloads `Platform_Core` from GitHub, so git must be on your PATH.

M01 and M02 keep `pyproject.toml` at the repo root, so they install from there:

```bat
cd /d C:\mnemos\resume-ingestion
py -3.11 -m venv Backend\.venv
Backend\.venv\Scripts\python -m pip install -e ".[dev]"

cd /d C:\mnemos\jd-parser-coverage
py -3.11 -m venv Backend\.venv
Backend\.venv\Scripts\python -m pip install -e ".[dev]"
```

The other five install from inside `Backend`:

```bat
cd /d C:\mnemos\Memory\Backend
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"

cd /d C:\mnemos\Question_Intelligence\Backend
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"

cd /d C:\mnemos\Mock_Interview_Engine\Backend
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"

cd /d C:\mnemos\Evaluation_Engine\Backend
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"

cd /d C:\mnemos\Final_Year_Project\Backend
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
```

If `py` is not recognised, use `python` instead, but first check that
`python --version` says 3.11.

---

## 4. Install the frontends (Node)

```bat
cd /d C:\mnemos\Platform_Shell && npm install
cd /d C:\mnemos\resume-ingestion\Frontend && npm install
cd /d C:\mnemos\jd-parser-coverage\Frontend && npm install
cd /d C:\mnemos\Memory\Frontend && npm install
cd /d C:\mnemos\Mock_Interview_Engine\Frontend && npm install
cd /d C:\mnemos\Evaluation_Engine\Frontend && npm install
cd /d C:\mnemos\Final_Year_Project\Frontend && npm install
```

`Platform_Core` and `Question_Intelligence` need no `npm install`.

---

## 5. Model keys (optional, recommended)

The app runs with no keys at all. With no key, interview answers aren't scored by a
model and resume questions come from templates instead of being written about your
lines. To get the full experience:

1. Get your own free key at <https://console.groq.com/keys>.
2. Create `C:\mnemos\keys.txt` (beside the repos, **not inside any of them**)
   containing one line:

   ```
   GROQ_API_KEYS=paste_your_key_here
   ```

   Several keys separated by commas give more throughput: `GROQ_API_KEYS=key1,key2`.

Use your own key and never paste one into chat or commit it. Every module finds this
one file. When you start the platform it lists which modules found a key, without
ever showing the value.

---

## 6. Load the demo data

```bat
cd /d C:\mnemos\Platform_Shell
.\start.bat seed
```

This loads the demo student for M04, M01, M02 and M15 (the modules that ship
demo data). Run it once; it doesn't launch anything.

---

## 7. Start everything

```bat
cd /d C:\mnemos\Platform_Shell
.\start.bat
```

This starts the seven backends (M04 first, then M05, M13, M01, M02, M15, M06), then
the web app. With Windows Terminal you get one tab per service: **open the last tab,
titled HOME**, and click its link. Without Windows Terminal it runs in the same
window.

Then open **<http://localhost:5173>**.

- **To look around:** on the sign-in page click **"Look around first"**. You're the
  demo student, who already has a resume, interviews and a skill graph.
  Shortcut: <http://localhost:5173/?as=student>
- **To start fresh:** sign in with any email. That makes a new student, stored only
  on your machine.
- **Staff views** (placement officer, admin): <http://localhost:5173/signin?staff>

**Use Microsoft Edge to hear the interviewer.** It reads every question aloud, and
Edge has free neural Indian-English voices built in. Chrome and other browsers
use their own voices, which sound more robotic. The speaker button in the
interview's header turns the voice off.

Other useful commands:

```bat
.\start.bat check     :: what is on disk and what is running; starts nothing
.\start.bat shell     :: only the web app, if the backends are already up
```

Ports used: `5173` (web app), `8101` `8102` `8104` `8105` `8106` `8113` `8115`
(backends). Close anything else using them.

---

## 8. Check you're on the same code

As of **5 Oct 2026**, `main` in each repo is at:

| Repo | Commit |
|---|---|
| Platform_Core | `ae3fcf0` |
| Platform_Shell | `e71758d` |
| resume-ingestion | `51ee1e6` |
| jd-parser-coverage | `2216988` |
| Memory | `93e9e55` |
| Question_Intelligence | `0dc8b35` |
| Mock_Interview_Engine | `854a71a` |
| Evaluation_Engine | `c23a4f1` |
| Company_Guider (`Final_Year_Project`) | the commit that updated this guide (5 Oct), or later |

Check all of them in one go (Command Prompt, from `C:\mnemos`):

```bat
for %R in (Platform_Core Platform_Shell resume-ingestion jd-parser-coverage Memory Question_Intelligence Mock_Interview_Engine Evaluation_Engine Final_Year_Project) do @git -C %R log -1 --format="%R  %h  %cs  %s"
```

Newer commits than these are fine: it just means more work has landed since.

---

## 9. Getting updates later

```bat
cd /d C:\mnemos
for %R in (Platform_Core Platform_Shell resume-ingestion jd-parser-coverage Memory Question_Intelligence Mock_Interview_Engine Evaluation_Engine Final_Year_Project) do @git -C %R pull --ff-only
```

Then re-run steps 3 and 4 for any repo whose `pyproject.toml` or `package-lock.json`
changed. Re-running all of them is safe, just slower. Restart with `.\start.bat`.

---

## 10. If something is wrong

| You see | Cause | Fix |
|---|---|---|
| `Repository not found` on clone | no access yet, or invite not accepted | accept the MNEMOS-PREP invite, then retry |
| `Mock_Interview_Engine` has only `plan_in_depth` | cloned the `todo` branch | `git -C Mock_Interview_Engine checkout main` |
| The web app won't start: *"src/theme.css does not scan these mounted modules"* | a module folder is missing or misnamed | compare your folders with the table in step 1 |
| `[MISSING] M15  no ..\Company_Guider\start_company.bat` | the `Company_Guider` link is missing | `cd /d C:\mnemos && mklink /J Company_Guider Final_Year_Project` |
| `.\start.bat check` shows a module as `[down]` after starting | it failed to start, most often because step 3 wasn't done for it | redo its step 3 lines, then run its own launcher to see the error (table below) |
| `[NO KEY]` lines at start-up | no `keys.txt` | expected without one; see step 5 |
| One section of a page says a service is unavailable | that module's backend is down | `.\start.bat check`, then read that module's tab for the error |
| A blank page, or "Invalid hook call" in the browser console | web app installed incompletely | `cd /d C:\mnemos\Platform_Shell && npm install`, then `.\start.bat shell` |
| Pages load but have nothing on them | demo data not loaded | step 6 |
| Checking a resume or scoring an answer takes 10–20 s | the model is writing questions / scoring | normal with a key |


Each module's own launcher, to run one module alone and see its errors:

| Module | Command |
|---|---|
| M04 | `cd /d C:\mnemos\Memory && .\start_graph.bat` |
| M05 | `cd /d C:\mnemos\Question_Intelligence && .\start_questions.bat` |
| M13 | `cd /d C:\mnemos\Evaluation_Engine && .\start_eval.bat` |
| M01 | `cd /d C:\mnemos\resume-ingestion && .\start_resume.bat` |
| M02 | `cd /d C:\mnemos\jd-parser-coverage && .\start_jd.bat` |
| M15 | `cd /d C:\mnemos\Company_Guider && .\start_company.bat` |
| M06 | `cd /d C:\mnemos\Mock_Interview_Engine && .\start_mock.bat` |

---

## Mac or Linux

The `.bat` start scripts are Windows-only, but everything runs by hand.

1. Clone exactly as in step 2. For the M15 link, use `ln -s Final_Year_Project Company_Guider`.
2. Do steps 3 and 4 with `python3.11 -m venv` and `.venv/bin/python` instead of
   `py -3.11 -m venv` and `.venv\Scripts\python`.
3. Put `keys.txt` beside the repos as in step 5.
4. Load the demo data once:

   ```sh
   for r in Memory resume-ingestion jd-parser-coverage Final_Year_Project; do
     (cd ~/mnemos/$r/Backend && .venv/bin/python seed.py)
   done
   ```

5. Start each backend in its own terminal, from its `Backend` folder. M04 goes first.

   ```sh
   cd ~/mnemos/Memory/Backend                && .venv/bin/python -m uvicorn backend_M04_Skill_Graph_Memory.app:app --port 8104
   cd ~/mnemos/Question_Intelligence/Backend && .venv/bin/python -m uvicorn backend_M05_Question_Intelligence.app:app --port 8105
   cd ~/mnemos/Evaluation_Engine/Backend     && .venv/bin/python -m uvicorn backend_M13_Evaluation_Engine.app:app --port 8113
   cd ~/mnemos/resume-ingestion/Backend      && .venv/bin/python -m uvicorn backend_M01_Resume_Ingestion.app:app --port 8101
   cd ~/mnemos/jd-parser-coverage/Backend    && .venv/bin/python -m uvicorn backend_M02_JD_Parser.app:app --port 8102
   cd ~/mnemos/Final_Year_Project/Backend    && .venv/bin/python -m uvicorn backend_M15_Company_Guider.app:app --port 8115
   cd ~/mnemos/Mock_Interview_Engine/Backend && .venv/bin/python -m uvicorn backend_M06_Mock_Interview_Engine.app:app --port 8106
   ```

6. Then the web app:

   ```sh
   cd ~/mnemos/Platform_Shell && npm run dev
   ```

   Open <http://localhost:5173>.
