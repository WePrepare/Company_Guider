"""The gateway application.

One API on :8000 with all 19 modules mounted. This is what the frontend talks
to in normal development.

Each module can also run alone on its reserved port — see
`backend_MNN_*/app.py` and PORTS.txt. Same routers either way, so a module
behaves identically whether it is running solo or in the gateway.

    uvicorn gateway.main:app --reload --port 8000
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend_M01_Resume_Ingestion.router import router as m01_resume_ingestion_router
from backend_M02_JD_Parser.router import router as m02_jd_parser_router
from backend_M03_GitHub_Analyzer.router import router as m03_github_analyzer_router
from backend_M04_Skill_Graph_Memory.router import router as m04_skill_graph_memory_router
from backend_M05_Question_Intelligence.router import router as m05_question_intelligence_router
from backend_M06_Mock_Interview_Engine.router import router as m06_mock_interview_engine_router
from backend_M07_Live_Coding.router import router as m07_live_coding_router
from backend_M08_System_Design_Canvas.router import router as m08_system_design_canvas_router
from backend_M09_ML_Research_Viva.router import router as m09_ml_research_viva_router
from backend_M10_Aptitude_OA_Engine.router import router as m10_aptitude_oa_engine_router
from backend_M11_Voice_Engine.router import router as m11_voice_engine_router
from backend_M12_Multimodal_Suite.router import router as m12_multimodal_suite_router
from backend_M13_Evaluation_Engine.router import router as m13_evaluation_engine_router
from backend_M14_GD_Arena.router import router as m14_gd_arena_router
from backend_M15_Company_Guider.router import router as m15_company_guider_router
from backend_M16_Counselor.router import router as m16_counselor_router
from backend_M17_Communication_Coach.router import router as m17_communication_coach_router
from backend_M18_Integrity.router import router as m18_integrity_router
from backend_M19_Reports_Dashboards.router import router as m19_reports_dashboards_router
from core.db import create_all
from core.modules_meta import MODULES, ModuleStatus, all_statuses


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Alembic migrations replace this before the pilot.
    create_all()
    yield


app = FastAPI(
    title="AI Interviewer",
    version="0.1.0",
    description=(
        "Placement preparation platform. Every fact this API returns carries a "
        "source and a date; see plan_in_depth/ for the module specs."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", "http://127.0.0.1:5173",
        "http://localhost:4173", "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(m01_resume_ingestion_router)
app.include_router(m02_jd_parser_router)
app.include_router(m03_github_analyzer_router)
app.include_router(m04_skill_graph_memory_router)
app.include_router(m05_question_intelligence_router)
app.include_router(m06_mock_interview_engine_router)
app.include_router(m07_live_coding_router)
app.include_router(m08_system_design_canvas_router)
app.include_router(m09_ml_research_viva_router)
app.include_router(m10_aptitude_oa_engine_router)
app.include_router(m11_voice_engine_router)
app.include_router(m12_multimodal_suite_router)
app.include_router(m13_evaluation_engine_router)
app.include_router(m14_gd_arena_router)
app.include_router(m15_company_guider_router)
app.include_router(m16_counselor_router)
app.include_router(m17_communication_coach_router)
app.include_router(m18_integrity_router)
app.include_router(m19_reports_dashboards_router)


@app.get("/health", tags=["meta"])
def health() -> dict[str, object]:
    return {"status": "ok", "modules_mounted": len(MODULES)}


@app.get("/v1/modules", response_model=list[ModuleStatus], tags=["meta"])
def list_modules() -> list[ModuleStatus]:
    """What exists, what is planned, and where each module's spec lives."""
    return all_statuses()
