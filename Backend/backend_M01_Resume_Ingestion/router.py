"""M01 — Resume Ingestion & Claim Extraction · API surface.

Spec: plan_in_depth/M01_Resume_Ingestion.md §7 (API surface)

Not implemented yet. The status endpoint exists so the module appears in the
OpenAPI schema and callers can tell "not built" from "broken" — the same
honesty the UI owes the student.
"""

from __future__ import annotations

from fastapi import APIRouter

from core.modules_meta import ModuleStatus, module_status

router = APIRouter(prefix="/v1/resume", tags=["M01 Resume Ingestion & Claim Extraction"])


@router.get("/status", response_model=ModuleStatus, summary="Is this module built yet?")
def status() -> ModuleStatus:
    return module_status("M01")
