from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, ForeignKey, String, UniqueConstraint, delete, orm, select
from sqlalchemy.orm import Mapped, Session, mapped_column, synonym

from .._model_base import BaseMixins, FilterableColumn, SqlAlchemyBase
from .._model_utils.auto_init import AutoInitOptions, auto_init
from .._model_utils.datetime import NaiveDateTime
from .._model_utils.guid import GUID

if TYPE_CHECKING:
    from .users import User


class OAuthClient(SqlAlchemyBase, BaseMixins):
    """An app that registered itself through dynamic client registration. It reaches no data until a user
    approves it, which creates an OAuthGrant."""

    __tablename__ = "oauth_clients"

    client_id: Mapped[str] = mapped_column(String, primary_key=True)
    id: Mapped[str] = synonym("client_id")

    # Null for public clients, which authenticate with PKCE alone
    client_secret_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    client_name: Mapped[str | None] = mapped_column(String, nullable=True)
    redirect_uris: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    # The full registration (RFC 7591 client metadata) minus the secret
    client_metadata: Mapped[dict[str, Any]] = mapped_column("metadata", JSON, nullable=False)
    # When a user first approved it. Kept after every grant is revoked, so the app can reconnect with the
    # client_id it already holds instead of being purged as never approved.
    approved_at: Mapped[datetime | None] = mapped_column(NaiveDateTime, nullable=True)

    grants: Mapped[list[OAuthGrant]] = orm.relationship(
        "OAuthGrant", back_populates="client", cascade="all, delete-orphan"
    )

    model_config = AutoInitOptions(exclude={"grants"})

    @auto_init()
    def __init__(self, **_) -> None:
        pass


class OAuthGrant(SqlAlchemyBase, BaseMixins):
    """One user's approval of one client. This is what Connected apps lists, and revoking deletes it along
    with every code and token issued under it."""

    __tablename__ = "oauth_grants"
    __table_args__ = (UniqueConstraint("user_id", "client_id", name="oauth_grants_user_id_client_id_key"),)

    id: FilterableColumn[GUID] = mapped_column(GUID, primary_key=True, default=GUID.generate)

    user_id: FilterableColumn[GUID] = mapped_column(
        GUID, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user: Mapped[User] = orm.relationship("User", back_populates="oauth_grants")
    client_id: FilterableColumn[str] = mapped_column(
        String, ForeignKey("oauth_clients.client_id", ondelete="CASCADE"), nullable=False, index=True
    )
    client: Mapped[OAuthClient] = orm.relationship("OAuthClient", back_populates="grants")

    approved_at: Mapped[datetime] = mapped_column(NaiveDateTime, nullable=False)
    last_used_at: Mapped[datetime | None] = mapped_column(NaiveDateTime, nullable=True)

    authorization_codes: Mapped[list[OAuthAuthorizationCode]] = orm.relationship(
        "OAuthAuthorizationCode", back_populates="grant", cascade="all, delete-orphan"
    )
    refresh_tokens: Mapped[list[OAuthRefreshToken]] = orm.relationship(
        "OAuthRefreshToken", back_populates="grant", cascade="all, delete-orphan"
    )
    access_tokens: Mapped[list[OAuthAccessToken]] = orm.relationship(
        "OAuthAccessToken", back_populates="grant", cascade="all, delete-orphan"
    )

    model_config = AutoInitOptions(exclude={"user", "client", "authorization_codes", "refresh_tokens", "access_tokens"})

    @auto_init()
    def __init__(self, **_) -> None:
        pass


class OAuthAuthorizationCode(SqlAlchemyBase, BaseMixins):
    """Single use: exchanging a code deletes its row."""

    __tablename__ = "oauth_authorization_codes"

    id: FilterableColumn[GUID] = mapped_column(GUID, primary_key=True, default=GUID.generate)
    code_hash: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)

    grant_id: FilterableColumn[GUID] = mapped_column(
        GUID, ForeignKey("oauth_grants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    grant: Mapped[OAuthGrant] = orm.relationship("OAuthGrant", back_populates="authorization_codes")

    redirect_uri: Mapped[str] = mapped_column(String, nullable=False)
    redirect_uri_provided_explicitly: Mapped[bool] = mapped_column(Boolean, nullable=False)
    code_challenge: Mapped[str] = mapped_column(String, nullable=False)
    # Space-separated, as in OAuth requests
    scopes: Mapped[str] = mapped_column(String, nullable=False)
    resource: Mapped[str | None] = mapped_column(String, nullable=True)
    expires_at: FilterableColumn[datetime] = mapped_column(NaiveDateTime, nullable=False, index=True)

    model_config = AutoInitOptions(exclude={"grant"})

    @auto_init()
    def __init__(self, **_) -> None:
        pass


class OAuthRefreshToken(SqlAlchemyBase, BaseMixins):
    """
    Single use: a refresh marks the row consumed and issues a new one. Consumed rows are kept until they go
    idle, so a consumed token presented again is recognized as reuse.
    """

    __tablename__ = "oauth_refresh_tokens"

    id: FilterableColumn[GUID] = mapped_column(GUID, primary_key=True, default=GUID.generate)
    token_hash: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)

    grant_id: FilterableColumn[GUID] = mapped_column(
        GUID, ForeignKey("oauth_grants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    grant: Mapped[OAuthGrant] = orm.relationship("OAuthGrant", back_populates="refresh_tokens")

    last_used_at: FilterableColumn[datetime] = mapped_column(NaiveDateTime, nullable=False, index=True)
    # When it was exchanged for a new one. Presenting a consumed token means it was copied, so every token
    # under its grant is revoked.
    consumed_at: Mapped[datetime | None] = mapped_column(NaiveDateTime, nullable=True)

    access_tokens: Mapped[list[OAuthAccessToken]] = orm.relationship(
        "OAuthAccessToken", back_populates="refresh_token", cascade="all, delete-orphan"
    )

    model_config = AutoInitOptions(exclude={"grant", "access_tokens"})

    @auto_init()
    def __init__(self, **_) -> None:
        pass


class OAuthAccessToken(SqlAlchemyBase, BaseMixins):
    __tablename__ = "oauth_access_tokens"

    id: FilterableColumn[GUID] = mapped_column(GUID, primary_key=True, default=GUID.generate)
    token_hash: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)

    grant_id: FilterableColumn[GUID] = mapped_column(
        GUID, ForeignKey("oauth_grants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    grant: Mapped[OAuthGrant] = orm.relationship("OAuthGrant", back_populates="access_tokens")
    # The refresh token issued alongside this one; revoking it revokes this token too
    refresh_token_id: FilterableColumn[GUID | None] = mapped_column(
        GUID, ForeignKey("oauth_refresh_tokens.id", ondelete="CASCADE"), nullable=True, index=True
    )
    refresh_token: Mapped[OAuthRefreshToken | None] = orm.relationship(
        "OAuthRefreshToken", back_populates="access_tokens"
    )

    expires_at: FilterableColumn[datetime] = mapped_column(NaiveDateTime, nullable=False, index=True)

    model_config = AutoInitOptions(exclude={"grant", "refresh_token"})

    @auto_init()
    def __init__(self, **_) -> None:
        pass


def delete_user_oauth_tokens(session: Session, user_id: GUID) -> None:
    """Deletes every OAuth code, access token and refresh token the user's grants hold, keeping the grants.
    Doesn't commit."""
    grant_ids = select(OAuthGrant.id).where(OAuthGrant.user_id == user_id)
    no_sync = {"synchronize_session": False}
    for model in (OAuthAccessToken, OAuthRefreshToken, OAuthAuthorizationCode):
        session.execute(delete(model).where(model.grant_id.in_(grant_ids)).execution_options(**no_sync))
