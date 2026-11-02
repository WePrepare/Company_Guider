"""Recent-work cards from the news (the "What they're working on" row).

    .venv\\Scripts\\python -m backend_M15_Company_Guider.jobs.news --dry-run
    .venv\\Scripts\\python -m backend_M15_Company_Guider.jobs.news
    .venv\\Scripts\\python -m backend_M15_Company_Guider.jobs.news --company Infosys --days 14

One run is the whole pipeline, so it can be scheduled later without change:

    Google News RSS (per company) -> noise filter -> model writes a card
    -> CHECK the card against the headline -> claim + source

The check is the point. A card is the model's sentence, so every number and
every proper name in it must already be in the headline it came from; a card
that adds anything is dropped and reported. What reaches a student is the
publisher's own headline behind a link, plus a one-line summary that cannot say
more than that headline does.

Stored per card: our summary sentence, the headline as the source excerpt, the
article link and its publisher. Never the article text.

Idempotent: a card is keyed on its article link. Old cards are not deleted —
`recent_work` goes stale on its own after `ttl_days` and is then not rendered.
"""

from __future__ import annotations

import argparse
import difflib
import json
import time
import email.utils
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from datetime import UTC, datetime, timedelta

from ai_core.db import engine
from sqlmodel import Session, select

from .. import keys, llm, service
from ..models import BlockKind, Claim, ClaimSource, Company, SourceType, Stance

DEFAULT_COMPANIES = [
    "EY", "Tata Consultancy Services", "Infosys", "Accenture", "NVIDIA", "HyperVerge",
    "CynLr", "Skylark Drones", "Fidelity", "NetApp", "American Express",
]
SEARCH_NAMES = {
    "Tata Consultancy Services": '"TCS" OR "Tata Consultancy Services"',
    "EY": '"EY" OR "Ernst & Young"',
    "Accenture": '"Accenture"',
    "NVIDIA": '"NVIDIA"',
    "Fidelity": '"Fidelity Investments" OR "Fidelity India"',
    "NetApp": '"NetApp"',
    "American Express": '"American Express" OR "Amex"',
    "CynLr": '"CynLr"',
    "Skylark Drones": '"Skylark Drones"',
}
# Names a headline must contain INSTEAD of the company's own name, where that
# name is also an ordinary word ("high fidelity", "skylark").
ONLY_NAMES = {
    "Fidelity": {"fidelity investments", "fidelity india", "fidelity international", "fmr"},
}
# Short forms that appear in headlines in place of the full name.
SHORT_NAMES = {
    "Tata Consultancy Services": {"tcs"},
    "EY": {"ey", "ernst & young"},
    "NVIDIA": {"nvidia"},
    "American Express": {"amex", "american express"},
}
CARD_TTL_DAYS = 30
MAX_CANDIDATES = 16
MAX_CARDS = 5
MAX_PER_PUBLISHER = 2
# Sites that publish stock commentary about every large company; none of it
# says what the company is doing.
FINANCE_PUBLISHERS = (
    "simply wall st", "seeking alpha", "motley fool", "investing.com", "marketbeat", "zacks",
    "tipranks", "benzinga", "tradingview", "stocktwits", "barchart", "gurufocus", "kalkine",
)
USER_AGENT = "Mozilla/5.0 (compatible; M15-CompanyGuider/0.1)"

# Where stories come from. Several kinds on purpose: no single outlet decides
# what a student reads about a company.
#   news      Google News search, per company, across every publisher it indexes
#   tech      business/tech/startup feeds, read once per run and matched by name
#   official  the company's own feed, where it publishes one we are allowed to read
TECH_FEEDS = [
    ("TechCrunch", "https://techcrunch.com/feed/"),
    ("Economic Times Tech", "https://economictimes.indiatimes.com/tech/rssfeeds/13357270.cms"),
    ("Business Standard", "https://www.business-standard.com/rss/technology-108.rss"),
    ("BusinessLine", "https://www.thehindubusinessline.com/info-tech/feeder/default.rss"),
    ("Inc42", "https://inc42.com/feed/"),
    ("YourStory", "https://yourstory.com/feed"),
]
OFFICIAL_FEEDS = {
    "NVIDIA": [
        ("NVIDIA Blog", "https://blogs.nvidia.com/feed/"),
        ("NVIDIA Newsroom", "https://nvidianews.nvidia.com/releases.xml"),
    ],
}

# Pages that mention a company without telling a student anything about it.
NOISE = re.compile(
    r"stock price|share price|\bshares?\b|\bstocks?\b|selloff|sell-off|\brally\b|corporate actions|"
    r"market (?:wrap|cap)|ex-dividend|target price|stocks? to (?:buy|watch)|buy or sell|"
    r"\bnifty\b|\bsensex\b|dividend|quote and history|price drops?|discount|\boffers?\b|\bsale\b|"
    r"best .{0,25} to buy|i tested|hands-on|\breview\b|deals? (?:on|of the)|coupon|cashback|"
    r"undervalued|overvalued|valuation|price target|upgrades?|downgrades?|analyst|earnings call|"
    r"\bof the year\b|hall of fame|\bnff\b|\bfootball\b|how to save|ikon pass|in focus|\bpass deal\b|"
    r"\bawards?\b|\bwins? (?:gold|silver|bronze)\b|\bmarathon\b|\bgolf\b|tournament|\bcricket\b|\btitle\b|\bfinals?\b|"
    r"hiring now|walk-?in|job opening|vacanc|careers? at|price today|technical (?:view|analysis)",
    re.I,
)


@dataclass
class Item:
    title: str
    link: str
    publisher: str
    published: datetime
    kind: str = "news"  # news | tech | official


def fetch(company: str, days: int) -> list[Item]:
    term = SEARCH_NAMES.get(company, f'"{company}"')
    query = urllib.parse.quote(f"{term} when:{days}d")
    url = f"https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=20) as response:
        root = ET.fromstring(response.read())

    items: list[Item] = []
    for node in root.iter("item"):
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        source = node.find("source")
        publisher = (source.text or "").strip() if source is not None else ""
        # Google appends " - Publisher" to every title.
        if publisher and title.endswith(f" - {publisher}"):
            title = title[: -len(publisher) - 3].strip()
        try:
            published = email.utils.parsedate_to_datetime(node.findtext("pubDate") or "")
        except (TypeError, ValueError):
            continue
        if title and link and publisher:
            items.append(Item(title, link, publisher, published.astimezone(UTC)))
    return items


_feed_cache: dict[str, list[Item]] = {}


def read_feed(publisher: str, url: str, kind: str, days: int) -> list[Item]:
    """One plain RSS feed. Cached, since the same feed serves every company."""
    if url in _feed_cache:
        return _feed_cache[url]
    items: list[Item] = []
    try:
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=20) as response:
            root = ET.fromstring(response.read())
        cutoff = datetime.now(UTC) - timedelta(days=days)
        for node in root.iter("item"):
            title = re.sub(r"\s+", " ", node.findtext("title") or "").strip()
            link = (node.findtext("link") or "").strip()
            try:
                published = email.utils.parsedate_to_datetime(node.findtext("pubDate") or "")
                if published.tzinfo is None:
                    published = published.replace(tzinfo=UTC)
            except (TypeError, ValueError):
                continue
            published = published.astimezone(UTC)
            if title and link and published >= cutoff:
                items.append(Item(title, link, publisher, published, kind))
    except Exception as exc:  # report, never hide: a dead feed is not "no news"
        print(f"    feed failed: {publisher}: {exc}")
    _feed_cache[url] = items
    return items


def fetch_reddit(company: Company, days: int) -> list[Item]:
    """Reddit posts about the company, from its public search feed.

    Title and link only; the post body is never read or stored. Paced, because
    Reddit refuses a burst with a 429 — and a refusal is reported, not hidden.
    """
    name = SEARCH_NAMES.get(company.canonical_name) or f'"{company.canonical_name}"'
    topics = 'interview OR placement OR campus OR offer OR "online assessment" OR round OR ppo'
    window = "week" if days <= 7 else "month"
    query = urllib.parse.quote(f"({name}) ({topics})")
    url = f"https://www.reddit.com/search.rss?q={query}&sort=new&t={window}"
    root = None
    for attempt in (0, 1):
        time.sleep(REDDIT_PAUSE_S if attempt == 0 else 45)
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=20) as response:
                root = ET.fromstring(response.read())
            break
        except Exception as exc:
            # One slow retry on a rate limit; after that, say so and move on.
            if attempt == 1 or "429" not in str(exc):
                print(f"    reddit unavailable: {exc}")
                return []
    if root is None:
        return []
    ns = {"a": "http://www.w3.org/2005/Atom"}
    items: list[Item] = []
    for entry in root.findall("a:entry", ns):
        title = re.sub(r"\s+", " ", entry.findtext("a:title", default="", namespaces=ns)).strip()
        link_node = entry.find("a:link", ns)
        link = link_node.get("href", "") if link_node is not None else ""
        category = entry.find("a:category", ns)
        sub = category.get("label") if category is not None else ""
        stamp = entry.findtext("a:updated", default="", namespaces=ns)
        try:
            published = datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(UTC)
        except ValueError:
            continue
        if title and link and sub:
            items.append(Item(title, link, sub if sub.startswith("r/") else f"r/{sub}", published, "community"))
    return items


def community_picks(company: Company, items: list[Item]) -> list[Item]:
    """Posts that name the company and are about getting in or working there."""
    names = names_for(company)
    picked: list[Item] = []
    seen: set[str] = set()
    for item in sorted(items, key=lambda i: i.published, reverse=True):
        low = item.title.lower()
        if item.kind != "community" or NOISE.search(item.title) or low in seen:
            continue
        if not any(re.search(rf"\b{re.escape(n)}\b", low) for n in names):
            continue
        if not COMMUNITY_TOPIC.search(item.title):
            continue
        seen.add(low)
        picked.append(item)
    return picked[:MAX_COMMUNITY]


def gather(company: str, days: int, record: Company | None = None) -> tuple[list[Item], dict[str, int]]:
    """Every source for one company, with a count per kind for the run report."""
    news = fetch(company, days)
    tech = [i for name, url in TECH_FEEDS for i in read_feed(name, url, "tech", days)]
    official = [
        i for name, url in OFFICIAL_FEEDS.get(company, []) for i in read_feed(name, url, "official", days)
    ]
    community = fetch_reddit(record, days) if record is not None else []
    counts = {"news": len(news), "tech": len(tech), "official": len(official), "community": len(community)}
    return news + tech + official + community, counts


def _words(text: str) -> set[str]:
    words = {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z&\-']+", text)}
    return {w[:-2] if w.endswith("'s") else w for w in words}


_SUFFIXES = ("ing", "ers", "ies", "es", "ed", "er", "ly", "s", "e", "d")


def _stem(word: str) -> str:
    """Strip one common ending, so completes/completed/complete agree but
    infosis/infosys (a different spelling, not an ending) do not."""
    for suffix in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


COMMUNITY_TOPIC = re.compile(
    r"interview|placement|campus|\boffer\b|\bround\b|online assessment|\bOA\b|hiring process|"
    r"selection process|selected|rejected|ppo|intern|fresher|salary|\bctc\b|work culture|"
    r"work.life|bond|joining|onboarding|training|layoff|appraisal|experience",
    re.I,
)
MAX_COMMUNITY = 3
REDDIT_PAUSE_S = 15


def is_subject(title: str, names: set[str]) -> bool:
    """The company opens the headline, or opens a clause after a colon or dash.

    "Arrow Electronics introduces services for NetApp" is about Arrow; the
    company is only named at the end. Applied to news and tech items, where a
    publisher chooses the wording; official feeds and Reddit are exempt.
    """
    for clause in re.split(r"[:|–—]| - ", title):
        opening = " ".join(clause.split()[:6]).lower()
        if any(re.search(rf"\b{re.escape(n)}\b", opening) for n in names):
            return True
    return False


def names_for(company: Company) -> set[str]:
    if company.canonical_name in ONLY_NAMES:
        return set(ONLY_NAMES[company.canonical_name])
    names = {company.canonical_name.lower(), *(a.lower() for a in company.aliases)}
    return names | SHORT_NAMES.get(company.canonical_name, set())


def candidates(company: Company, items: list[Item]) -> list[Item]:
    names = names_for(company)
    seen: set[frozenset[str]] = set()
    kept: list[Item] = []
    for item in sorted(items, key=lambda i: i.published, reverse=True):
        if NOISE.search(item.title) or any(f in item.publisher.lower() for f in FINANCE_PUBLISHERS):
            continue
        low = item.title.lower()
        if any(
            re.search(rf"\b(?:acquires?|acquired|buys|bought|appoints?|sues?|sued)\b[^,;:]{{0,40}}\b{re.escape(n)}\b", low)
            for n in names
        ):
            continue
        if item.kind != "official":
            # Official feeds are the company by construction. Everything else must name it,
            # and as the SUBJECT: "Arrow introduces services for NetApp" is about Arrow.
            if not any(re.search(rf"\b{re.escape(n)}\b", low) for n in names):
                continue
            if item.kind in ("news", "tech") and not is_subject(item.title, names):
                continue
        fingerprint = frozenset(w for w in _words(item.title) if len(w) > 3)
        # Same story from another outlet: keep the newest only.
        if any(len(fingerprint & other) / max(len(fingerprint | other), 1) > 0.6 for other in seen):
            continue
        seen.add(fingerprint)
        kept.append(item)
    # Keep room for every kind of source, so a busy news day cannot crowd out
    # the company's own feed or the tech press.
    kept = [i for i in kept if i.kind != "community"]
    by_kind = {k: [i for i in kept if i.kind == k] for k in ("official", "tech", "news")}
    pool = by_kind["official"][:5] + by_kind["tech"][:5]
    pool += by_kind["news"][: MAX_CANDIDATES - len(pool)]
    return sorted(pool, key=lambda i: i.published, reverse=True)


SYSTEM = (
    "You write short cards for students reading about a company before a placement drive. "
    "You are given news headlines. Choose at most {n} that describe something the company is "
    "DOING: a project, deal, launch, partnership, investment, acquisition, or new office. "
    "Choose DISTINCT stories: never two cards about the same event, even from different outlets. Skip opinion, stock moves, lawsuits about individuals, layoffs gossip and anything where "
    "the company is not the actor. For each chosen headline write: `headline` (max 70 chars, "
    "plain words), `summary` (ONE sentence, max 30 words), `tag` (one or two words, e.g. AI, "
    "Contract, Expansion). Use ONLY facts, numbers and names that appear in that headline. "
    "Each card is about ONE headline. Copy every figure exactly as that headline writes it; "
    "never add a figure, a date or a name that the headline does not contain. "
    "Do not copy the [publisher] tag at the end of a headline into your headline or summary."
)
SCHEMA = {
    "type": "object",
    "properties": {
        "cards": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "headline": {"type": "string"},
                    "summary": {"type": "string"},
                    "tag": {"type": "string"},
                },
                "required": ["index", "headline", "summary", "tag"],
            },
        }
    },
    "required": ["cards"],
}


def _figures(text: str) -> set[str]:
    """Numbers as values, so `1.1M`, `1.1 million` and `1.1 Mn` agree."""
    return {n.rstrip(".") for n in re.findall(r"\d+(?:\.\d+)?", text.replace(",", ""))}


def check_card(card: dict, item: Item, company: Company) -> str | None:
    """None if the card says nothing the headline does not. Else the reason."""
    source = f"{item.title} {item.publisher} {company.canonical_name} {' '.join(company.aliases)}"
    allowed_figures = _figures(source)
    allowed_words = _words(source)
    for field in ("headline", "summary"):
        text = card.get(field, "")
        if not text.strip():
            return f"empty {field}"
        extra = _figures(text) - allowed_figures
        if extra:
            return f"{field} has a figure the headline lacks: {sorted(extra)[0]}"
    # The summary may only use words the source has. A capitalised word that is
    # not in the source is a new name; a word one or two letters off a source
    # word is a typo ("Infosis" for "Infosys"), which the first word of a
    # sentence must not be allowed to hide.
    for sentence in re.split(r"(?<=[.!?])\s+", card["summary"]):
        tokens = re.findall(r"[A-Za-z][A-Za-z&\-']*", sentence)
        for position, token in enumerate(tokens):
            low = token.lower()
            if low in allowed_words or len(low) < 4:
                continue
            low = low[:-2] if low.endswith("'s") else low
            if low in allowed_words:
                continue
            close = difflib.get_close_matches(low, allowed_words, n=1, cutoff=0.8)
            if close and _stem(low) != _stem(close[0]):
                return f"summary has a misspelt word: {token}"
            if position and token[0].isupper():
                return f"summary has a name the headline lacks: {token}"
    if len(card["summary"].split()) > 40:
        return "summary too long"
    return None


def write_cards(
    session: Session, company: Company, chosen: list[tuple[dict, Item]], *, dry_run: bool
) -> int:
    added = 0
    for card, item in chosen:
        exists = session.exec(
            select(ClaimSource)
            .join(Claim, Claim.id == ClaimSource.claim_id)
            .where(Claim.company_id == company.id, ClaimSource.url == item.link)
        ).first()
        if exists:
            continue
        print(f"    + {card['headline']}  ({item.publisher}, {item.published:%d %b})")
        added += 1
        if dry_run:
            continue
        summary = card["summary"].strip()
        headline = card["headline"].strip()
        # A summary that only restates the headline adds nothing; the card then
        # shows the headline alone rather than saying the same thing twice.
        if difflib.SequenceMatcher(None, summary.lower(), headline.lower()).ratio() > 0.7:
            summary = headline
        claim = Claim(
            company_id=company.id,
            block=BlockKind.recent_work,
            text=summary,
            structured={"headline": card["headline"].strip(), "tag": card["tag"].strip()}
            | ({"community": True} if item.kind == "community" else {}),
            stance=Stance.company_stated if item.kind == "official" else Stance.fact,
            first_seen_at=item.published,
            last_confirmed_at=item.published,
            ttl_days=CARD_TTL_DAYS,
        )
        session.add(claim)
        session.add(
            ClaimSource(
                claim_id=claim.id,
                source_type=SourceType.official if item.kind == "official" else SourceType.web,
                url=item.link,
                # The date a student cares about is when it was published.
                retrieved_at=item.published,
                excerpt=f"{item.title} | {item.publisher}",
                extraction_validated=True,
                origin_key=f"publisher:{item.publisher.lower()}",
            )
        )
    if not dry_run:
        session.commit()
    return added


TAGS = [
    (r"AI|artificial intelligence|generative|agentic|LLM|copilot", "AI"),
    (r"acqui|buy(?:s|ing)? |merger|stake", "Acquisition"),
    (r"contract|deal|wins?|bags?|signs?|partner", "Deal"),
    (r"invest|funding|\$\d|billion|crore", "Investment"),
    (r"campus|centre|center|office|expan|facility|plant", "Expansion"),
    (r"launch|unveil|introduc|rolls? out|announce", "Launch"),
]


def plain_cards(pool: list[Item]) -> dict:
    """No model: the publisher's own headline, untouched, with a keyword tag.

    Nothing here is written by us, so there is nothing to check. The cost is no
    one-line summary and no judgement about whether the company is the actor.
    """
    cards = []
    for index, item in enumerate(pool[:MAX_CARDS]):
        tag = next((t for pattern, t in TAGS if re.search(pattern, item.title, re.I)), "News")
        title = item.title if len(item.title) <= 110 else item.title[:107].rstrip() + "..."
        cards.append({"index": index, "headline": title, "summary": title, "tag": tag})
    return {"cards": cards}


PUBLISHER_TAG = re.compile(r"\s*\[[^\]]+\]\s*$")


def select_cards(
    company: Company, items: list[Item], *, no_model: bool = False
) -> list[tuple[dict, Item]]:
    """Everything that decides WHICH cards a company gets. No database.

    News, tech and official stories are picked and written by the model, then
    checked against their own headline. Reddit posts are picked by rule and
    shown as their own title. Shared by the local run and the cloud export, so
    a card is the same card wherever it was made.
    """
    pool = candidates(company, items)
    chosen: list[tuple[dict, Item]] = []

    if pool:
        numbered = "\n".join(f"{i}. {item.title} [{item.publisher}]" for i, item in enumerate(pool))
        if no_model:
            result = llm.LLMResult(ok=True, data=plain_cards(pool))
        else:
            result = llm.get_llm().structured(
                job=llm.JOB_EXTRACTION,
                system=SYSTEM.format(n=MAX_CARDS),
                user=f"Company: {company.canonical_name}\n\nHeadlines:\n{numbered}",
                schema=SCHEMA,
                max_tokens=12000,
            )
        if not result.ok or not result.data:
            print(f"    model unavailable: {result.reason or 'no result'}")
        else:
            used_plain = no_model or result.model == ""
            for card in result.data.get("cards", [])[:MAX_CARDS]:
                index = card.get("index")
                order = list(range(len(pool)))
                if isinstance(index, int) and 0 <= index < len(order):
                    order.remove(index)
                    order.insert(0, index)  # the model's own pick first
                # The model often points at the wrong headline. A card belongs to the
                # one headline that supports every figure and name in it; if none
                # does, the card says more than any source and is dropped.
                match, reason = None, "no headline supports it"
                for i in order:
                    reason_i = None if used_plain else check_card(card, pool[i], company)
                    if reason_i is None:
                        match = pool[i]
                        break
                    if i == order[0]:
                        reason = reason_i
                if match is None:
                    print(f"    x dropped: {card.get('headline', '?')!r} - {reason}")
                    continue
                if any(match is other for _, other in chosen):
                    continue
                # Same story from another outlet: it shares the key figures.
                figures = _figures(match.title)
                if figures and any(
                    len(figures & _figures(o.title)) >= max(1, len(figures) // 2) for _, o in chosen
                ):
                    continue
                if sum(1 for _, o in chosen if o.publisher == match.publisher) >= MAX_PER_PUBLISHER:
                    continue
                # The list the model reads carries "[publisher]" tags; none belongs in a card.
                for field in ("headline", "summary"):
                    card[field] = PUBLISHER_TAG.sub("", card.get(field, "")).strip()
                chosen.append((card, match))

    # Reddit picks need no model, so they are added even when the model is down.
    for post in community_picks(company, items):
        title = post.title if len(post.title) <= 110 else post.title[:107].rstrip() + "..."
        chosen.append(({"headline": title, "summary": title, "tag": "Reddit"}, post))
    return chosen


def run_company(
    session: Session, company: Company, days: int, *, dry_run: bool, no_model: bool = False
) -> None:
    print(f"\n{company.canonical_name}")
    try:
        items, counts = gather(company.canonical_name, days, company)
    except Exception as exc:  # network, parse: report, never silently skip
        print(f"    feed failed: {exc}")
        return
    mix = ", ".join(f"{n} {k}" for k, n in counts.items() if n)
    print(f"    {len(items)} headlines ({mix})")

    chosen = select_cards(company, items, no_model=no_model)
    added = write_cards(session, company, chosen, dry_run=dry_run)
    if added == 0:
        print("    nothing new")
    if added and not dry_run:
        service.reverify_company(session, company.id)


# ---------------------------------------------------------------- cloud hand-off
#
# The cloud job cannot reach the database on your laptop, so it hands over a
# file instead: `--export` makes it (no database), `--import` loads it on the
# laptop. The file holds the finished cards, each with its source link, and
# nothing else.

COMPANIES_FILE = Path(__file__).resolve().parents[2] / "curation" / "news_companies.json"


def export_cards(path: Path, only: list[str] | None, days: int, no_model: bool) -> int:
    config = json.loads(COMPANIES_FILE.read_text(encoding="utf-8"))
    wanted = set(only) if only else None
    cards: list[dict] = []
    for entry in config:
        if wanted and entry["name"] not in wanted:
            continue
        # Never saved: a Company built only to carry its name and aliases.
        company = Company(
            canonical_name=entry["name"], aliases=entry.get("aliases", []),
            sector="", size_band="", hq="",
        )
        print(f"\n{company.canonical_name}")
        try:
            items, counts = gather(company.canonical_name, days, company)
        except Exception as exc:
            print(f"    feed failed: {exc}")
            continue
        print(f"    {len(items)} headlines ({', '.join(f'{n} {k}' for k, n in counts.items() if n)})")
        for card, item in select_cards(company, items, no_model=no_model):
            print(f"    + {card['headline']}  ({item.publisher}, {item.published:%d %b})")
            cards.append(
                {
                    "company": company.canonical_name,
                    "headline": card["headline"], "summary": card["summary"], "tag": card["tag"],
                    "kind": item.kind, "publisher": item.publisher, "title": item.title,
                    "url": item.link, "published": item.published.isoformat(),
                }
            )
    payload = {"generated_at": datetime.now(UTC).isoformat(), "days": days, "cards": cards}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nWrote {len(cards)} cards to {path}")
    return 0


def import_cards(session: Session, path: Path) -> int:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    added = skipped = 0
    touched: set = set()
    for entry in payload.get("cards", []):
        company = session.exec(
            select(Company).where(Company.canonical_name == entry["company"])
        ).first()
        if company is None:
            skipped += 1
            continue
        item = Item(
            title=entry["title"], link=entry["url"], publisher=entry["publisher"],
            published=datetime.fromisoformat(entry["published"]), kind=entry["kind"],
        )
        card = {k: entry[k] for k in ("headline", "summary", "tag")}
        # Quiet: write_cards prints one line per NEW card, nothing for known ones.
        if write_cards(session, company, [(card, item)], dry_run=False):
            added += 1
            touched.add(company.id)
    for company_id in touched:
        service.reverify_company(session, company_id)
    print(f"Imported {added} new cards ({skipped} skipped: company not in this database).")
    print(f"File made {payload.get('generated_at', '?')}.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--company", action="append", help="canonical name; repeatable")
    parser.add_argument("--days", type=int, default=14)
    parser.add_argument("--no-model", action="store_true", help="publisher headlines as cards")
    parser.add_argument("--dry-run", action="store_true", help="show cards, write nothing")
    parser.add_argument("--export", type=Path, metavar="FILE", help="cloud: write cards to FILE, no database")
    parser.add_argument("--import", dest="import_file", type=Path, metavar="FILE",
                        help="laptop: load cards from FILE into the database")
    args = parser.parse_args()

    _ = keys
    if args.import_file:
        with Session(engine) as session:
            return import_cards(session, args.import_file)

    no_model = args.no_model or not llm.is_available()
    if args.export:
        if no_model:
            # Plain headlines were never judged for relevance: do not ship them.
            print("No working model: refusing to export unjudged headlines.")
            return 1
        return export_cards(args.export, args.company, args.days, no_model=False)

    if no_model and not args.dry_run:
        # Without a model nothing judges whether the company is the one acting:
        # a first run wrote a marathon sponsorship and a candy-brand story as
        # "work". Plain headlines are for previewing the feed only.
        print("No working model: showing a preview only (use --dry-run). Nothing is written.")
        args.dry_run = True

    names = args.company or DEFAULT_COMPANIES
    with Session(engine) as session:
        for name in names:
            company = session.exec(select(Company).where(Company.canonical_name == name)).first()
            if company is None:
                print(f"\n{name}: not in the database")
                continue
            run_company(session, company, args.days, dry_run=args.dry_run, no_model=no_model)
    cutoff = datetime.now(UTC) - timedelta(days=CARD_TTL_DAYS)
    print(f"\nCards older than {cutoff:%d %b} stop showing on their own.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
