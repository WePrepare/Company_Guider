"""M02 — JD Parser & Coverage Planner · API surface.

Spec: plan_in_depth/M02_JD_Parser.md §7 (API surface)

Not implemented yet. The status endpoint exists so the module appears in the
OpenAPI schema and callers can tell "not built" from "broken" — the same
honesty the UI owes the student.
"""

from __future__ import annotations

from fastapi import APIRouter

from core.modules_meta import ModuleStatus, module_status

router = APIRouter(prefix="/v1/jd", tags=["M02 JD Parser & Coverage Planner"])


@router.get("/status", response_model=ModuleStatus, summary="Is this module built yet?")
def status() -> ModuleStatus:
    return module_status("M02")
