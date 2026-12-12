import pytest
from fastapi.testclient import TestClient

from tests.utils.oauth import BASE_URL, SPA_REGISTER_PAGE


def test_authorization_server_metadata(oauth_client: TestClient):
    response = oauth_client.get("/.well-known/oauth-authorization-server")
    assert response.status_code == 200
    metadata = response.json()

    assert metadata["issuer"] == BASE_URL
    assert metadata["authorization_endpoint"] == f"{BASE_URL}/authorize"
    assert metadata["token_endpoint"] == f"{BASE_URL}/token"
    assert metadata["registration_endpoint"] == f"{BASE_URL}/register"
    assert metadata["revocation_endpoint"] == f"{BASE_URL}/revoke"
    assert metadata["code_challenge_methods_supported"] == ["S256"]
    assert metadata["scopes_supported"] == ["spork"]
    assert metadata["authorization_response_iss_parameter_supported"] is True


# RFC 9728's path-suffixed URL, which the 401 names, and the bare one ChatGPT tries
PROTECTED_RESOURCE_METADATA_PATHS = [
    "/.well-known/oauth-protected-resource/mcp",
    "/.well-known/oauth-protected-resource",
]


@pytest.mark.parametrize("path", PROTECTED_RESOURCE_METADATA_PATHS)
def test_protected_resource_metadata(oauth_client: TestClient, path: str):
    response = oauth_client.get(path)
    assert response.status_code == 200
    metadata = response.json()

    assert metadata["resource"] == f"{BASE_URL}/mcp"
    assert metadata["authorization_servers"] == [BASE_URL]
    assert metadata["scopes_supported"] == ["spork"]


def test_unauthorized_mcp_request_names_the_metadata(oauth_client: TestClient):
    response = oauth_client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "ping"})
    assert response.status_code == 401
    assert (
        f'resource_metadata="{BASE_URL}/.well-known/oauth-protected-resource/mcp"'
        in response.headers["www-authenticate"]
    )


@pytest.mark.parametrize("path", ["/.well-known/openid-configuration", "/.well-known/some/other/document"])
@pytest.mark.parametrize("client_fixture", ["oauth_client", "lan_client", "default_base_url_client"])
def test_unknown_well_known_paths_are_not_found(request: pytest.FixtureRequest, client_fixture: str, path: str):
    client: TestClient = request.getfixturevalue(client_fixture)
    response = client.get(path)
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {"detail": "Not Found"}


OAUTH_REQUESTS = [
    ("GET", "/.well-known/oauth-authorization-server"),
    ("GET", "/.well-known/oauth-protected-resource/mcp"),
    ("GET", "/.well-known/oauth-protected-resource"),
    ("GET", "/authorize"),
    ("POST", "/authorize"),
    ("POST", "/token"),
    ("POST", "/register"),
    ("POST", "/revoke"),
]


@pytest.mark.parametrize(("method", "path"), OAUTH_REQUESTS)
@pytest.mark.parametrize("client_fixture", ["lan_client", "default_base_url_client"])
def test_oauth_endpoints_404_when_unavailable(
    request: pytest.FixtureRequest, client_fixture: str, method: str, path: str
):
    client: TestClient = request.getfixturevalue(client_fixture)
    response = client.request(method, path, json={"client_name": "x", "redirect_uris": ["https://x.example.com/cb"]})
    assert response.status_code == 404


@pytest.mark.parametrize("client_fixture", ["oauth_client", "lan_client", "default_base_url_client"])
def test_get_register_serves_the_spa(request: pytest.FixtureRequest, client_fixture: str):
    client: TestClient = request.getfixturevalue(client_fixture)
    response = client.get("/register/")
    assert response.status_code == 200
    assert response.text == SPA_REGISTER_PAGE

    # Without the trailing slash the SPA redirects to the page rather than the OAuth route answering
    response = client.get("/register", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/register/"


def test_post_register_registers_a_client(oauth_client: TestClient):
    response = oauth_client.post(
        "/register", json={"client_name": "Claude", "redirect_uris": ["https://client.example.com/callback"]}
    )
    assert response.status_code == 201
    assert response.json()["client_id"]


def test_spa_still_serves_other_pages(oauth_client: TestClient):
    response = oauth_client.get("/some/client/route")
    assert response.status_code == 200
    assert "spa index" in response.text


def test_registration_is_rate_limited_per_address(rate_limited_client: TestClient):
    body = {"client_name": "Claude", "redirect_uris": ["https://client.example.com/callback"]}
    assert rate_limited_client.post("/register", json=body).status_code == 201
    assert rate_limited_client.post("/register", json=body).status_code == 201

    response = rate_limited_client.post("/register", json=body)
    assert response.status_code == 429
    assert int(response.headers["retry-after"]) > 0
