from datetime import datetime
from typing import Any
from urllib.parse import urlsplit

from pydantic import UUID4, ConfigDict
from sqlalchemy.orm import joinedload
from sqlalchemy.orm.interfaces import LoaderOption

from spork.db.models.users.oauth import (
    OAuthAccessToken,
    OAuthAuthorizationCode,
    OAuthGrant,
    OAuthRefreshToken,
)
from spork.schema._spork import SporkModel, SporkOutModel


def redirect_host(uri: str) -> str:
    """The host (and port, when it has one) a redirect URI sends the browser to."""
    parts = urlsplit(uri)
    host = parts.hostname or uri
    return f"{host}:{parts.port}" if parts.port else host


# ================================================================
# Storage


class OAuthClientSave(SporkModel):
    client_id: str
    client_secret_hash: str | None = None
    client_name: str | None = None
    redirect_uris: list[str]
    client_metadata: dict[str, Any]


class OAuthClientOut(OAuthClientSave):
    created_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

    @property
    def display_name(self) -> str:
        """The registered name, or the redirect host for a client that didn't give one."""
        if self.client_name:
            return self.client_name
        return redirect_host(self.redirect_uris[0]) if self.redirect_uris else self.client_id


class OAuthGrantSave(SporkModel):
    user_id: UUID4
    client_id: str
    approved_at: datetime
    last_used_at: datetime | None = None


class OAuthGrantOut(OAuthGrantSave):
    id: UUID4
    client: OAuthClientOut
    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def loader_options(cls) -> list[LoaderOption]:
        return [joinedload(OAuthGrant.client)]


class OAuthAuthorizationCodeSave(SporkModel):
    code_hash: str
    grant_id: UUID4
    redirect_uri: str
    redirect_uri_provided_explicitly: bool
    code_challenge: str
    scopes: str
    resource: str | None = None
    expires_at: datetime


class OAuthAuthorizationCodeOut(OAuthAuthorizationCodeSave):
    id: UUID4
    grant: OAuthGrantOut
    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def loader_options(cls) -> list[LoaderOption]:
        return [joinedload(OAuthAuthorizationCode.grant).joinedload(OAuthGrant.client)]


class OAuthRefreshTokenSave(SporkModel):
    token_hash: str
    grant_id: UUID4
    last_used_at: datetime
    consumed_at: datetime | None = None


class OAuthRefreshTokenOut(OAuthRefreshTokenSave):
    id: UUID4
    grant: OAuthGrantOut
    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def loader_options(cls) -> list[LoaderOption]:
        return [joinedload(OAuthRefreshToken.grant).joinedload(OAuthGrant.client)]


class OAuthAccessTokenSave(SporkModel):
    token_hash: str
    grant_id: UUID4
    refresh_token_id: UUID4 | None = None
    expires_at: datetime


class OAuthAccessTokenOut(OAuthAccessTokenSave):
    id: UUID4
    grant: OAuthGrantOut
    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def loader_options(cls) -> list[LoaderOption]:
        return [joinedload(OAuthAccessToken.grant).joinedload(OAuthGrant.client)]


# ================================================================
# API


class OAuthRequestOut(SporkOutModel):
    """What the approval page shows about a pending authorization request."""

    client_name: str
    redirect_host: str


class OAuthDecisionCreate(SporkModel):
    approve: bool


class OAuthDecisionOut(SporkOutModel):
    """Where the approval page sends the browser: back to the client with a code, or with an error."""

    redirect_url: str


class OAuthConnectionOut(SporkOutModel):
    """A client the current user approved, as Connected apps lists it."""

    id: UUID4
    client_name: str
    approved_at: datetime
    last_used_at: datetime | None = None
