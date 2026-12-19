"""M15 — Company Guider.

Spec: plan_in_depth/M15_Company_Guider.md
"""

import os as _os
from pathlib import Path as _Path

# The database sits beside Backend/ wherever the server is started from (2026-12-10, register D2).
# Platform_Core's default, sqlite:///./dev.db, followed the working directory, so a server started
# from another folder came up on a new, empty database. Set before Platform_Core reads it, which is
# at its first import; DATABASE_URL, when set, still wins.
_os.environ.setdefault(
    "DATABASE_URL", f"sqlite:///{(_Path(__file__).resolve().parent.parent / 'dev.db').as_posix()}"
)

