# M12 — Multimodal Analysis Suite

**Spec:** [`plan_in_depth/M12_Multimodal_Suite.md`](../../plan_in_depth/M12_Multimodal_Suite.md)

| | |
|---|---|
| Phase | 3 |
| Owner | E1+E3 |
| Reserved port | 8112 |
| Status | **not implemented** |

## Getting started

The package and its route are already wired into the gateway, so `/v1/multimodal/status`
answers today. Fill in:

| File | Holds | Spec section |
|---|---|---|
| `models.py` | SQLModel tables + Pydantic contracts | §5 |
| `service.py` | Pipeline and business logic | §6 |
| `router.py` | Real routes (replace the status stub) | §7 |
| `tests/` | Unit, integration, gate tests | §12 |

Run this module alone while you work on it:

```bash
.venv/Scripts/python -m uvicorn backend_M12_Multimodal_Suite.app:app --reload --port 8112
```

When it works, flip `implemented=True` in `core/modules_meta.py`.

**If a behaviour is not in the spec, change the spec first.**
