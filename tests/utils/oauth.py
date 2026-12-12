import base64
import hashlib
import secrets
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.responses import Response

from tests.utils.fixture_schemas import TestUser

BASE_URL = "https://spork.example.com"
REDIRECT_URI = "https://client.example.com/callback"
SPA_REGISTER_PAGE = "<!DOCTYPE html><html><body>spa register page</body></html>"


def build_app(spa_dir: Path | None = None) -> FastAPI:
    """
    A fresh app assembled by spork.app.api_routers, with the current settings. With `spa_dir` it also mounts
    the SPA from that directory, last, as production does.
    """
    from spork.app import api_routers

    app = FastAPI()
    api_routers(app, serve_spa=spa_dir is not None)
    return app


def write_spa(directory: Path) -> Path:
    """A minimal SPA build with an index page and a prerendered /register page."""
    (directory / "index.html").write_text("<!DOCTYPE html><html><body>spa index</body></html>")
    (directory / "register").mkdir()
    (directory / "register" / "index.html").write_text(SPA_REGISTER_PAGE)
    return directory


@dataclass
class Pkce:
    verifier: str
    challenge: str

    @classmethod
    def new(cls) -> Pkce:
        verifier = secrets.token_urlsafe(48)
        digest = hashlib.sha256(verifier.encode()).digest()
        return cls(verifier=verifier, challenge=base64.urlsafe_b64encode(digest).decode().rstrip("="))


@dataclass
class RegisteredClient:
    client_id: str
    client_secret: str | None


def register_client(
    client: TestClient, name: str = "Claude", redirect_uri: str = REDIRECT_URI, auth_method: str = "none"
) -> RegisteredClient:
    response = client.post(
        "/register",
        json={"client_name": name, "redirect_uris": [redirect_uri], "token_endpoint_auth_method": auth_method},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    return RegisteredClient(client_id=body["client_id"], client_secret=body.get("client_secret"))


def query_params(url: str) -> dict[str, str]:
    return {key: values[0] for key, values in parse_qs(urlsplit(url).query).items()}


def start_authorization(
    client: TestClient, registered: RegisteredClient, pkce: Pkce, state: str = "xyz", **overrides: str
) -> Response:
    params = {
        "response_type": "code",
        "client_id": registered.client_id,
        "redirect_uri": REDIRECT_URI,
        "code_challenge": pkce.challenge,
        "code_challenge_method": "S256",
        "state": state,
        **overrides,
    }
    return client.get("/authorize", params={k: v for k, v in params.items() if v}, follow_redirects=False)


def request_token_from(response: Response) -> str:
    """The signed request in the approval page URL that /authorize redirected to."""
    assert response.status_code == 302, response.text
    location = response.headers["location"]
    assert urlsplit(location).path == "/oauth/consent"
    return query_params(location)["request"]


def approve(client: TestClient, user: TestUser, request_token: str, approve: bool = True) -> dict[str, str]:
    response = client.post(f"/api/oauth/requests/{request_token}", json={"approve": approve}, headers=user.token)
    assert response.status_code == 200, response.text
    return query_params(response.json()["redirectUrl"])


def authorize_code(
    client: TestClient, user: TestUser, registered: RegisteredClient, pkce: Pkce, state: str = "xyz"
) -> str:
    """Runs authorize and approval, returning the authorization code."""
    request_token = request_token_from(start_authorization(client, registered, pkce, state=state))
    return approve(client, user, request_token)["code"]


def exchange_code(
    client: TestClient, registered: RegisteredClient, code: str, verifier: str, redirect_uri: str = REDIRECT_URI
) -> Response:
    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri,
        "client_id": registered.client_id,
        "code_verifier": verifier,
    }
    if registered.client_secret:
        data["client_secret"] = registered.client_secret
    return client.post("/token", data=data)


def refresh(client: TestClient, registered: RegisteredClient, refresh_token: str) -> Response:
    data = {"grant_type": "refresh_token", "refresh_token": refresh_token, "client_id": registered.client_id}
    if registered.client_secret:
        data["client_secret"] = registered.client_secret
    return client.post("/token", data=data)


def revoke(client: TestClient, registered: RegisteredClient, token: str) -> Response:
    # The SDK's revocation request requires client_secret, empty for a public client
    data = {"token": token, "client_id": registered.client_id, "client_secret": registered.client_secret or ""}
    return client.post("/revoke", data=data)


def connect(client: TestClient, user: TestUser, name: str = "Claude") -> tuple[RegisteredClient, dict]:
    """Registers a client, has the user approve it and exchanges the code, returning the token response."""
    registered = register_client(client, name=name)
    pkce = Pkce.new()
    code = authorize_code(client, user, registered, pkce)
    response = exchange_code(client, registered, code, pkce.verifier)
    assert response.status_code == 200, response.text
    return registered, response.json()


def access_token_works(token: str) -> bool:
    """Whether the OAuth access token still authenticates, as /mcp will check it."""
    from spork.db.db_setup import session_context
    from spork.mcp_server.oauth.service import OAuthService
    from spork.repos.all_repositories import get_repositories

    with session_context() as session:
        return (
            OAuthService(get_repositories(session, group_id=None, household_id=None)).load_access_token(token)
            is not None
        )


def grant_client_ids(user: TestUser) -> list[str]:
    """Ids of the clients the user has approved."""
    from spork.db.db_setup import session_context
    from spork.repos.all_repositories import get_repositories

    with session_context() as session:
        repos = get_repositories(session, group_id=None, household_id=None)
        return [grant.client_id for grant in repos.oauth_grants.get_for_user(user.user_id)]
