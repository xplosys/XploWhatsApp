"""Async runtime for Celery workers.

Celery tasks are synchronous. Each worker process keeps one long-lived asyncio
event loop, so async SQLAlchemy engines and HTTP clients are reused across tasks
instead of being rebuilt per task.
"""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Coroutine
from typing import Any

import structlog

_loop: asyncio.AbstractEventLoop | None = None
_lock = threading.Lock()


def _get_loop() -> asyncio.AbstractEventLoop:
    global _loop
    with _lock:
        if _loop is None or _loop.is_closed():
            _loop = asyncio.new_event_loop()
        return _loop


def run_async[T](coro: Coroutine[Any, Any, T]) -> T:
    return _get_loop().run_until_complete(_then_drain(coro))


async def _then_drain[T](coro: Coroutine[Any, Any, T]) -> T:
    """Run the task, then wait for the jobs it handed to Celery after its commits.
    Otherwise the loop stops with them pending, and a reply queued by the task is
    only published when this process runs its next task."""
    from app.db.session import drain_after_commit

    try:
        return await coro
    finally:
        await drain_after_commit()


async def warm_up() -> None:
    """Connect to the database and Redis before the first task. Best effort: a failure
    here only means the first task connects as usual."""
    from sqlalchemy import text

    from app.core.redis import get_redis
    from app.db.session import get_app_engine

    async def connect() -> None:
        async with get_app_engine().connect() as conn:
            await conn.execute(text("SELECT 1"))
        await get_redis().ping()

    try:
        async with asyncio.timeout(2.0):
            await connect()
    except Exception as exc:
        structlog.get_logger(__name__).warning("worker_warm_up_failed", error=f"{type(exc).__name__}: {exc}")


def reset_loop() -> None:
    """Called after fork so each child process gets its own loop and engines."""
    global _loop
    from app.core.redis import get_redis
    from app.db.session import get_admin_engine, get_admin_sessionmaker, get_app_engine, get_app_sessionmaker

    for cached in (get_app_engine, get_admin_engine, get_app_sessionmaker, get_admin_sessionmaker, get_redis):
        cached.cache_clear()
    _loop = None
