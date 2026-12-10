from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from mcp.server.auth.provider import AuthorizationParams, TokenError
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from pydantic import AnyUrl
from sqlalchemy import select
from sqlalchemy.orm import Session

from spork.db.models.users.oauth import OAuthAccessToken, OAuthAuthorizationCode, OAuthClient, OAuthRefreshToken
from spork.mcp_server.oauth.provider import SporkAccessToken, SporkOAuthProvider
from spork.mcp_server.oauth.service import OAuthService
from spork.mcp_server.oauth.tokens import hash_token
from spork.repos.all_repositories import get_repositories
from tests.utils.fixture_schemas import TestUser
from tests.utils.oauth import REDIRECT_URI, query_params


class Clock:
    def __init__(self) -> None:
        self.now = datetime.now(UTC).replace(microsecond=0)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **kwargs: float) -> None:
        self.now += timedelta(**kwargs)


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def provider(clock: Clock) -> SporkOAuthProvider:
    return SporkOAuthProvider(clock=clock)


def new_client(name: str = "Claude", confidential: bool = False) -> OAuthClientInformationFull:
    return OAuthClientInformationFull(
        client_id=str(uuid4()),
        client_secret="sdk-minted-secret" if confidential else None,
        client_name=name,
        redirect_uris=[AnyUrl(REDIRECT_URI)],
        token_endpoint_auth_method="client_secret_post" if confidential else "none",
        scope="spork",
    )


async def issue_code(
    provider: SporkOAuthProvider, clock: Clock, session: Session, user: TestUser, client: OAuthClientInformationFull
) -> str:
    """Runs authorize and the user's approval, returning the code."""
    url = await provider.authorize(
        client,
        AuthorizationParams(
            state="state-1",
            scopes=["spork"],
            code_challenge="challenge",
            redirect_uri=AnyUrl(REDIRECT_URI),
            redirect_uri_provided_explicitly=True,
        ),
    )
    service = OAuthService(get_repositories(session, group_id=None, household_id=None), clock=clock)
    decision = service.decide(query_params(url)["request"], user.user_id, approve=True)
    return query_params(decision.redirect_url)["code"]


async def connect(
    provider: SporkOAuthProvider, clock: Clock, session: Session, user: TestUser
) -> tuple[OAuthClientInformationFull, OAuthToken]:
    client = new_client()
    await provider.register_client(client)
    code = await issue_code(provider, clock, session, user, client)
    loaded = await provider.load_authorization_code(client, code)
    assert loaded is not None
    return client, await provider.exchange_authorization_code(client, loaded)


# ================================================================
# Clients


@pytest.mark.asyncio
async def test_public_client_round_trips(provider: SporkOAuthProvider):
    client = new_client(name="Claude")
    await provider.register_client(client)

    loaded = await provider.get_client(client.client_id)
    assert loaded is not None
    assert loaded.client_name == "Claude"
    assert loaded.client_secret is None
    assert loaded.redirect_uris == [AnyUrl(REDIRECT_URI)]
    assert await provider.get_client(str(uuid4())) is None


@pytest.mark.asyncio
async def test_confidential_client_secret_is_derived_not_stored(provider: SporkOAuthProvider, session: Session):
    client = new_client(confidential=True)
    await provider.register_client(client)

    # The SDK returns this object to the client, so the client gets the secret Spork can check later
    assert client.client_secret and client.client_secret != "sdk-minted-secret"
    loaded = await provider.get_client(client.client_id)
    assert loaded is not None
    assert loaded.client_secret == client.client_secret

    stored = session.execute(select(OAuthClient).where(OAuthClient.client_id == client.client_id)).scalar_one()
    assert stored.client_secret_hash == hash_token(client.client_secret)
    assert client.client_secret not in str(stored.client_metadata)


# ================================================================
# Authorization codes


@pytest.mark.asyncio
async def test_code_exchange_returns_tokens_and_scope(
    provider: SporkOAuthProvider, clock: Clock, session: Session, unique_user: TestUser
):
    _, tokens = await connect(provider, clock, session, unique_user)

    assert tokens.access_token.startswith("spk_oat_")
    assert tokens.refresh_token and tokens.refresh_token.startswith("spk_ort_")
    assert tokens.expires_in == 3600
    assert tokens.scope == "spork"


@pytest.mark.asyncio
async def test_code_is_bound_to_client_user_and_challenge(
    provider: SporkOAuthProvider, clock: Clock, session: Session, unique_user: TestUser
):
    client = new_client()
    other = new_client()
    await provider.register_client(client)
    await provider.register_client(other)
    code = await issue_code(provider, clock, session, unique_user, client)

    loaded = await provider.load_authorization_code(client, code)
    assert loaded is not None
    assert loaded.client_id == client.client_id
    assert loaded.subject == str(unique_user.user_id)
    assert loaded.code_challenge == "challenge"
    assert str(loaded.redirect_uri) == REDIRECT_URI
    assert loaded.expires_at == (clock.now + timedelta(minutes=10)).timestamp()

    assert await provider.load_authorization_code(other, code) is None


@pytest.mark.asyncio
async def test_code_is_single_use(provider: SporkOAuthProvider, clock: Clock, session: Session, unique_user: TestUser):
    client = new_client()
    await provider.register_client(client)
    code = await issue_code(provider, clock, session, unique_user, client)
    loaded = await provider.load_authorization_code(client, code)
    assert loaded is not None

    await provider.exchange_authorization_code(client, loaded)

    assert await provider.load_authorization_code(client, code) is None
    with pytest.raises(TokenError) as error:
        await provider.exchange_authorization_code(client, loaded)
    assert error.value.error == "invalid_grant"


# ================================================================
# Access tokens


@pytest.mark.asyncio
async def test_access_token_acts_for_the_approving_user(
    provider: SporkOAuthProvider, clock: Clock, session: Session, unique_user: TestUser
):
    client, tokens = await connect(provider, clock, session, unique_user)

    access = await provider.load_access_token(tokens.access_token)
    assert isinstance(access, SporkAccessToken)
    assert access.user_id == unique_user.user_id
    assert access.client_label == "Claude"
    assert access.client_id == client.client_id
    assert access.scopes == ["spork"]


@pytest.mark.asyncio
async def test_access_token_expires_after_an_hour(
    provider: SporkOAuthProvider, clock: Clock, session: Session, unique_user: TestUser
):
    _, tokens = await connect(provider, clock, session, unique_user)

    clock.advance(minutes=59)
    assert await provider.load_access_token(tokens.access_token) is not None
    clock.advance(minutes=2)
    assert await provider.load_access_token(tokens.access_token) is None


@pytest.mark.asyncio
async def test_unknown_access_token(provider: SporkOAuthProvider):
    assert await provider.load_access_token("spk_oat_unknown") is None


# ================================================================
# Refresh tokens


@pytest.mark.asyncio
async def test_refresh_rotates_the_tokens(
    provider: SporkOAuthProvider, clock: Clock, session: Session, unique_user: TestUser
):
    client, tokens = await connect(provider, clock, session, unique_user)
    assert tokens.refresh_token

    old_refresh = await provider.load_refresh_token(client, tokens.refresh_token)
    assert old_refresh is not None
    rotated = await provider.exchange_refresh_token(client, old_refresh, ["spork"])

    assert rotated.access_token != tokens.access_token
    assert rotated.refresh_token and rotated.refresh_token != tokens.refresh_token
    assert await provider.load_access_token(rotated.access_token) is not None

    # The old refresh token, and the access token issued with it, are spent
    assert await provider.load_refresh_token(client, tokens.refresh_token) is None
    assert await provider.load_access_token(tokens.access_token) is None
    with pytest.raises(TokenError) as error:
        await provider.exchange_refresh_token(client, old_refresh, ["spork"])
    assert error.value.error == "invalid_grant"


@pytest.mark.asyncio
async def test_refresh_token_expires_after_90_idle_days(
    provider: SporkOAuthProvider, clock: Clock, session: Session, unique_user: TestUser
):
    client, tokens = await connect(provider, clock, session, unique_user)
    assert tokens.refresh_token

    # The SDK rejects a refresh token whose expires_at has passed, with invalid_grant
    clock.advance(days=89)
    loaded = await provider.load_refresh_token(client, tokens.refresh_token)
    assert loaded is not None and loaded.expires_at is not None
    assert loaded.expires_at > clock.now.timestamp()

    clock.advance(days=2)
    loaded = await provider.load_refresh_token(client, tokens.refresh_token)
    assert loaded is not None and loaded.expires_at is not None
    assert loaded.expires_at < clock.now.timestamp()


@pytest.mark.asyncio
async def test_refresh_token_belongs_to_its_client(
    provider: SporkOAuthProvider, clock: Clock, session: Session, unique_user: TestUser
):
    _, tokens = await connect(provider, clock, session, unique_user)
    assert tokens.refresh_token

    other = new_client()
    await provider.register_client(other)
    assert await provider.load_refresh_token(other, tokens.refresh_token) is None


# ================================================================
# Revocation


@pytest.mark.asyncio
async def test_revoking_a_refresh_token_revokes_its_access_tokens(
    provider: SporkOAuthProvider, clock: Clock, session: Session, unique_user: TestUser
):
    client, tokens = await connect(provider, clock, session, unique_user)
    assert tokens.refresh_token
    refresh_token = await provider.load_refresh_token(client, tokens.refresh_token)
    assert refresh_token is not None

    await provider.revoke_token(refresh_token)

    assert await provider.load_refresh_token(client, tokens.refresh_token) is None
    assert await provider.load_access_token(tokens.access_token) is None


@pytest.mark.asyncio
async def test_revoking_an_access_token_keeps_the_refresh_token(
    provider: SporkOAuthProvider, clock: Clock, session: Session, unique_user: TestUser
):
    client, tokens = await connect(provider, clock, session, unique_user)
    assert tokens.refresh_token
    access = await provider.load_access_token(tokens.access_token)
    assert access is not None

    await provider.revoke_token(access)

    assert await provider.load_access_token(tokens.access_token) is None
    assert await provider.load_refresh_token(client, tokens.refresh_token) is not None


# ================================================================
# Storage


@pytest.mark.asyncio
async def test_only_hashes_are_stored(
    provider: SporkOAuthProvider, clock: Clock, session: Session, unique_user: TestUser
):
    client = new_client()
    await provider.register_client(client)
    code = await issue_code(provider, clock, session, unique_user, client)
    loaded_code = await provider.load_authorization_code(client, code)
    assert loaded_code is not None
    tokens = await provider.exchange_authorization_code(client, loaded_code)
    assert tokens.refresh_token
    unused_code = await issue_code(provider, clock, session, unique_user, client)

    session.expire_all()
    rows = [
        *session.execute(select(OAuthAuthorizationCode)).scalars(),
        *session.execute(select(OAuthRefreshToken)).scalars(),
        *session.execute(select(OAuthAccessToken)).scalars(),
    ]
    stored_values = " ".join(str(value) for row in rows for value in vars(row).values())
    for raw in (code, unused_code, tokens.access_token, tokens.refresh_token):
        assert raw not in stored_values

    # Each raw value still finds its row by hash
    repos = get_repositories(session, group_id=None, household_id=None)
    assert repos.oauth_authorization_codes.get_by_hash(hash_token(unused_code)) is not None
    assert repos.oauth_access_tokens.get_by_hash(hash_token(tokens.access_token)) is not None
    assert repos.oauth_refresh_tokens.get_by_hash(hash_token(tokens.refresh_token)) is not None
    assert repos.oauth_access_tokens.get_by_hash(tokens.access_token) is None


# ================================================================
# Last use


@pytest.mark.asyncio
async def test_last_use_is_recorded_at_most_once_a_minute(
    provider: SporkOAuthProvider, clock: Clock, session: Session, unique_user: TestUser
):
    _, tokens = await connect(provider, clock, session, unique_user)
    first_use = clock.now

    async def last_used_at() -> datetime | None:
        access = await provider.load_access_token(tokens.access_token)
        assert access is not None and access.grant_id is not None
        repos = get_repositories(session, group_id=None, household_id=None)
        session.expire_all()
        grant = repos.oauth_grants.get_one(access.grant_id)
        assert grant is not None
        return grant.last_used_at

    assert await last_used_at() == first_use

    clock.advance(seconds=59)
    assert await last_used_at() == first_use

    clock.advance(seconds=2)
    assert await last_used_at() == clock.now
