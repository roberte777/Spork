from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient

from spork.core.config import get_app_settings
from spork.core.security.tokens import ALGORITHM
from tests.utils.fixture_schemas import TestUser
from tests.utils.oauth import (
    BASE_URL,
    REDIRECT_URI,
    Pkce,
    RegisteredClient,
    access_token_works,
    approve,
    authorize_code,
    connect,
    exchange_code,
    grant_client_ids,
    query_params,
    refresh,
    register_client,
    request_token_from,
    revoke,
    start_authorization,
)

# ================================================================
# Approval requests


def test_authorize_redirects_to_the_approval_page(oauth_client: TestClient):
    registered = register_client(oauth_client)
    response = start_authorization(oauth_client, registered, Pkce.new())

    assert response.status_code == 302
    assert response.headers["location"].startswith(f"{BASE_URL}/oauth/consent?request=")


def test_request_details(oauth_client: TestClient, unique_user: TestUser):
    registered = register_client(oauth_client, name="Claude")
    request_token = request_token_from(start_authorization(oauth_client, registered, Pkce.new()))

    response = oauth_client.get(f"/api/oauth/requests/{request_token}", headers=unique_user.token)
    assert response.status_code == 200
    assert response.json() == {"clientName": "Claude", "redirectHost": "client.example.com"}


def test_request_needs_a_signed_in_user(oauth_client: TestClient):
    registered = register_client(oauth_client)
    request_token = request_token_from(start_authorization(oauth_client, registered, Pkce.new()))

    assert oauth_client.get(f"/api/oauth/requests/{request_token}").status_code == 401
    assert oauth_client.post(f"/api/oauth/requests/{request_token}", json={"approve": True}).status_code == 401


def test_allow_returns_a_code_and_the_state(oauth_client: TestClient, unique_user: TestUser):
    registered = register_client(oauth_client)
    request_token = request_token_from(start_authorization(oauth_client, registered, Pkce.new(), state="abc123"))

    response = oauth_client.post(
        f"/api/oauth/requests/{request_token}", json={"approve": True}, headers=unique_user.token
    )
    assert response.status_code == 200
    redirect_url = response.json()["redirectUrl"]
    assert redirect_url.startswith(REDIRECT_URI + "?")
    params = query_params(redirect_url)
    assert params["code"].startswith("spk_oac_")
    assert params["state"] == "abc123"
    # RFC 9207: the issuer, spelled exactly as the metadata spells it
    assert params["iss"] == BASE_URL
    assert params["iss"] == oauth_client.get("/.well-known/oauth-authorization-server").json()["issuer"]


def test_deny_returns_access_denied_and_the_state(oauth_client: TestClient, unique_user: TestUser):
    registered = register_client(oauth_client)
    request_token = request_token_from(start_authorization(oauth_client, registered, Pkce.new(), state="abc123"))

    params = approve(oauth_client, unique_user, request_token, approve=False)
    assert params == {"error": "access_denied", "state": "abc123", "iss": BASE_URL}

    # Denying issues nothing: the user has no grant for the client
    assert registered.client_id not in grant_client_ids(unique_user)


def _signed_request(**overrides) -> str:
    settings = get_app_settings()
    now = datetime.now(UTC)
    payload = {
        "iss": "spork",
        "aud": "spork:oauth-request",
        "iat": now,
        "exp": now + timedelta(minutes=10),
        "client_id": "missing",
        "redirect_uri": REDIRECT_URI,
        "redirect_uri_provided_explicitly": True,
        "code_challenge": Pkce.new().challenge,
        "state": "xyz",
        "scopes": ["spork"],
        "resource": None,
        **overrides,
    }
    return jwt.encode(payload, settings.SECRET, algorithm=ALGORITHM)


def test_expired_request(oauth_client: TestClient, unique_user: TestUser):
    registered = register_client(oauth_client)
    past = datetime.now(UTC) - timedelta(minutes=11)
    request_token = _signed_request(client_id=registered.client_id, iat=past, exp=past + timedelta(minutes=10))

    for response in (
        oauth_client.get(f"/api/oauth/requests/{request_token}", headers=unique_user.token),
        oauth_client.post(f"/api/oauth/requests/{request_token}", json={"approve": True}, headers=unique_user.token),
    ):
        assert response.status_code == 400
        assert "expired" in response.json()["detail"]["message"]


def test_tampered_request(oauth_client: TestClient, unique_user: TestUser):
    registered = register_client(oauth_client)
    request_token = request_token_from(start_authorization(oauth_client, registered, Pkce.new()))

    # Swap in a redirect URI of the attacker's choosing, keeping the original signature
    header, _, signature = request_token.split(".")
    forged_payload = _signed_request(client_id=registered.client_id, redirect_uri="https://evil.example.com/cb")
    tampered = ".".join([header, forged_payload.split(".")[1], signature])

    for response in (
        oauth_client.get(f"/api/oauth/requests/{tampered}", headers=unique_user.token),
        oauth_client.post(f"/api/oauth/requests/{tampered}", json={"approve": True}, headers=unique_user.token),
    ):
        assert response.status_code == 400
        assert "valid" in response.json()["detail"]["message"]


def test_request_cannot_be_used_as_a_session_token(oauth_client: TestClient):
    registered = register_client(oauth_client)
    request_token = request_token_from(start_authorization(oauth_client, registered, Pkce.new()))

    response = oauth_client.get("/api/users/self", headers={"Authorization": f"Bearer {request_token}"})
    assert response.status_code == 401


def test_session_token_cannot_be_used_as_a_request(oauth_client: TestClient, unique_user: TestUser):
    session_token = unique_user.token["Authorization"].removeprefix("Bearer ")
    response = oauth_client.get(f"/api/oauth/requests/{session_token}", headers=unique_user.token)
    assert response.status_code == 400


# ================================================================
# End to end


def test_full_flow(oauth_client: TestClient, unique_user: TestUser):
    registered = register_client(oauth_client)
    pkce = Pkce.new()

    response = start_authorization(oauth_client, registered, pkce, state="s1")
    params = approve(oauth_client, unique_user, request_token_from(response))
    assert params["state"] == "s1"

    response = exchange_code(oauth_client, registered, params["code"], pkce.verifier)
    assert response.status_code == 200, response.text
    tokens = response.json()
    assert tokens["access_token"].startswith("spk_oat_")
    assert tokens["refresh_token"].startswith("spk_ort_")
    assert tokens["token_type"] == "Bearer"
    assert tokens["expires_in"] == 3600
    assert tokens["scope"] == "spork"

    response = refresh(oauth_client, registered, tokens["refresh_token"])
    assert response.status_code == 200, response.text
    refreshed = response.json()
    assert refreshed["access_token"] != tokens["access_token"]
    assert refreshed["refresh_token"] != tokens["refresh_token"]
    assert refreshed["scope"] == "spork"

    # Rotation: the old refresh token is spent
    response = refresh(oauth_client, registered, tokens["refresh_token"])
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_grant"
    assert access_token_works(refreshed["access_token"])
    assert not access_token_works(tokens["access_token"])


@pytest.mark.parametrize(
    "redirect_uri",
    [
        "https://chatgpt.com/connector_platform_oauth_redirect",
        "https://chatgpt.com/connector/oauth/AbC123xyz",
    ],
)
def test_chatgpt_flow(oauth_client: TestClient, unique_user: TestUser, redirect_uri: str):
    """ChatGPT registers a confidential client with one of its redirect URIs and sends `resource` on both legs."""
    response = oauth_client.post(
        "/register",
        json={
            "client_name": "ChatGPT",
            "redirect_uris": [redirect_uri],
            "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"],
            "token_endpoint_auth_method": "client_secret_post",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    registered = RegisteredClient(client_id=body["client_id"], client_secret=body["client_secret"])

    pkce = Pkce.new()
    resource = f"{BASE_URL}/mcp"
    response = start_authorization(
        oauth_client, registered, pkce, redirect_uri=redirect_uri, resource=resource, scope="spork"
    )
    params = approve(oauth_client, unique_user, request_token_from(response))
    assert params["iss"] == BASE_URL

    response = exchange_code(oauth_client, registered, params["code"], pkce.verifier, redirect_uri=redirect_uri)
    assert response.status_code == 200, response.text
    assert access_token_works(response.json()["access_token"])


def test_confidential_client_flow(oauth_client: TestClient, unique_user: TestUser):
    registered = register_client(oauth_client, auth_method="client_secret_post")
    assert registered.client_secret

    pkce = Pkce.new()
    code = authorize_code(oauth_client, unique_user, registered, pkce)
    response = exchange_code(oauth_client, registered, code, pkce.verifier)
    assert response.status_code == 200, response.text

    wrong_secret = type(registered)(client_id=registered.client_id, client_secret="not-the-secret")
    response = refresh(oauth_client, wrong_secret, response.json()["refresh_token"])
    assert response.status_code == 401
    assert response.json()["error"] == "invalid_client"


def test_missing_code_challenge(oauth_client: TestClient):
    registered = register_client(oauth_client)
    response = start_authorization(oauth_client, registered, Pkce.new(), code_challenge="")

    # The client learns of the error at its own redirect URI; no approval page and no code
    assert response.status_code == 302
    location = response.headers["location"]
    assert location.startswith(REDIRECT_URI)
    params = query_params(location)
    assert params["error"] == "invalid_request"
    assert "code" not in params


def test_unregistered_redirect_uri(oauth_client: TestClient):
    registered = register_client(oauth_client)
    response = start_authorization(
        oauth_client, registered, Pkce.new(), redirect_uri="https://evil.example.com/callback"
    )

    assert response.status_code == 400
    assert "location" not in response.headers
    assert response.json()["error"] == "invalid_request"


def test_script_redirect_uri_is_refused(oauth_client: TestClient):
    response = oauth_client.post(
        "/register",
        json={"client_name": "Claude", "redirect_uris": ["javascript:alert(document.domain)//"]},
    )

    assert response.status_code == 400
    assert response.json()["error"] == "invalid_redirect_uri"


def test_made_up_code_from_unapproved_client(oauth_client: TestClient):
    registered = register_client(oauth_client)
    response = exchange_code(oauth_client, registered, "spk_oac_made-up", Pkce.new().verifier)

    assert response.status_code == 400
    assert response.json()["error"] == "invalid_grant"


def test_code_reused(oauth_client: TestClient, unique_user: TestUser):
    registered = register_client(oauth_client)
    pkce = Pkce.new()
    code = authorize_code(oauth_client, unique_user, registered, pkce)

    assert exchange_code(oauth_client, registered, code, pkce.verifier).status_code == 200
    response = exchange_code(oauth_client, registered, code, pkce.verifier)
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_grant"


def test_wrong_verifier(oauth_client: TestClient, unique_user: TestUser):
    registered = register_client(oauth_client)
    pkce = Pkce.new()
    code = authorize_code(oauth_client, unique_user, registered, pkce)

    response = exchange_code(oauth_client, registered, code, Pkce.new().verifier)
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_grant"


def test_code_belongs_to_its_client(oauth_client: TestClient, unique_user: TestUser):
    registered = register_client(oauth_client)
    other = register_client(oauth_client)
    pkce = Pkce.new()
    code = authorize_code(oauth_client, unique_user, registered, pkce)

    response = exchange_code(oauth_client, other, code, pkce.verifier)
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_grant"


def test_revoke_refresh_token(oauth_client: TestClient, unique_user: TestUser):
    registered, tokens = connect(oauth_client, unique_user)
    assert access_token_works(tokens["access_token"])

    response = revoke(oauth_client, registered, tokens["refresh_token"])
    assert response.status_code == 200

    response = refresh(oauth_client, registered, tokens["refresh_token"])
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_grant"
    assert not access_token_works(tokens["access_token"])


def test_revoke_access_token(oauth_client: TestClient, unique_user: TestUser):
    registered, tokens = connect(oauth_client, unique_user)

    response = revoke(oauth_client, registered, tokens["access_token"])
    assert response.status_code == 200
    assert not access_token_works(tokens["access_token"])

    # The refresh token still works, so the client can get a new access token
    assert refresh(oauth_client, registered, tokens["refresh_token"]).status_code == 200
