"""The only way this module makes an outbound request (§6.8).

Every rule in the spec's compliance box is enforced here, in one function, so
"did we honour it" is answerable by reading forty lines rather than by auditing
call sites:

    robots.txt honoured, always, no exceptions - including careers paths
    curated official domains only; no open-ended web crawl in V1
    no login-walled content, ever
    rate limit: 1 request per domain per 10 s, max 200 requests/day/domain
    User-Agent identifies the project with a contact URL
    store extracted facts + a <=300-char excerpt + URL + timestamp, NOT copies
    takedowns honoured and re-fetch blocked

There is no second entry point. `pipeline.py` calls `fetch()` and nothing else
in this package opens a socket, which is what makes the gate tests meaningful.
"""

from __future__ import annotations

import html
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from urllib.parse import urlparse

from sqlmodel import Session, select

from ..models import FetchLog, Takedown
from .robots import RobotsCache

#: §6.8. Both are per domain.
MIN_INTERVAL = timedelta(seconds=10)
DAILY_QUOTA = 200

#: A careers page is a few tens of kilobytes. Anything past this is a download,
#: not a page, and we have no business pulling it.
MAX_BYTES = 2_000_000

FETCH_TIMEOUT = 15.0

#: Paths that mean "you are not the audience for this". Fetching past one would
#: be scraping content behind an access decision somebody made deliberately.
_LOGIN_HINTS = ("/login", "/signin", "/sign-in", "/auth", "/account", "/sso")


def user_agent() -> str:
    """Identifies the project and how to reach us (§6.8).

    Refuses to produce one without a contact URL. A crawler nobody can contact
    is a crawler nobody can ask to stop, and the takedown path we publish is
    worthless if the person who wants to use it cannot find it.
    """
    contact = os.getenv("M15_CONTACT_URL", "").strip()
    if not contact:
        raise RuntimeError(
            "M15_CONTACT_URL is not set. Official-source fetching identifies "
            "itself with a contact URL so a company can ask us to stop; "
            "without one we do not fetch."
        )
    return f"M15-CompanyGuider/0.1 (+{contact})"


@dataclass
class Response:
    status: int
    text: str
    url: str


class UrllibTransport:
    """The real transport. Tests inject a fake; nothing else varies."""

    def get(self, url: str, *, headers: dict, timeout: float) -> Response:
        request = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(MAX_BYTES + 1)
            charset = response.headers.get_content_charset() or "utf-8"
            return Response(
                status=response.status,
                text=raw.decode(charset, errors="replace"),
                url=response.url,
            )


@dataclass
class FetchOutcome:
    ok: bool
    text: str = ""
    status: int = 0
    reason: str = ""
    url: str = ""


def _log(
    session: Session,
    domain: str,
    url: str,
    *,
    ok: bool,
    status: int = 0,
    reason: str = "",
    size: int = 0,
    now: datetime,
) -> None:
    session.add(
        FetchLog(
            domain=domain,
            url=url,
            status=status,
            ok=ok,
            reason=reason,
            bytes_read=size,
            fetched_at=now,
        )
    )
    session.commit()


def _is_on_domain(host: str, official_domain: str) -> bool:
    host = host.lower().removeprefix("www.")
    official = official_domain.lower().removeprefix("www.")
    return host == official or host.endswith("." + official)


def _blocked_by_takedown(session: Session, url: str, domain: str) -> bool:
    for row in session.exec(select(Takedown).where(Takedown.blocks_refetch == True)):  # noqa: E712
        if row.url and row.url.rstrip("/") == url.rstrip("/"):
            return True
        if row.domain and _is_on_domain(domain, row.domain):
            return True
    return False


def fetch(
    session: Session,
    url: str,
    *,
    official_domain: str,
    transport=None,
    robots: RobotsCache | None = None,
    now: datetime | None = None,
) -> FetchOutcome:
    """One page, or a logged refusal.

    Every path through this function writes a `FetchLog` row, including the
    refusals — the rate limit and the quota are computed from those rows, so a
    fetch that was not logged did not happen as far as the limiter is
    concerned.
    """
    now = now or datetime.now(UTC)
    transport = transport or UrllibTransport()
    robots = robots if robots is not None else RobotsCache()
    parsed = urlparse(url)
    domain = parsed.netloc.lower()

    def refuse(reason: str, status: int = 0) -> FetchOutcome:
        _log(session, domain, url, ok=False, status=status, reason=reason, now=now)
        return FetchOutcome(False, reason=reason, status=status, url=url)

    if parsed.scheme not in ("http", "https") or not domain:
        return refuse("bad_url")

    # 1. Curated domains only. No open-ended crawl in V1.
    if not _is_on_domain(domain, official_domain):
        return refuse("off_domain")

    # 2. A takedown blocks re-fetch. Deleting rows without this would be undone
    #    by the next nightly run, which is not honouring anything.
    if _blocked_by_takedown(session, url, domain):
        return refuse("takedown")

    try:
        agent = user_agent()
    except RuntimeError as exc:
        return refuse(str(exc)[:80])

    # 3. robots.txt. Always, including careers paths.
    decision = robots.can_fetch(url, transport=transport, user_agent=agent, now=now)
    if not decision.allowed:
        return refuse(decision.reason or "robots_disallow")

    # 4. Rate limit: one request per domain per 10 seconds.
    recent = session.exec(
        select(FetchLog)
        .where(FetchLog.domain == domain, FetchLog.ok == True)  # noqa: E712
        .order_by(FetchLog.fetched_at.desc())  # type: ignore[attr-defined]
    ).first()
    if recent is not None:
        last = recent.fetched_at
        if last.tzinfo is None:
            last = last.replace(tzinfo=UTC)
        if now - last < MIN_INTERVAL:
            return refuse("rate_limited")

    # 5. Daily quota.
    since = now - timedelta(days=1)
    today = [
        row
        for row in session.exec(
            select(FetchLog).where(
                FetchLog.domain == domain,
                FetchLog.ok == True,  # noqa: E712
            )
        )
        if (row.fetched_at.replace(tzinfo=UTC) if row.fetched_at.tzinfo is None else row.fetched_at)
        >= since
    ]
    if len(today) >= DAILY_QUOTA:
        return refuse("quota_exhausted")

    # 6. The request itself.
    try:
        response = transport.get(url, headers={"User-Agent": agent}, timeout=FETCH_TIMEOUT)
    except urllib.error.HTTPError as exc:
        return refuse(f"http_{exc.code}", status=exc.code)
    except Exception as exc:  # noqa: BLE001 — an outage must not become ours
        return refuse(f"{type(exc).__name__}", status=0)

    if response.status in (401, 403):
        return refuse("login_wall", status=response.status)
    if response.status >= 400:
        return refuse(f"http_{response.status}", status=response.status)

    final = urlparse(response.url or url)
    # A redirect off the curated domain lands us on a page we never approved.
    if final.netloc and not _is_on_domain(final.netloc.lower(), official_domain):
        return refuse("redirected_off_domain", status=response.status)
    if any(hint in final.path.lower() for hint in _LOGIN_HINTS):
        return refuse("login_wall", status=response.status)

    if len(response.text.encode("utf-8", errors="ignore")) > MAX_BYTES:
        return refuse("too_large", status=response.status)

    text = to_text(response.text)
    _log(
        session,
        domain,
        url,
        ok=True,
        status=response.status,
        size=len(response.text),
        now=now,
    )
    return FetchOutcome(True, text=text, status=response.status, url=response.url or url)


_SCRIPT_STYLE = re.compile(r"<(script|style|noscript)[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_TAG = re.compile(r"<[^>]+>")
_BLOCK_END = re.compile(r"</(p|div|li|tr|h[1-6]|section|article)>", re.IGNORECASE)


def to_text(markup: str) -> str:
    """HTML to plain text.

    Deliberately dependency-free and deliberately lossy. What matters is that
    the text we validate against is the text we store an excerpt from — the
    citation check in `validate.py` compares against THIS string, so any
    transformation applied here must be applied once, in one place.
    """
    cleaned = _SCRIPT_STYLE.sub(" ", markup)
    cleaned = _BLOCK_END.sub(".\n", cleaned)
    cleaned = _TAG.sub(" ", cleaned)
    cleaned = html.unescape(cleaned)
    lines = [" ".join(line.split()) for line in cleaned.splitlines()]
    return "\n".join(line for line in lines if line)
