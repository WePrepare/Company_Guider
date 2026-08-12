# M19 — Reports & Evidence Ledger

**Spec:** [`plan_in_depth/M19_Reports_Dashboards.md`](../../plan_in_depth/M19_Reports_Dashboards.md)

| | |
|---|---|
| Phase | 2-4 |
| Owner | E3 |
| Reserved port | 8119 |
| Status | **not implemented** |

## Getting started

The package and its route are already wired into the gateway, so `/v1/reports/status`
answers today. Fill in:

| File | Holds | Spec section |
|---|---|---|
| `models.py` | SQLModel tables + Pydantic contracts | §5 |
| `service.py` | Pipeline and business logic | §6 |
| `router.py` | Real routes (replace the status stub) | §7 |
| `tests/` | Unit, integration, gate tests | §12 |

Run this module alone while you work on it:

```bash
.venv/Scripts/python -m uvicorn backend_M19_Reports_Dashboards.app:app --reload --port 8119
```

When it works, flip `implemented=True` in `core/modules_meta.py`.

**If a behaviour is not in the spec, change the spec first.**
