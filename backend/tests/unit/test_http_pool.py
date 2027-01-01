from __future__ import annotations

import asyncio

import httpx

from app.core.http import pooled_transport


async def test_clients_share_warm_connections() -> None:
    """Two clients, one after the other (like two customer messages), reuse one connection,
    and closing the first client does not close it."""
    connections = 0

    async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        nonlocal connections
        connections += 1
        try:
            while await reader.readuntil(b"\r\n\r\n"):
                writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
                await writer.drain()
        except (asyncio.IncompleteReadError, ConnectionError):
            writer.close()

    server = await asyncio.start_server(handle, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    try:
        for _ in range(3):
            async with httpx.AsyncClient(transport=pooled_transport()) as client:
                response = await client.get(f"http://127.0.0.1:{port}/")
                assert response.text == "ok"
        assert connections == 1
    finally:
        server.close()


def test_no_shared_pool_outside_an_event_loop() -> None:
    assert pooled_transport() is None
