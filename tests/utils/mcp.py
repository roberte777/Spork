from collections.abc import Generator
from contextlib import contextmanager
from itertools import count
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.responses import Response

from spork.core.config import get_app_settings
from tests.utils import api_routes
from tests.utils.fixture_schemas import TestUser

MCP_HEADERS = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}

_request_ids = count(1)


def build_mcp_app() -> FastAPI:
    """A fresh app assembled by spork.app.api_routers, whose lifespan runs the MCP session manager as
    spork.app's does. Use it inside a TestClient context so the lifespan runs."""
    from spork.app import api_routers
    from spork.mcp_server.server import mcp_session_manager

    app = FastAPI(lifespan=mcp_session_manager)
    api_routers(app, serve_spa=False)
    return app


@contextmanager
def mcp_test_client(base_url: str) -> Generator[TestClient]:
    """
    A client for an app with BASE_URL set to `base_url`, which decides whether OAuth is available. BASE_URL stays
    patched while the client is in use, since tool results build UI links from it.
    """
    settings = get_app_settings()
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(settings, "BASE_URL", base_url)
        with TestClient(build_mcp_app()) as client:
            yield client


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def create_api_token(api_client: TestClient, user: TestUser, name: str) -> tuple[int, str]:
    """Creates an API token for the user, returning its id and the raw token."""
    response = api_client.post(api_routes.users_api_tokens, json={"name": name}, headers=user.token)
    assert response.status_code == 201, response.text
    body = response.json()
    return body["id"], body["token"]


def rpc(client: TestClient, token: str | None, method: str, params: dict[str, Any] | None = None) -> Response:
    """Posts one JSON-RPC request to /mcp."""
    headers = MCP_HEADERS | (bearer(token) if token else {})
    body: dict[str, Any] = {"jsonrpc": "2.0", "id": next(_request_ids), "method": method}
    if params is not None:
        body["params"] = params
    return client.post("/mcp", json=body, headers=headers)


def rpc_result(client: TestClient, token: str, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    response = rpc(client, token, method, params)
    assert response.status_code == 200, response.text
    body = response.json()
    assert "error" not in body, body
    return body["result"]


def initialize(client: TestClient, token: str) -> dict[str, Any]:
    return rpc_result(
        client,
        token,
        "initialize",
        {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "spork-tests", "version": "1.0"},
        },
    )


def list_tools(client: TestClient, token: str) -> list[dict[str, Any]]:
    return rpc_result(client, token, "tools/list", {})["tools"]


def call_tool(client: TestClient, token: str, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    """Calls a tool, returning its raw result (`structuredContent`, `content`, `isError`)."""
    return rpc_result(client, token, "tools/call", {"name": name, "arguments": arguments or {}})


def tool_data(client: TestClient, token: str, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    """Calls a tool that must succeed, returning its structured content."""
    result = call_tool(client, token, name, arguments)
    assert not result.get("isError"), result
    return result["structuredContent"]


def tool_error(client: TestClient, token: str, name: str, arguments: dict[str, Any] | None = None) -> str:
    """Calls a tool that must fail, returning the error message."""
    result = call_tool(client, token, name, arguments)
    assert result.get("isError"), result
    return result["content"][0]["text"]
