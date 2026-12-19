"""M15 — Company Guider · standalone application.

Runs this module ALONE on its reserved port, for focused development without
the other 18 in the way:

    uvicorn backend_M15_Company_Guider.app:app --reload --port 8115

The same router is also mounted into the gateway on :8000, which is what the
frontend talks to. Identical behaviour either way. Ports: PORTS.txt.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from ai_core.db import create_all, engine
from ai_core.modules_meta import ModuleStatus, module_status
from ai_core.signed_identity import install_from_env
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .cors import cors_options
from .router import router
from .schema import ensure_schema

log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # With IDENTITY_SECRET set (the shell's), only the shell's signed X-Identity names
    # a caller; X-Role and X-Candidate-Id no longer do (FINDINGS B2). A deployment sets
    # AI_REQUIRE_SIGNED_IDENTITY=1 so a missing secret stops the boot, here, loudly.
    install_from_env()
    # create_all() creates missing TABLES and ignores tables that already
    # exist, so a model that gained a field leaves an older dev.db one column
    # short and the next query 500s. ensure_schema() adds those columns.
    # Additive only - see schema.py.
    create_all()
    for change in ensure_schema(engine):
        log.info("schema: added missing column %s", change)
    yield


app = FastAPI(title="M15 — Company Guider", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    **cors_options(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    return {"status": "ok", "module": "M15"}


@app.get("/status", response_model=ModuleStatus, tags=["meta"])
def status() -> ModuleStatus:
    return module_status("M15")
