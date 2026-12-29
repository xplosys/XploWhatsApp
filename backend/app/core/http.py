"""Shared outbound HTTP connections.

Opening a new HTTPS connection to Meta or an AI provider costs a TCP and TLS
handshake, a few hundred milliseconds from our servers, on every customer message.
Clients built with `pooled_transport()` share one keep-alive pool per event loop
(each worker process and the API keep one long-lived loop), so the next request to
the same host reuses a warm connection. Closing such a client leaves the pool open.
"""

from __future__ import annotations

import asyncio
import weakref

import httpx

# Customers reply minutes apart, so keep idle connections longer than httpx's 5 s.
# A connection the server closed meanwhile is dropped and replaced on the next request.
KEEPALIVE_SECONDS = 120.0

_pools: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, httpx.AsyncHTTPTransport] = (
    weakref.WeakKeyDictionary()
)


class _SharedTransport(httpx.AsyncBaseTransport):
    """Sends through the loop's shared pool; closing the client does not close it."""

    def __init__(self, pool: httpx.AsyncHTTPTransport) -> None:
        self._pool = pool

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        return await self._pool.handle_async_request(request)

    async def aclose(self) -> None:
        return None


def pooled_transport() -> httpx.AsyncBaseTransport | None:
    """None outside an event loop: the client then opens its own connections."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return None
    pool = _pools.get(loop)
    if pool is None:
        pool = httpx.AsyncHTTPTransport(
            limits=httpx.Limits(
                max_connections=100, max_keepalive_connections=20, keepalive_expiry=KEEPALIVE_SECONDS
            )
        )
        _pools[loop] = pool
    return _SharedTransport(pool)
