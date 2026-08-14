"""Additive schema repair — the thing that stops "pull, then 500".

`create_all()` never alters a table that already exists, so every field added
to a model breaks every existing dev.db until someone re-seeds. Re-seeding
costs a developer their local data and costs whoever added the field a support
message, and neither is a reasonable price for an additive change.

These tests build a database with the OLD table shape, then assert the app
repairs it on startup.
"""

from __future__ import annotations

import uuid

from sqlalchemy import inspect, text
from sqlmodel import Session, SQLModel, create_engine, select

from backend_M15_Company_Guider.models import Company, TalkingPoint
from backend_M15_Company_Guider.schema import ensure_schema

#: The m15_talking_point of an earlier commit: no prompt_claim_id, no stance,
#: no avoid_*, no generated_*. Exactly what a colleague's dev.db holds.
OLD_TALKING_POINT = """
CREATE TABLE m15_talking_point (
    id VARCHAR NOT NULL PRIMARY KEY,
    company_id VARCHAR NOT NULL,
    drive_variant_id VARCHAR,
    prompt VARCHAR NOT NULL,
    suggested_angle VARCHAR NOT NULL,
    grounding_claim_ids JSON,
    likely_followups JSON,
    freshest_grounding_at DATETIME NOT NULL
)
"""


def _old_database(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    SQLModel.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE m15_talking_point"))
        connection.execute(text(OLD_TALKING_POINT))
    return engine


def test_missing_columns_are_added(tmp_path):
    engine = _old_database(tmp_path)

    before = {c["name"] for c in inspect(engine).get_columns("m15_talking_point")}
    assert "prompt_claim_id" not in before

    changes = ensure_schema(engine)

    after = {c["name"] for c in inspect(engine).get_columns("m15_talking_point")}
    assert {"prompt_claim_id", "stance", "avoid_text", "generated_by"} <= after
    assert "m15_talking_point.prompt_claim_id" in changes


def test_the_query_that_500d_now_works(tmp_path):
    """The exact failure: SELECT over a model that gained a column."""
    engine = _old_database(tmp_path)
    company_id = uuid.uuid4()

    with Session(engine) as session:
        session.add(Company(id=company_id, canonical_name="Zoho"))
        session.commit()
        session.execute(
            text(
                "INSERT INTO m15_talking_point "
                "(id, company_id, prompt, suggested_angle, grounding_claim_ids,"
                " likely_followups, freshest_grounding_at) "
                "VALUES (:id, :cid, 'Why us?', 'Lead with the platform.',"
                " '[]', '[]', '2026-08-01T00:00:00')"
            ),
            # Dashless hex: that is how SQLModel stores a UUID in SQLite.
            {"id": uuid.uuid4().hex, "cid": company_id.hex},
        )
        session.commit()

    ensure_schema(engine)

    with Session(engine) as session:
        rows = list(
            session.exec(select(TalkingPoint).where(TalkingPoint.company_id == company_id))
        )
    assert len(rows) == 1
    assert rows[0].prompt == "Why us?"


def test_existing_rows_get_the_model_default(tmp_path):
    """A row written before the column existed must not read back as None.

    `stance` decides whether a talking point renders as a verified fact or as
    "Company says" (AC-15.7). A NULL there is not a cosmetic gap.
    """
    engine = _old_database(tmp_path)
    company_id = uuid.uuid4()

    with Session(engine) as session:
        session.add(Company(id=company_id, canonical_name="Zoho"))
        session.commit()
        session.execute(
            text(
                "INSERT INTO m15_talking_point "
                "(id, company_id, prompt, suggested_angle, grounding_claim_ids,"
                " likely_followups, freshest_grounding_at) "
                "VALUES (:id, :cid, 'Why us?', 'Lead.', '[]', '[]',"
                " '2026-08-01T00:00:00')"
            ),
            # Dashless hex: that is how SQLModel stores a UUID in SQLite.
            {"id": uuid.uuid4().hex, "cid": company_id.hex},
        )
        session.commit()

    ensure_schema(engine)

    with Session(engine) as session:
        row = session.exec(select(TalkingPoint)).first()
    assert row.stance is not None
    assert row.generated_by is not None


def test_json_list_columns_are_backfilled_not_left_null(tmp_path):
    """The bug this cost a 500 for.

    `avoid_grounding_claim_ids: list[str] = Field(default_factory=list,
    sa_column=Column(JSON))` puts its default on the PYDANTIC field and hands
    SQLAlchemy a bare `Column(JSON)`. Reading only the SQLAlchemy side finds no
    default, adds the column as NULL, and the renderer iterates NULL.
    """
    engine = _old_database(tmp_path)
    company_id = uuid.uuid4()

    with Session(engine) as session:
        session.add(Company(id=company_id, canonical_name="Zoho"))
        session.commit()
        session.execute(
            text(
                "INSERT INTO m15_talking_point "
                "(id, company_id, prompt, suggested_angle, grounding_claim_ids,"
                " likely_followups, freshest_grounding_at) "
                "VALUES (:id, :cid, 'Why us?', 'Lead.', '[]', '[]',"
                " '2026-08-01T00:00:00')"
            ),
            # Dashless hex: that is how SQLModel stores a UUID in SQLite.
            {"id": uuid.uuid4().hex, "cid": company_id.hex},
        )
        session.commit()

    ensure_schema(engine)

    with Session(engine) as session:
        row = session.exec(select(TalkingPoint)).first()
    assert row.avoid_grounding_claim_ids == []


def test_a_null_list_still_cannot_500_a_page(tmp_path):
    """Belt and braces: the renderer tolerates NULL even if repair missed it.

    A row from an older schema is missing data, not a reason to fail the page.
    """
    from datetime import UTC, datetime

    from backend_M15_Company_Guider.assembly import render_talking_points

    point = TalkingPoint(
        company_id=uuid.uuid4(),
        prompt="Why us?",
        suggested_angle="Lead with the platform.",
        grounding_claim_ids=[],
    )
    point.avoid_grounding_claim_ids = None
    point.grounding_claim_ids = None

    assert render_talking_points([point], {}, datetime.now(UTC)) == []


def test_repair_is_idempotent(tmp_path):
    engine = _old_database(tmp_path)
    assert ensure_schema(engine)
    assert ensure_schema(engine) == []


def test_new_tables_are_left_to_create_all(tmp_path):
    """Repair adds columns. Creating tables is create_all's job, and doing
    both here would be two mechanisms for one outcome."""
    engine = create_engine(f"sqlite:///{tmp_path / 'empty.db'}")
    assert ensure_schema(engine) == []


def test_nothing_is_dropped_or_retyped(tmp_path):
    """Additive only. Everything else loses data, and this repo's contract is
    additive anyway - five modules read the page response."""
    engine = _old_database(tmp_path)
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE m15_company ADD COLUMN legacy_note VARCHAR"))

    ensure_schema(engine)

    columns = {c["name"] for c in inspect(engine).get_columns("m15_company")}
    assert "legacy_note" in columns, "repair must never remove a column it does not know about"
