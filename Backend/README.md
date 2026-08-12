# `Backend/`

FastAPI + SQLModel + Alembic, Python 3.11+. Stack decisions are in
`AI_Interviewer_Master_Plan.md` §20.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"
.venv/Scripts/python seed.py                    # demo data

.venv/Scripts/python -m uvicorn gateway.main:app --reload --port 8000
.venv/Scripts/python -m pytest -q               # 91 tests
.venv/Scripts/python -m pytest -m gate -q       # 13 release gates
.venv/Scripts/python -m ruff check .
```

`DATABASE_URL` defaults to SQLite so the suite runs with nothing else up. Point
it at Postgres for anything real.

## Layout

```
core/                          settings, db session, module registry
gateway/                       mounts all 19 module routers on :8000
backend_MNN_*/                 one package per plan_in_depth/ document
  app.py                         runs this module ALONE on its reserved port
  router.py                      §7 API surface
  models.py service.py tests/    §5, §6, §12
seed.py                        realistic demo data through the real service layer
```

## Two ways to run, one set of routers

```bash
# everything, on :8000 — this is what the frontend talks to
uvicorn gateway.main:app --reload --port 8000

# one module, on its reserved port — focused development
uvicorn backend_M15_Company_Guider.app:app --reload --port 8115
```

Both mount the same `router`, so a module behaves identically either way. The
standalone `app.py` only adds the CORS and lifespan the gateway would otherwise
own. Ports are in `PORTS.txt`.

## Modules

| # | Package | Module | Port | Status |
|---|---|---|---|---|
| M01 | `backend_M01_Resume_Ingestion` | Resume Ingestion | 8101 | planned |
| M02 | `backend_M02_JD_Parser` | JD Parser | 8102 | planned |
| M03 | `backend_M03_GitHub_Analyzer` | GitHub Analyzer | 8103 | planned |
| M04 | `backend_M04_Skill_Graph_Memory` | Skill Graph | 8104 | planned |
| M05 | `backend_M05_Question_Intelligence` | Question Intelligence | 8105 | planned |
| M06 | `backend_M06_Mock_Interview_Engine` | Mock Interview | 8106 | planned |
| M07 | `backend_M07_Live_Coding` | Live Coding | 8107 | planned |
| M08 | `backend_M08_System_Design_Canvas` | System Design | 8108 | planned |
| M09 | `backend_M09_ML_Research_Viva` | ML / Research Viva | 8109 | planned |
| M10 | `backend_M10_Aptitude_OA_Engine` | Aptitude & OA | 8110 | planned |
| M11 | `backend_M11_Voice_Engine` | Voice Engine | 8111 | planned |
| M12 | `backend_M12_Multimodal_Suite` | Multimodal Suite | 8112 | planned |
| M13 | `backend_M13_Evaluation_Engine` | Evaluation Engine | 8113 | planned |
| M14 | `backend_M14_GD_Arena` | GD Arena | 8114 | planned |
| **M15** | `backend_M15_Company_Guider` | **Company Guider** | 8115 | **built** |
| M16 | `backend_M16_Counselor` | Counselor | 8116 | planned |
| M17 | `backend_M17_Communication_Coach` | Communication Coach | 8117 | planned |
| M18 | `backend_M18_Integrity` | Integrity | 8118 | planned |
| M19 | `backend_M19_Reports_Dashboards` | Reports | 8119 | planned |

`GET /v1/modules` returns this same table at runtime, and every unbuilt module
answers `GET /v1/<slug>/status` — a caller must always be able to tell "not
built yet" from "broken".

## Working rule

Requirements are `FR-x.y`, edge cases `EC-x.y`, gates `AC-x.y`, all numbered in
the specs. **If a behaviour is not in the spec, change the spec first.**
