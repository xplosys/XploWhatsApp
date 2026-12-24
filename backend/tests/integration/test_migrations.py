from __future__ import annotations

import asyncio

from tests.conftest import run_alembic


async def test_migrations_roundtrip_and_match_models(database) -> None:  # type: ignore[no-untyped-def]
    from app.cli import _seed_plans
    from app.db.session import dispose_engines

    await dispose_engines()  # release pooled connections before dropping tables
    await asyncio.to_thread(run_alembic, "downgrade", "base")
    await asyncio.to_thread(run_alembic, "upgrade", "head")
    # Fails if a model changed without a migration.
    await asyncio.to_thread(run_alembic, "check")
    await _seed_plans()


async def test_existing_businesses_get_30_day_retention(register, su_conn) -> None:  # type: ignore[no-untyped-def]
    """0009 gives every business without a retention period 30 days, through RLS."""
    from app.db.session import dispose_engines

    await register("owner@before.in", "Before Clinic")
    await su_conn.execute("UPDATE tenants SET message_retention_days = NULL")
    await su_conn.execute("UPDATE tenants SET message_retention_days = 90 WHERE name = 'Before Clinic'")
    await register("owner@null.in", "Null Clinic")
    await su_conn.execute("UPDATE tenants SET message_retention_days = NULL WHERE name = 'Null Clinic'")
    await dispose_engines()
    await asyncio.to_thread(run_alembic, "downgrade", "0008")
    await asyncio.to_thread(run_alembic, "upgrade", "head")
    rows = dict(await su_conn.fetch("SELECT name, message_retention_days FROM tenants"))
    assert rows == {"Before Clinic": 90, "Null Clinic": 30}
    forced = await su_conn.fetchval("SELECT relforcerowsecurity FROM pg_class WHERE relname = 'tenants'")
    assert forced is True
