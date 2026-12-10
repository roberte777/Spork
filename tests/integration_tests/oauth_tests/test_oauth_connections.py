from datetime import UTC, datetime

from fastapi.testclient import TestClient

from tests.utils import api_routes
from tests.utils.factories import random_string
from tests.utils.fixture_schemas import TestUser
from tests.utils.oauth import access_token_works, connect, grant_client_ids, refresh


def _connections(client: TestClient, user: TestUser) -> list[dict]:
    response = client.get("/api/oauth/connections", headers=user.token)
    assert response.status_code == 200
    return response.json()


def test_connections_list_approved_clients(oauth_client: TestClient, unique_user_fn_scoped: TestUser):
    user = unique_user_fn_scoped
    before = datetime.now(UTC)
    _, tokens = connect(oauth_client, user, name="Claude")

    # Until a token is used, the app has no last use
    [connection] = _connections(oauth_client, user)
    assert connection["clientName"] == "Claude"
    assert datetime.fromisoformat(connection["approvedAt"]) >= before.replace(microsecond=0)
    assert connection["lastUsedAt"] is None

    assert access_token_works(tokens["access_token"])
    [connection] = _connections(oauth_client, user)
    assert datetime.fromisoformat(connection["lastUsedAt"]) >= before.replace(microsecond=0)


def test_users_only_see_their_own_connections(oauth_client: TestClient, user_tuple: list[TestUser]):
    first, second = user_tuple
    first_name, second_name = random_string(), random_string()
    connect(oauth_client, first, name=first_name)
    connect(oauth_client, second, name=second_name)

    first_names = [c["clientName"] for c in _connections(oauth_client, first)]
    second_names = [c["clientName"] for c in _connections(oauth_client, second)]
    assert first_name in first_names and second_name not in first_names
    assert second_name in second_names and first_name not in second_names


def test_revoke_connection(oauth_client: TestClient, unique_user_fn_scoped: TestUser):
    user = unique_user_fn_scoped
    registered, tokens = connect(oauth_client, user)
    [connection] = _connections(oauth_client, user)

    response = oauth_client.delete(f"/api/oauth/connections/{connection['id']}", headers=user.token)
    assert response.status_code == 200
    assert response.json()["clientName"] == "Claude"

    assert _connections(oauth_client, user) == []
    assert not access_token_works(tokens["access_token"])
    response = refresh(oauth_client, registered, tokens["refresh_token"])
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_grant"


def test_cannot_revoke_another_users_connection(oauth_client: TestClient, user_tuple: list[TestUser]):
    owner, other = user_tuple
    name = random_string()
    _, tokens = connect(oauth_client, owner, name=name)
    [connection] = [c for c in _connections(oauth_client, owner) if c["clientName"] == name]

    response = oauth_client.delete(f"/api/oauth/connections/{connection['id']}", headers=other.token)
    assert response.status_code == 404

    assert connection["id"] in [c["id"] for c in _connections(oauth_client, owner)]
    assert access_token_works(tokens["access_token"])


def test_password_change_revokes_tokens_but_keeps_the_grant(oauth_client: TestClient, unique_user_fn_scoped: TestUser):
    user = unique_user_fn_scoped
    registered, tokens = connect(oauth_client, user)
    assert access_token_works(tokens["access_token"])

    response = oauth_client.put(
        api_routes.users_password,
        json={"currentPassword": user.password, "newPassword": "a-new-password-123"},
        headers=user.token,
    )
    assert response.status_code == 200, response.text

    assert not access_token_works(tokens["access_token"])
    response = refresh(oauth_client, registered, tokens["refresh_token"])
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_grant"

    # The app stays in Connected apps and only has to sign in again
    assert grant_client_ids(user) == [registered.client_id]
