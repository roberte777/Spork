import pytest
from starlette.types import Receive, Scope, Send

from spork.mcp_server.oauth.routes import RegistrationRateLimit


class Clock:
    def __init__(self) -> None:
        self.now = 1_000 * 3600.0

    def __call__(self) -> float:
        return self.now


async def _ok(scope: Scope, receive: Receive, send: Send) -> None:
    await send({"type": "http.response.start", "status": 201, "headers": []})
    await send({"type": "http.response.body", "body": b""})


async def status(limit: RegistrationRateLimit, address: str, method: str = "POST") -> int:
    sent: list[dict] = []

    async def send(message: dict) -> None:
        sent.append(message)

    async def receive() -> dict:
        return {"type": "http.request", "body": b"", "more_body": False}

    scope = {"type": "http", "method": method, "client": (address, 1234), "headers": [], "path": "/register"}
    await limit(scope, receive, send)  # type: ignore[arg-type]
    return sent[0]["status"]


@pytest.mark.asyncio
async def test_limits_each_address_separately():
    limit = RegistrationRateLimit(_ok, limit=2, clock=Clock())

    assert [await status(limit, "10.0.0.1") for _ in range(3)] == [201, 201, 429]
    assert await status(limit, "10.0.0.2") == 201


@pytest.mark.asyncio
async def test_resets_on_the_hour():
    clock = Clock()
    limit = RegistrationRateLimit(_ok, limit=1, clock=clock)

    assert await status(limit, "10.0.0.1") == 201
    assert await status(limit, "10.0.0.1") == 429
    clock.now += 3600
    assert await status(limit, "10.0.0.1") == 201


@pytest.mark.asyncio
async def test_preflight_is_not_counted():
    limit = RegistrationRateLimit(_ok, limit=1, clock=Clock())

    assert await status(limit, "10.0.0.1", method="OPTIONS") == 201
    assert await status(limit, "10.0.0.1", method="OPTIONS") == 201
    assert await status(limit, "10.0.0.1") == 201
