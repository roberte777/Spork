import hashlib
import hmac
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import jwt
from pydantic import UUID4

from spork.core.security.tokens import ALGORITHM, ISS
from spork.repos.repository_factory import AllRepositories
from spork.schema.oauth.oauth import (
    OAuthAccessTokenOut,
    OAuthAccessTokenSave,
    OAuthAuthorizationCodeOut,
    OAuthAuthorizationCodeSave,
    OAuthClientOut,
    OAuthClientSave,
    OAuthConnectionOut,
    OAuthDecisionOut,
    OAuthGrantOut,
    OAuthRefreshTokenOut,
    OAuthRefreshTokenSave,
    OAuthRequestOut,
    redirect_host,
)
from spork.services._base_service import BaseService

from .tokens import (
    ACCESS_TOKEN_PREFIX,
    AUTHORIZATION_CODE_PREFIX,
    REFRESH_TOKEN_PREFIX,
    generate_token,
    hash_token,
)

SCOPE = "spork"
"""The only scope: it grants whatever the approving user can do."""

ACCESS_TOKEN_LIFETIME = timedelta(hours=1)
REFRESH_TOKEN_IDLE_LIFETIME = timedelta(days=90)
AUTHORIZATION_CODE_LIFETIME = timedelta(minutes=10)
REQUEST_LIFETIME = timedelta(minutes=10)
UNAPPROVED_CLIENT_LIFETIME = timedelta(hours=24)
LAST_USED_INTERVAL = timedelta(minutes=1)

# The audience keeps a request JWT from passing as a session token, which is signed with the same secret:
# PyJWT rejects a token that carries an audience when the caller doesn't ask for one.
REQUEST_AUDIENCE = "spork:oauth-request"


class OAuthRequestError(Exception):
    """The approval page's request is expired, tampered with, or for a client that no longer exists."""

    def __init__(self, expired: bool = False) -> None:
        super().__init__("expired" if expired else "invalid")
        self.expired = expired


class OAuthInvalidGrant(Exception):
    """A code or refresh token was already used or revoked."""


@dataclass(frozen=True)
class PendingRequest:
    """An authorization request the SDK validated, waiting for the user to allow or deny it."""

    client_id: str
    redirect_uri: str
    redirect_uri_provided_explicitly: bool
    code_challenge: str
    state: str | None
    scopes: list[str]
    resource: str | None = None


@dataclass(frozen=True)
class IssuedTokens:
    access_token: str
    refresh_token: str
    expires_in: int
    scope: str


def add_query_params(uri: str, **params: str | None) -> str:
    """Appends the non-None params to the URI's query, keeping the parameters it already has."""
    parts = urlsplit(uri)
    query = parse_qsl(parts.query, keep_blank_values=True)
    query += [(key, value) for key, value in params.items() if value is not None]
    return urlunsplit(parts._replace(query=urlencode(query)))


class OAuthService(BaseService):
    """
    Spork's side of OAuth: client storage, the approval step, and issuing, rotating and revoking codes and
    tokens. Only hashes of codes and tokens are stored. SDK-specific types stay in provider.py.

    `repos` must be unscoped: OAuth rows belong to users of every group.
    """

    def __init__(self, repos: AllRepositories, clock: Callable[[], datetime] | None = None) -> None:
        super().__init__()
        self.repos = repos
        self._clock = clock or (lambda: datetime.now(UTC))

    def now(self) -> datetime:
        return self._clock()

    # ================================================================
    # Clients

    def client_secret(self, client_id: str) -> str:
        """
        The secret of a confidential client. It's derived from the client id with the server secret, so it
        can be handed to the SDK, which compares secrets itself, without being stored.
        """
        message = f"oauth-client-secret:{client_id}".encode()
        return hmac.new(self.settings.SECRET.encode(), message, hashlib.sha256).hexdigest()

    def register_client(
        self,
        client_id: str,
        client_name: str | None,
        redirect_uris: list[str],
        metadata: dict[str, Any],
        confidential: bool,
    ) -> str | None:
        """Stores a newly registered client, returning its secret when it's confidential."""
        secret = self.client_secret(client_id) if confidential else None
        self.repos.oauth_clients.create(
            OAuthClientSave(
                client_id=client_id,
                client_secret_hash=hash_token(secret) if secret else None,
                client_name=client_name,
                redirect_uris=redirect_uris,
                client_metadata=metadata,
            )
        )
        return secret

    def get_client(self, client_id: str) -> OAuthClientOut | None:
        return self.repos.oauth_clients.get_one(client_id, "client_id")

    # ================================================================
    # Approval

    def create_request(self, request: PendingRequest) -> str:
        """Signs the request into a JWT the approval page carries, valid for REQUEST_LIFETIME."""
        issued_at = self.now()
        payload = {
            "iss": ISS,
            "aud": REQUEST_AUDIENCE,
            "iat": issued_at,
            "exp": issued_at + REQUEST_LIFETIME,
            "client_id": request.client_id,
            "redirect_uri": request.redirect_uri,
            "redirect_uri_provided_explicitly": request.redirect_uri_provided_explicitly,
            "code_challenge": request.code_challenge,
            "state": request.state,
            "scopes": request.scopes,
            "resource": request.resource,
        }
        return jwt.encode(payload, self.settings.SECRET, algorithm=ALGORITHM)

    def consent_url(self, request_token: str) -> str:
        """The approval page for a request. In development the frontend runs on its own port."""
        base = self.settings.BASE_URL if self.settings.PRODUCTION else "http://localhost:3000"
        return add_query_params(f"{base}/oauth/consent", request=request_token)

    def read_request(self, request_token: str) -> tuple[PendingRequest, OAuthClientOut]:
        try:
            payload = jwt.decode(
                request_token,
                self.settings.SECRET,
                algorithms=[ALGORITHM],
                audience=REQUEST_AUDIENCE,
                issuer=ISS,
                options={"require": ["exp", "aud", "iss"]},
            )
            request = PendingRequest(
                client_id=payload["client_id"],
                redirect_uri=payload["redirect_uri"],
                redirect_uri_provided_explicitly=bool(payload["redirect_uri_provided_explicitly"]),
                code_challenge=payload["code_challenge"],
                state=payload.get("state"),
                scopes=list(payload["scopes"]),
                resource=payload.get("resource"),
            )
        except jwt.ExpiredSignatureError as e:
            raise OAuthRequestError(expired=True) from e
        except (jwt.PyJWTError, KeyError, TypeError) as e:
            raise OAuthRequestError() from e

        client = self.get_client(request.client_id)
        if client is None or request.redirect_uri not in client.redirect_uris:
            raise OAuthRequestError()
        return request, client

    def request_details(self, request_token: str) -> OAuthRequestOut:
        request, client = self.read_request(request_token)
        return OAuthRequestOut(client_name=client.display_name, redirect_host=redirect_host(request.redirect_uri))

    def decide(self, request_token: str, user_id: UUID4, approve: bool) -> OAuthDecisionOut:
        """Records the user's answer and returns where to send the browser: a code on allow, an error on deny."""
        request, client = self.read_request(request_token)
        if not approve:
            return OAuthDecisionOut(
                redirect_url=add_query_params(request.redirect_uri, error="access_denied", state=request.state)
            )

        now = self.now()
        grant = self.repos.oauth_grants.approve(user_id, client.client_id, now)
        code = generate_token(AUTHORIZATION_CODE_PREFIX)
        self.repos.oauth_authorization_codes.create(
            OAuthAuthorizationCodeSave(
                code_hash=hash_token(code),
                grant_id=grant.id,
                redirect_uri=request.redirect_uri,
                redirect_uri_provided_explicitly=request.redirect_uri_provided_explicitly,
                code_challenge=request.code_challenge,
                scopes=" ".join(request.scopes),
                resource=request.resource,
                expires_at=now + AUTHORIZATION_CODE_LIFETIME,
            )
        )
        return OAuthDecisionOut(redirect_url=add_query_params(request.redirect_uri, code=code, state=request.state))

    # ================================================================
    # Codes and tokens

    def load_authorization_code(self, client_id: str, code: str) -> OAuthAuthorizationCodeOut | None:
        stored = self.repos.oauth_authorization_codes.get_by_hash(hash_token(code))
        if stored is None or stored.grant.client_id != client_id:
            return None
        return stored

    def exchange_authorization_code(self, code: str, grant_id: UUID4) -> IssuedTokens:
        if not self.repos.oauth_authorization_codes.consume(hash_token(code)):
            raise OAuthInvalidGrant()
        return self._issue_tokens(grant_id)

    def load_refresh_token(self, client_id: str, token: str) -> OAuthRefreshTokenOut | None:
        stored = self.repos.oauth_refresh_tokens.get_by_hash(hash_token(token))
        if stored is None or stored.grant.client_id != client_id:
            return None
        return stored

    def refresh_expires_at(self, token: OAuthRefreshTokenOut) -> datetime:
        return token.last_used_at + REFRESH_TOKEN_IDLE_LIFETIME

    def exchange_refresh_token(self, token: str, grant_id: UUID4) -> IssuedTokens:
        """Rotates the refresh token: the old one and the access tokens issued with it stop working."""
        if not self.repos.oauth_refresh_tokens.consume(hash_token(token)):
            raise OAuthInvalidGrant()
        return self._issue_tokens(grant_id)

    def _issue_tokens(self, grant_id: UUID4) -> IssuedTokens:
        now = self.now()
        refresh_token = generate_token(REFRESH_TOKEN_PREFIX)
        stored_refresh = self.repos.oauth_refresh_tokens.create(
            OAuthRefreshTokenSave(token_hash=hash_token(refresh_token), grant_id=grant_id, last_used_at=now)
        )
        access_token = generate_token(ACCESS_TOKEN_PREFIX)
        self.repos.oauth_access_tokens.create(
            OAuthAccessTokenSave(
                token_hash=hash_token(access_token),
                grant_id=grant_id,
                refresh_token_id=stored_refresh.id,
                expires_at=now + ACCESS_TOKEN_LIFETIME,
            )
        )
        return IssuedTokens(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=int(ACCESS_TOKEN_LIFETIME.total_seconds()),
            scope=SCOPE,
        )

    def load_access_token(self, token: str) -> OAuthAccessTokenOut | None:
        """The stored access token, if it exists and hasn't expired. Records the use on its grant."""
        stored = self.repos.oauth_access_tokens.get_by_hash(hash_token(token))
        now = self.now()
        if stored is None or stored.expires_at <= now:
            return None

        if self.repos.oauth_grants.touch(stored.grant_id, now, LAST_USED_INTERVAL):
            stored.grant.last_used_at = now
        return stored

    def revoke_access_token(self, token: str) -> None:
        self.repos.oauth_access_tokens.delete_by_hash(hash_token(token))

    def revoke_refresh_token(self, token: str) -> None:
        """Revokes the refresh token and the access tokens issued with it."""
        self.repos.oauth_refresh_tokens.consume(hash_token(token))

    # ================================================================
    # Connected apps

    def get_connections(self, user_id: UUID4) -> list[OAuthConnectionOut]:
        return [self._connection(grant) for grant in self.repos.oauth_grants.get_for_user(user_id)]

    def revoke_connection(self, user_id: UUID4, grant_id: UUID4) -> OAuthConnectionOut | None:
        """Deletes the user's grant and every token it holds. None when the user has no such grant."""
        grant = self.repos.oauth_grants.get_one(grant_id)
        if grant is None or grant.user_id != user_id:
            return None

        self.repos.oauth_grants.revoke(grant.id)
        return self._connection(grant)

    @staticmethod
    def _connection(grant: OAuthGrantOut) -> OAuthConnectionOut:
        return OAuthConnectionOut(
            id=grant.id,
            client_name=grant.client.display_name,
            approved_at=grant.approved_at,
            last_used_at=grant.last_used_at,
        )

    # ================================================================
    # Cleanup

    def purge(self) -> None:
        """Deletes unapproved clients past UNAPPROVED_CLIENT_LIFETIME, expired codes and access tokens, and idle
        refresh tokens."""
        now = self.now()
        self.repos.oauth_clients.delete_unapproved(now - UNAPPROVED_CLIENT_LIFETIME)
        self.repos.oauth_authorization_codes.delete_expired(now)
        self.repos.oauth_access_tokens.delete_expired(now)
        self.repos.oauth_refresh_tokens.delete_idle(now - REFRESH_TOKEN_IDLE_LIFETIME)
