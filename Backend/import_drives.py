"""Import the placement cell's real drive postings (DATA_repo, 80 files).

    python import_drives.py DATA_DIR --dry-run          # parse + report, write nothing
    python import_drives.py DATA_DIR                    # M15: companies + drive variants
    python import_drives.py DATA_DIR --m02 http://localhost:8102
                                                         # ...and parse each JD in M02

Two destinations, one source:

* **M15** gets a `Company` and a `DriveVariant` per posting, so "Practise for
  Bosch's drive" has a drive to name. Written through the same SQLModel layer
  `seed.py` uses; **idempotent** — a company is matched on its canonical name,
  a variant on (company, name), so a second run adds nothing.
* **M02** gets the posting text through its public `POST /v1/jds/parse`, so the
  80 postings are parsed by the real pipeline rather than by anything here.
  Skipped unless `--m02` is given, because M02 may not be running.

The parser here is deliberately dumb: the portal export is a fixed template, and
every field it cannot find stays empty rather than guessed. The `--dry-run`
report counts what was missed per field so the gap is visible, not silent.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path

_FILE_PREFIX = re.compile(r"^(?:p\d+-)?\d+\s+")
_LABELS = {
    "Pan India", "Dream", "Super Dream", "Core", "Mass", "On Campus", "Off Campus",
    "Intern Leads to Full Time", "Female & Male", "Male", "Female",
}


@dataclass
class Posting:
    source_file: str
    company: str = ""
    title: str = ""
    role: str = ""
    batch: str = ""
    ctc_lpa: float | None = None
    stipend_per_month: int | None = None
    mode: str = ""
    skills: list[str] = field(default_factory=list)
    text: str = ""
    missing: list[str] = field(default_factory=list)


def _inr(raw: str) -> int | None:
    digits = re.sub(r"[^\d]", "", raw)
    return int(digits) if digits else None


def parse(path: Path) -> Posting:
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = [ln.strip() for ln in text.splitlines()]
    nonblank = [ln for ln in lines if ln]
    p = Posting(source_file=path.name, text=text.strip())

    # Line 1 is "Company | Posting title".
    if nonblank and "|" in nonblank[0]:
        company, _, title = nonblank[0].partition("|")
        p.company, p.title = company.strip(), title.strip()
    else:
        stem = _FILE_PREFIX.sub("", path.stem)
        p.company, _, p.title = (s.strip() for s in stem.partition(" _ "))

    def after(label: str) -> str:
        for i, ln in enumerate(lines):
            if ln == label:
                for nxt in lines[i + 1 :]:
                    if nxt:
                        return nxt
        return ""

    role = after("Job Role")
    # The portal prints a dash for "not given"; a dash is not a role.
    p.role = "" if re.fullmatch(r"[\W_]*", role) or role.startswith("Job & Internship") else role
    p.company = p.company.strip(" '\"")
    ctc = re.search(r"₹\s*([\d,]+)\s*\n?\s*CTC", text) or re.search(r"₹\s*([\d,]+)\s+CTC", text)
    if ctc and (v := _inr(ctc.group(1))):
        p.ctc_lpa = round(v / 100_000, 2)
    stipend = re.search(r"₹\s*([\d,]+)\s*\n?\s*Internship Stipend", text)
    if stipend:
        p.stipend_per_month = _inr(stipend.group(1))
    p.mode = after("Mode")
    batch = re.search(r"\b(20\d\d)\b\s*\n\s*Criteria", text) or re.search(
        r"\b(20[2-3]\d)\s*POB", text
    )
    p.batch = batch.group(1) if batch else ""

    # "Skills Required" runs until the next section heading.
    if "Skills Required" in lines:
        start = lines.index("Skills Required") + 1
        for ln in lines[start:]:
            if not ln:
                continue
            if ln.startswith("About ") or ln in {"Website", "Hiring Process", "Notices"}:
                break
            if ln in _LABELS:
                continue
            p.skills.append(ln)

    for name in ("company", "role", "ctc_lpa", "skills"):
        if not getattr(p, name):
            p.missing.append(name)
    return p


def load_all(directory: Path) -> list[Posting]:
    return [parse(f) for f in sorted(directory.glob("*.txt"))]


def report(postings: list[Posting]) -> None:
    companies = {p.company.casefold() for p in postings if p.company}
    print(f"{len(postings)} postings · {len(companies)} companies")
    for name in ("company", "role", "ctc_lpa", "skills"):
        n = sum(name in p.missing for p in postings)
        print(f"  missing {name:<9} {n}")
    for p in postings:
        flag = f"  !! missing {','.join(p.missing)}" if p.missing else ""
        print(f"  {p.company[:34]:<34} | {p.role[:38]:<38} | "
              f"{p.ctc_lpa if p.ctc_lpa is not None else '-':>6} LPA{flag}")


def archetype_for(p: Posting) -> str:
    """M02's own archetype id for this posting, or "" when it is not confident.

    M15's `role_archetype` has to be a spelling M02 resolves (`same_archetype`),
    or "Practise for X's drive" stops at "we know the drive but not the role".
    Using M02's matcher here keeps one vocabulary instead of a third table.
    """
    try:
        from backend_M02_JD_Parser.archetypes import match
    except ImportError as exc:  # M02 not on the path: say so, never write raw text
        raise SystemExit(
            "M02 is not importable, so role archetypes cannot be resolved. "
            "Put jd-parser-coverage/Backend first on PYTHONPATH. " + str(exc)
        ) from exc
    found, _score = match(p.role or p.title, p.text[:3000])
    return found.id if found is not None else ""


def import_m15(postings: list[Posting]) -> tuple[int, int]:
    from ai_core.db import engine  # imported late: --dry-run needs no platform
    from sqlmodel import Session, SQLModel, select

    from backend_M15_Company_Guider.models import Company, DriveVariant

    SQLModel.metadata.create_all(engine)
    made_c = made_v = 0
    with Session(engine) as session:
        for p in postings:
            if not p.company:
                continue
            company = next(
                (c for c in session.exec(select(Company)).all()
                 if c.canonical_name.casefold() == p.company.casefold()),
                None,
            )
            if company is None:
                company = Company(canonical_name=p.company)
                session.add(company)
                session.commit()
                session.refresh(company)
                made_c += 1
            name = p.title or p.role or "General drive"
            archetype = archetype_for(p)
            exists = session.exec(
                select(DriveVariant).where(
                    DriveVariant.company_id == company.id, DriveVariant.name == name
                )
            ).first()
            if exists is not None and exists.role_archetype != archetype:
                exists.role_archetype = archetype
                session.add(exists)
                session.commit()
            if exists is None:
                session.add(
                    DriveVariant(
                        company_id=company.id,
                        name=name,
                        role_archetype=archetype,
                        typical_package_lpa=p.ctc_lpa,
                    )
                )
                session.commit()
                made_v += 1
    return made_c, made_v


def push_m02(postings: list[Posting], base: str) -> tuple[int, list[str]]:
    ok, failed = 0, []
    for p in postings:
        body = json.dumps(
            {"company_name": p.company, "role_title": p.role or p.title, "raw_text": p.text}
        ).encode()
        req = urllib.request.Request(
            f"{base.rstrip('/')}/v1/jds/parse",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:  # noqa: S310
                ok += resp.status in (200, 201)
        except (urllib.error.URLError, TimeoutError) as exc:
            failed.append(f"{p.source_file}: {exc}")
    return ok, failed


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("data_dir", type=Path)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--m02", help="M02 base URL, e.g. http://localhost:8102")
    ap.add_argument("--json", type=Path, help="also write the parsed postings here")
    args = ap.parse_args(argv)

    postings = load_all(args.data_dir)
    if not postings:
        print(f"no .txt files in {args.data_dir}", file=sys.stderr)
        return 2
    report(postings)
    if args.json:
        args.json.write_text(
            json.dumps([asdict(p) for p in postings], ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
    if args.dry_run:
        return 0

    c, v = import_m15(postings)
    print(f"M15: +{c} companies, +{v} drive variants")
    if args.m02:
        ok, failed = push_m02(postings, args.m02)
        print(f"M02: {ok}/{len(postings)} parsed")
        for line in failed:
            print("  FAILED", line)
        return 1 if failed else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
