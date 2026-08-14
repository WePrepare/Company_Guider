"""robots.txt — honoured always, no exceptions (§6.8).

Including on careers paths, where some large employers really do disallow
crawling. That is the one people are tempted to make an exception for, which is
exactly why the spec calls it out and why there is a gate test for it.

The policy is cached per domain with a TTL, because re-fetching robots.txt
before every page would itself be the rude behaviour robots.txt exists to
prevent.

A robots.txt we cannot read is treated as **disallow**. That is the opposite of
the usual convention, and it is deliberate: this module fetches at most a few
hundred pages a week from a hand-curated list, so failing closed costs us a
delay and failing open costs someone else their stated wishes.
"""

from __future__ import annotations

import urllib.robotparser
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from urllib.parse import urlparse

#: How long a parsed robots.txt is trusted. A day is well inside the cadence
#: any of these sites change at, and keeps the extra request negligible.
ROBOTS_TTL = timedelta(days=1)


@dataclass
class RobotsDecision:
    allowed: bool
    reason: str = ""


@dataclass
class RobotsCache:
    """Parsed robots.txt per domain, with a TTL.

    Holds the fetch time so `OfficialSources.robots_last_checked_at` can record
    when we actually asked — an audit answer, not a debug aid.
    """

    ttl: timedelta = ROBOTS_TTL
    _parsers: dict[str, tuple[datetime, urllib.robotparser.RobotFileParser | None]] = field(
        default_factory=dict, repr=False
    )

    def _load(self, domain: str, transport, user_agent: str, now: datetime):
        cached = self._parsers.get(domain)
        if cached and now - cached[0] < self.ttl:
            return cached[1]

        parser: urllib.robotparser.RobotFileParser | None = None
        try:
            response = transport.get(
                f"https://{domain}/robots.txt",
                headers={"User-Agent": user_agent},
                timeout=10.0,
            )
            if response.status == 200:
                parser = urllib.robotparser.RobotFileParser()
                parser.parse(response.text.splitlines())
            elif response.status in (401, 403):
                # Explicitly withheld. Treat as a closed door.
                parser = None
            else:
                # 404 and friends: no robots.txt means no restrictions, which
                # IS the convention and is safe because the domain is curated.
                parser = urllib.robotparser.RobotFileParser()
                parser.parse([])
        except Exception:  # noqa: BLE001 — unreadable robots means disallow
            parser = None

        self._parsers[domain] = (now, parser)
        return parser

    def can_fetch(
        self,
        url: str,
        *,
        transport,
        user_agent: str,
        now: datetime | None = None,
    ) -> RobotsDecision:
        now = now or datetime.now(UTC)
        domain = urlparse(url).netloc.lower()
        if not domain:
            return RobotsDecision(False, "no host in url")

        parser = self._load(domain, transport, user_agent, now)
        if parser is None:
            return RobotsDecision(False, "robots.txt unreadable")

        if not parser.can_fetch(user_agent, url):
            return RobotsDecision(False, "robots_disallow")
        return RobotsDecision(True)

    def last_checked(self, domain: str) -> datetime | None:
        entry = self._parsers.get(domain.lower())
        return entry[0] if entry else None
