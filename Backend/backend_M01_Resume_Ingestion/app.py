"""M01 — Resume Ingestion & Claim Extraction · standalone application.

Runs this module ALONE on its reserved port, for focused development without
the other 18 in the way:

    uvicorn backend_M01_Resume_Ingestion.app:app --reload --port 8101

The same router is also mounted into the gateway on :8000, which is what the
frontend talks to. Identical behaviour either way. Ports: PORTS.txt.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.db import create_all
from core.modules_meta import ModuleStatus, module_status

from .router import router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    create_all()
    yield


app = FastAPI(title="M01 — Resume Ingestion & Claim Extraction", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    return {"status": "ok", "module": "M01"}


@app.get("/status", response_model=ModuleStatus, tags=["meta"])
def status() -> ModuleStatus:
    return module_status("M01")
