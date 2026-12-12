from collections.abc import Callable
from datetime import datetime

from anyio import to_thread
from mcp.server.auth.provider import (
    AuthorizationCode,
    AuthorizationParams,
    OAuthAuthorizationServerProvider,
    RefreshToken,
    RegistrationError,
    TokenError,
)
from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions, RevocationOptions
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from pydantic import UUID4, AnyUrl

from spork.core.config import get_app_settings
from spork.db.db_setup import session_context
from spork.repos.all_repositories import get_repositories

from ..auth import SporkAccessToken, load_api_token
from .availability import mcp_url_for, oauth_issuer
from .service import SCOPE, IssuedTokens, OAuthInvalidGrant, OAuthRegistrationError, OAuthService, PendingRequest


class SporkAuthorizationCode(AuthorizationCode):
    grant_id: UUID4


class SporkRefreshToken(RefreshToken):
    grant_id: UUID4


def oauth_auth_settings() -> AuthSettings:
    """The SDK settings for Spork as its own authorization server, with BASE_URL as the issuer."""
    base_url = get_app_settings().BASE_URL
    return AuthSettings(
        issuer_url=oauth_issuer(base_url),
        resource_server_url=mcp_url_for(base_url),
        client_registration_options=ClientRegistrationOptions(
            enabled=True, valid_scopes=[SCOPE], default_scopes=[SCOPE]
        ),
        revocation_options=RevocationOptions(enabled=True),
        required_scopes=[SCOPE],
        # Spork only issues tokens for its own /mcp, so there's no other resource to tell apart
        validate_token_resource=False,
    )


def _oauth_token(tokens: IssuedTokens) -> OAuthToken:
    return OAuthToken(
        access_token=tokens.access_token,
        token_type="Bearer",
        expires_in=tokens.expires_in,
        scope=tokens.scope,
        refresh_token=tokens.refresh_token,
    )


class SporkOAuthProvider(OAuthAuthorizationServerProvider[SporkAuthorizationCode, SporkRefreshToken, SporkAccessToken]):
    """
    Backs the SDK's OAuth endpoints with Spork's database. The SDK validates requests (client authentication,
    redirect URIs, PKCE, expiry); OAuthService stores and issues. Each call runs the synchronous database work
    in a worker thread with its own session.
    """

    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self._clock = clock

    async def _run[T](self, work: Callable[[OAuthService], T]) -> T:
        def run() -> T:
            with session_context() as session:
                repos = get_repositories(session, group_id=None, household_id=None)
                return work(OAuthService(repos, clock=self._clock))

        return await to_thread.run_sync(run)

    # ================================================================
    # Clients

    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        def work(service: OAuthService) -> OAuthClientInformationFull | None:
            client = service.get_client(client_id)
            if client is None:
                return None
            secret = service.client_secret(client.client_id) if client.client_secret_hash else None
            return OAuthClientInformationFull.model_validate({**client.client_metadata, "client_secret": secret})

        return await self._run(work)

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        # The SDK minted a random secret for a confidential client. It's replaced with the derived one, and the
        # SDK returns this same object to the client, so the client receives the secret Spork can check.
        confidential = client_info.client_secret is not None
        metadata = client_info.model_dump(mode="json", exclude={"client_secret"}, exclude_none=True)

        def work(service: OAuthService) -> str | None:
            return service.register_client(
                client_id=client_info.client_id,
                client_name=client_info.client_name,
                redirect_uris=[str(uri) for uri in client_info.redirect_uris or []],
                metadata=metadata,
                confidential=confidential,
            )

        try:
            client_info.client_secret = await self._run(work)
        except OAuthRegistrationError as e:
            code = "invalid_redirect_uri" if e.redirect_uri else "invalid_client_metadata"
            raise RegistrationError(code, str(e)) from e

    # ================================================================
    # Authorization

    async def authorize(self, client: OAuthClientInformationFull, params: AuthorizationParams) -> str:
        request = PendingRequest(
            client_id=client.client_id,
            redirect_uri=str(params.redirect_uri),
            redirect_uri_provided_explicitly=params.redirect_uri_provided_explicitly,
            code_challenge=params.code_challenge,
            state=params.state,
            scopes=params.scopes or [SCOPE],
            resource=params.resource,
        )
        return await self._run(lambda service: service.consent_url(service.create_request(request)))

    async def load_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: str
    ) -> SporkAuthorizationCode | None:
        def work(service: OAuthService) -> SporkAuthorizationCode | None:
            stored = service.load_authorization_code(client.client_id, authorization_code)
            if stored is None:
                return None
            return SporkAuthorizationCode(
                code=authorization_code,
                scopes=stored.scopes.split(),
                expires_at=stored.expires_at.timestamp(),
                client_id=stored.grant.client_id,
                code_challenge=stored.code_challenge,
                redirect_uri=AnyUrl(stored.redirect_uri),
                redirect_uri_provided_explicitly=stored.redirect_uri_provided_explicitly,
                resource=stored.resource,
                subject=str(stored.grant.user_id),
                grant_id=stored.grant_id,
            )

        return await self._run(work)

    async def exchange_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: SporkAuthorizationCode
    ) -> OAuthToken:
        def work(service: OAuthService) -> IssuedTokens:
            return service.exchange_authorization_code(authorization_code.code, authorization_code.grant_id)

        try:
            return _oauth_token(await self._run(work))
        except OAuthInvalidGrant as e:
            raise TokenError("invalid_grant", "authorization code does not exist") from e

    # ================================================================
    # Refresh

    async def load_refresh_token(
        self, client: OAuthClientInformationFull, refresh_token: str
    ) -> SporkRefreshToken | None:
        def work(service: OAuthService) -> SporkRefreshToken | None:
            stored = service.load_refresh_token(client.client_id, refresh_token)
            if stored is None:
                return None
            return SporkRefreshToken(
                token=refresh_token,
                client_id=stored.grant.client_id,
                scopes=[SCOPE],
                expires_at=int(service.refresh_expires_at(stored).timestamp()),
                subject=str(stored.grant.user_id),
                grant_id=stored.grant_id,
            )

        return await self._run(work)

    async def exchange_refresh_token(
        self, client: OAuthClientInformationFull, refresh_token: SporkRefreshToken, scopes: list[str]
    ) -> OAuthToken:
        def work(service: OAuthService) -> IssuedTokens:
            return service.exchange_refresh_token(refresh_token.token, refresh_token.grant_id)

        try:
            return _oauth_token(await self._run(work))
        except OAuthInvalidGrant as e:
            raise TokenError("invalid_grant", "refresh token does not exist") from e

    # ================================================================
    # Access and revocation

    async def load_access_token(self, token: str) -> SporkAccessToken | None:
        """An OAuth access token, or failing that an API token, so /mcp accepts both."""

        def work(service: OAuthService) -> SporkAccessToken | None:
            stored = service.load_access_token(token)
            if stored is None:
                return load_api_token(service.repos.session, token)
            return SporkAccessToken(
                token=token,
                client_id=stored.grant.client_id,
                scopes=[SCOPE],
                expires_at=int(stored.expires_at.timestamp()),
                subject=str(stored.grant.user_id),
                user_id=stored.grant.user_id,
                client_label=stored.grant.client.display_name,
                grant_id=stored.grant_id,
            )

        return await self._run(work)

    async def revoke_token(self, token: SporkAccessToken | SporkRefreshToken) -> None:
        def work(service: OAuthService) -> None:
            if isinstance(token, SporkRefreshToken):
                service.revoke_refresh_token(token.token)
            else:
                service.revoke_access_token(token.token)

        await self._run(work)
