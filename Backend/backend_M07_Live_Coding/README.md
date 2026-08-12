# M07 — Live Coding & Auto-Judge

**Spec:** [`plan_in_depth/M07_Live_Coding.md`](../../plan_in_depth/M07_Live_Coding.md)

| | |
|---|---|
| Phase | 1 |
| Owner | E2 |
| Reserved port | 8107 |
| Status | **not implemented** |

## Getting started

The package and its route are already wired into the gateway, so `/v1/coding/status`
answers today. Fill in:

| File | Holds | Spec section |
|---|---|---|
| `models.py` | SQLModel tables + Pydantic contracts | §5 |
| `service.py` | Pipeline and business logic | §6 |
| `router.py` | Real routes (replace the status stub) | §7 |
| `tests/` | Unit, integration, gate tests | §12 |

Run this module alone while you work on it:

```bash
.venv/Scripts/python -m uvicorn backend_M07_Live_Coding.app:app --reload --port 8107
```

When it works, flip `implemented=True` in `core/modules_meta.py`.

**If a behaviour is not in the spec, change the spec first.**
