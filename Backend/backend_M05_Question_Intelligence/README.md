# M05 — Question Intelligence

**Spec:** [`plan_in_depth/M05_Question_Intelligence.md`](../../plan_in_depth/M05_Question_Intelligence.md)

| | |
|---|---|
| Phase | 1-2 |
| Owner | E3 |
| Reserved port | 8105 |
| Status | **not implemented** |

## Getting started

The package and its route are already wired into the gateway, so `/v1/questions/status`
answers today. Fill in:

| File | Holds | Spec section |
|---|---|---|
| `models.py` | SQLModel tables + Pydantic contracts | §5 |
| `service.py` | Pipeline and business logic | §6 |
| `router.py` | Real routes (replace the status stub) | §7 |
| `tests/` | Unit, integration, gate tests | §12 |

Run this module alone while you work on it:

```bash
.venv/Scripts/python -m uvicorn backend_M05_Question_Intelligence.app:app --reload --port 8105
```

When it works, flip `implemented=True` in `core/modules_meta.py`.

**If a behaviour is not in the spec, change the spec first.**
