from datetime import datetime, timedelta

from pydantic import UUID4
from sqlalchemy import Delete, delete, func, or_, select, update
from sqlalchemy.exc import IntegrityError

from spork.db.models.users.oauth import (
    OAuthAccessToken,
    OAuthAuthorizationCode,
    OAuthClient,
    OAuthGrant,
    OAuthRefreshToken,
)
from spork.schema.oauth.oauth import (
    OAuthAccessTokenOut,
    OAuthAuthorizationCodeOut,
    OAuthClientOut,
    OAuthGrantOut,
    OAuthGrantSave,
    OAuthRefreshTokenOut,
)

from .repository_generic import RepositoryGeneric

# OAuth rows aren't scoped to a group: a client can be approved by users of any group, and every lookup is
# by an unguessable hash or by the owning user. Child rows are deleted explicitly rather than left to the
# foreign keys' ON DELETE CASCADE, which SQLite doesn't enforce.


def _no_sync(stmt: Delete) -> Delete:
    return stmt.execution_options(synchronize_session=False)


class RepositoryOAuthClients(RepositoryGeneric[OAuthClientOut, OAuthClient]):
    def delete_unapproved(self, registered_before: datetime) -> int:
        """Deletes clients registered before `registered_before` that no user has ever approved. A client whose
        grants were all revoked is kept, since the app still holds its client_id."""
        stmt = _no_sync(
            delete(OAuthClient).where(OAuthClient.created_at < registered_before, OAuthClient.approved_at.is_(None))
        )
        result = self.session.execute(stmt)
        self.session.commit()
        return result.rowcount  # type: ignore[attr-defined]

    def count_unapproved(self, registered_after: datetime) -> int:
        """How many clients registered after `registered_after` no user has ever approved."""
        stmt = select(func.count(OAuthClient.client_id)).where(
            OAuthClient.created_at > registered_after, OAuthClient.approved_at.is_(None)
        )
        return self.session.execute(stmt).scalar_one()


class RepositoryOAuthGrants(RepositoryGeneric[OAuthGrantOut, OAuthGrant]):
    def get_for_user(self, user_id: UUID4) -> list[OAuthGrantOut]:
        stmt = self._query().where(OAuthGrant.user_id == user_id).order_by(OAuthGrant.approved_at.desc())
        return [self.schema.model_validate(x) for x in self.session.execute(stmt).unique().scalars().all()]

    def approve(self, user_id: UUID4, client_id: str, now: datetime) -> OAuthGrantOut:
        """Creates the user's grant for the client, or stamps a fresh approval time on the existing one. Also
        records the client's first approval, which keeps it from being purged as never approved."""
        self.session.execute(
            update(OAuthClient)
            .where(OAuthClient.client_id == client_id, OAuthClient.approved_at.is_(None))
            .values(approved_at=now)
            .execution_options(synchronize_session=False)
        )
        stmt = self._query().where(OAuthGrant.user_id == user_id, OAuthGrant.client_id == client_id)
        existing = self.session.execute(stmt).unique().scalars().one_or_none()
        if existing is None:
            try:
                return self.create(OAuthGrantSave(user_id=user_id, client_id=client_id, approved_at=now))
            except IntegrityError:
                # The user approved the same app twice at once, say from two tabs, and the other request created
                # the grant first. create() rolled back, which also undid the client's approval stamp above;
                # the other request set that too.
                existing = self.session.execute(stmt).unique().scalars().one()

        existing.approved_at = now
        self.session.commit()
        self.session.refresh(existing)
        return self.schema.model_validate(existing)

    def touch(self, grant_id: UUID4, now: datetime, min_interval: timedelta) -> bool:
        """
        Sets the grant's last use to `now` unless it was already set within `min_interval`, so a busy client
        doesn't write on every request. Returns whether it wrote.
        """
        stmt = (
            update(OAuthGrant)
            .where(
                OAuthGrant.id == grant_id,
                or_(OAuthGrant.last_used_at.is_(None), OAuthGrant.last_used_at <= now - min_interval),
            )
            .values(last_used_at=now)
            .execution_options(synchronize_session=False)
        )
        result = self.session.execute(stmt)
        self.session.commit()
        return result.rowcount > 0  # type: ignore[attr-defined]

    def revoke(self, grant_id: UUID4) -> None:
        """Deletes the grant and every code and token issued under it."""
        self._delete_tokens(grant_id)
        self.session.execute(_no_sync(delete(OAuthGrant).where(OAuthGrant.id == grant_id)))
        self.session.commit()

    def revoke_tokens(self, grant_id: UUID4) -> None:
        """Deletes every code and token issued under the grant, keeping the grant, so the app must ask the user
        again."""
        self._delete_tokens(grant_id)
        self.session.commit()

    def _delete_tokens(self, grant_id: UUID4) -> None:
        for model in (OAuthAccessToken, OAuthRefreshToken, OAuthAuthorizationCode):
            self.session.execute(_no_sync(delete(model).where(model.grant_id == grant_id)))


class RepositoryOAuthAuthorizationCodes(RepositoryGeneric[OAuthAuthorizationCodeOut, OAuthAuthorizationCode]):
    def get_by_hash(self, code_hash: str) -> OAuthAuthorizationCodeOut | None:
        return self.get_one(code_hash, "code_hash")

    def consume(self, code_hash: str) -> bool:
        """Deletes the code. Returns False when it was already gone, so two concurrent exchanges can't both
        succeed."""
        result = self.session.execute(
            _no_sync(delete(OAuthAuthorizationCode).where(OAuthAuthorizationCode.code_hash == code_hash))
        )
        self.session.commit()
        return result.rowcount == 1  # type: ignore[attr-defined]

    def delete_expired(self, now: datetime) -> int:
        result = self.session.execute(
            _no_sync(delete(OAuthAuthorizationCode).where(OAuthAuthorizationCode.expires_at < now))
        )
        self.session.commit()
        return result.rowcount  # type: ignore[attr-defined]


class RepositoryOAuthRefreshTokens(RepositoryGeneric[OAuthRefreshTokenOut, OAuthRefreshToken]):
    def get_by_hash(self, token_hash: str) -> OAuthRefreshTokenOut | None:
        return self.get_one(token_hash, "token_hash")

    def consume(self, token_hash: str, now: datetime) -> bool:
        """
        Marks the refresh token consumed and deletes the access tokens issued with it. Returns False when it was
        already consumed or is gone, so two concurrent refreshes can't both succeed.
        """
        result = self.session.execute(
            update(OAuthRefreshToken)
            .where(OAuthRefreshToken.token_hash == token_hash, OAuthRefreshToken.consumed_at.is_(None))
            .values(consumed_at=now)
            .execution_options(synchronize_session=False)
        )
        consumed = result.rowcount == 1  # type: ignore[attr-defined]
        if consumed:
            self._delete_access_tokens(token_hash)
        self.session.commit()
        return consumed

    def delete_by_hash(self, token_hash: str) -> None:
        """Deletes the refresh token and the access tokens issued with it."""
        self._delete_access_tokens(token_hash)
        self.session.execute(_no_sync(delete(OAuthRefreshToken).where(OAuthRefreshToken.token_hash == token_hash)))
        self.session.commit()

    def _delete_access_tokens(self, token_hash: str) -> None:
        issued_with = select(OAuthRefreshToken.id).where(OAuthRefreshToken.token_hash == token_hash)
        self.session.execute(
            _no_sync(delete(OAuthAccessToken).where(OAuthAccessToken.refresh_token_id.in_(issued_with)))
        )

    def delete_idle(self, last_used_before: datetime) -> int:
        """Deletes refresh tokens last used before `last_used_before`, with the access tokens issued with them."""
        idle = select(OAuthRefreshToken.id).where(OAuthRefreshToken.last_used_at < last_used_before)
        self.session.execute(_no_sync(delete(OAuthAccessToken).where(OAuthAccessToken.refresh_token_id.in_(idle))))
        result = self.session.execute(
            _no_sync(delete(OAuthRefreshToken).where(OAuthRefreshToken.last_used_at < last_used_before))
        )
        self.session.commit()
        return result.rowcount  # type: ignore[attr-defined]


class RepositoryOAuthAccessTokens(RepositoryGeneric[OAuthAccessTokenOut, OAuthAccessToken]):
    def get_by_hash(self, token_hash: str) -> OAuthAccessTokenOut | None:
        return self.get_one(token_hash, "token_hash")

    def delete_by_hash(self, token_hash: str) -> None:
        self.session.execute(_no_sync(delete(OAuthAccessToken).where(OAuthAccessToken.token_hash == token_hash)))
        self.session.commit()

    def delete_expired(self, now: datetime) -> int:
        result = self.session.execute(_no_sync(delete(OAuthAccessToken).where(OAuthAccessToken.expires_at < now)))
        self.session.commit()
        return result.rowcount  # type: ignore[attr-defined]
