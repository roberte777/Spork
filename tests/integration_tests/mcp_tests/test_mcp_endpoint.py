from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from tests.utils import api_routes
from tests.utils.factories import random_string
from tests.utils.fixture_schemas import TestUser
from tests.utils.mcp import create_api_token, initialize, mcp_test_client, rpc, tool_data
from tests.utils.oauth import BASE_URL, connect


@pytest.fixture(scope="module")
def lan_mcp_client() -> Generator[TestClient]:
    """BASE_URL over plain HTTP on a LAN address, so OAuth is unavailable."""
    with mcp_test_client("http://192.168.1.10:9000") as client:
        yield client


def shopping_list_names(client: TestClient, token: str) -> set[str]:
    return {item["name"] for item in tool_data(client, token, "list_shopping_lists", {"per_page": 100})["items"]}


def create_shopping_list(api_client: TestClient, user: TestUser) -> str:
    name = random_string()
    response = api_client.post(api_routes.households_shopping_lists, json={"name": name}, headers=user.token)
    assert response.status_code == 201, response.text
    return name


def test_initialize_with_api_token(mcp_client: TestClient, api_token: str):
    result = initialize(mcp_client, api_token)

    assert result["serverInfo"]["name"] == "Spork"
    assert "tools" in result["capabilities"]


def test_api_token_runs_as_its_user(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser, g2_user: TestUser
):
    own_list = create_shopping_list(api_client, unique_user)
    other_list = create_shopping_list(api_client, g2_user)

    names = shopping_list_names(mcp_client, api_token)
    assert own_list in names
    assert other_list not in names


def test_oauth_access_token_runs_as_the_approving_user(
    mcp_client: TestClient, api_client: TestClient, unique_user: TestUser, g2_user: TestUser
):
    own_list = create_shopping_list(api_client, unique_user)
    other_list = create_shopping_list(api_client, g2_user)
    _, tokens = connect(mcp_client, unique_user)

    initialize(mcp_client, tokens["access_token"])
    names = shopping_list_names(mcp_client, tokens["access_token"])
    assert own_list in names
    assert other_list not in names


def test_no_token_points_to_resource_metadata(mcp_client: TestClient):
    response = rpc(mcp_client, None, "tools/list", {})

    assert response.status_code == 401
    assert (
        f'resource_metadata="{BASE_URL}/.well-known/oauth-protected-resource/mcp"'
        in (response.headers["www-authenticate"])
    )


def test_session_cookie_alone_is_rejected(mcp_client: TestClient, unique_user: TestUser):
    session_token = unique_user.token["Authorization"].removeprefix("Bearer ")
    mcp_client.cookies.set("spork.access_token", session_token)
    try:
        response = rpc(mcp_client, None, "tools/list", {})
    finally:
        mcp_client.cookies.clear()

    assert response.status_code == 401


def test_session_token_as_bearer_is_rejected(mcp_client: TestClient, unique_user: TestUser):
    # Only API tokens and OAuth access tokens are accepted, not the browser session's JWT
    session_token = unique_user.token["Authorization"].removeprefix("Bearer ")

    assert rpc(mcp_client, session_token, "tools/list", {}).status_code == 401


def test_deleted_api_token_is_rejected(mcp_client: TestClient, api_client: TestClient, unique_user: TestUser):
    token_id, token = create_api_token(api_client, unique_user, "short-lived")
    assert rpc(mcp_client, token, "tools/list", {}).status_code == 200

    response = api_client.delete(api_routes.users_api_tokens_token_id(token_id), headers=unique_user.token)
    assert response.status_code == 200

    assert rpc(mcp_client, token, "tools/list", {}).status_code == 401


def test_made_up_token_is_rejected(mcp_client: TestClient):
    assert rpc(mcp_client, "spk_oat_not-a-real-token", "tools/list", {}).status_code == 401


def test_api_token_works_without_oauth(lan_mcp_client: TestClient, api_token: str):
    result = initialize(lan_mcp_client, api_token)
    assert result["serverInfo"]["name"] == "Spork"


def test_no_token_without_oauth_names_no_metadata(lan_mcp_client: TestClient):
    response = rpc(lan_mcp_client, None, "tools/list", {})

    assert response.status_code == 401
    assert "resource_metadata" not in response.headers["www-authenticate"]


def test_oauth_token_is_rejected_without_oauth(
    mcp_client: TestClient, lan_mcp_client: TestClient, unique_user: TestUser
):
    _, tokens = connect(mcp_client, unique_user)

    assert rpc(lan_mcp_client, tokens["access_token"], "tools/list", {}).status_code == 401


def test_requests_spread_across_workers(api_token: str):
    """Stateless: initialize on one worker and call a tool on another, sharing nothing but the database."""
    with mcp_test_client(BASE_URL) as worker_1, mcp_test_client(BASE_URL) as worker_2:
        initialize(worker_1, api_token)
        tool_data(worker_2, api_token, "list_tags")
