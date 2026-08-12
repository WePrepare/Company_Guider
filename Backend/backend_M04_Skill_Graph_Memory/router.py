"""M04 — Skill Graph & MNEMOS Memory · API surface.

Spec: plan_in_depth/M04_Skill_Graph_Memory.md §7 (API surface)

Not implemented yet. The status endpoint exists so the module appears in the
OpenAPI schema and callers can tell "not built" from "broken" — the same
honesty the UI owes the student.
"""

from __future__ import annotations

from fastapi import APIRouter

from core.modules_meta import ModuleStatus, module_status

router = APIRouter(prefix="/v1/skill-graph", tags=["M04 Skill Graph & MNEMOS Memory"])


@router.get("/status", response_model=ModuleStatus, summary="Is this module built yet?")
def status() -> ModuleStatus:
    return module_status("M04")
