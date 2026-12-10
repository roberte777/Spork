from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from tests.utils.fixture_schemas import TestUser
from tests.utils.mcp import create_api_token, mcp_test_client
from tests.utils.oauth import BASE_URL


@pytest.fixture(scope="module")
def mcp_client() -> Generator[TestClient]:
    """/mcp with OAuth available at https://spork.example.com."""
    with mcp_test_client(BASE_URL) as client:
        yield client


@pytest.fixture(scope="module")
def api_token(api_client: TestClient, unique_user: TestUser) -> str:
    """An API token for `unique_user`."""
    return create_api_token(api_client, unique_user, "claude-code")[1]
