"""Which browser origins may call this API. The only place that decides.

Browsers reach the API through a same-origin proxy (the platform shell, or this
module's own Vite dev server), so CORS is never what lets the product work. Open
to every origin with the identity headers allowed, any website a student had
open could call this API on their machine and claim to be anyone
(WePrepare/Deployment_Analysis FINDINGS B4).
"""

from __future__ import annotations

import os
from collections.abc import Mapping

#: Loopback on any port. Starlette full-matches the pattern, so
#: `http://localhost.attacker.example` is refused.
LOOPBACK_ORIGIN_REGEX = r"https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?"

#: Comma-separated exact origins granted on top of loopback.
EXTRA_ORIGINS_ENV = "M15_CORS_ORIGINS"

#: Never granted by name: `*` is everyone, and `null` is any sandboxed page.
_REFUSED = {"", "*", "null"}


def cors_options(env: Mapping[str, str] | None = None) -> dict:
    """The origin arguments for `CORSMiddleware`."""
    env = os.environ if env is None else env
    named = (part.strip().rstrip("/") for part in env.get(EXTRA_ORIGINS_ENV, "").split(","))
    return {
        "allow_origin_regex": LOOPBACK_ORIGIN_REGEX,
        "allow_origins": [origin for origin in named if origin not in _REFUSED],
    }
