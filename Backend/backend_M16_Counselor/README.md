# M16 — Counselor & Study Plan

**Spec:** [`plan_in_depth/M16_Counselor.md`](../../plan_in_depth/M16_Counselor.md)

| | |
|---|---|
| Phase | 4 |
| Owner | E3 |
| Reserved port | 8116 |
| Status | **not implemented** |

## Getting started

The package and its route are already wired into the gateway, so `/v1/counselor/status`
answers today. Fill in:

| File | Holds | Spec section |
|---|---|---|
| `models.py` | SQLModel tables + Pydantic contracts | §5 |
| `service.py` | Pipeline and business logic | §6 |
| `router.py` | Real routes (replace the status stub) | §7 |
| `tests/` | Unit, integration, gate tests | §12 |

Run this module alone while you work on it:

```bash
.venv/Scripts/python -m uvicorn backend_M16_Counselor.app:app --reload --port 8116
```

When it works, flip `implemented=True` in `core/modules_meta.py`.

**If a behaviour is not in the spec, change the spec first.**
