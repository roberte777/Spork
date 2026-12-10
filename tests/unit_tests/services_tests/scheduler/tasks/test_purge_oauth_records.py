from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import update
from sqlalchemy.orm import Session

from spork.db.models.users.oauth import OAuthClient, OAuthRefreshToken
from spork.mcp_server.oauth.service import OAuthService
from spork.mcp_server.oauth.tokens import hash_token
from spork.repos.all_repositories import get_repositories
from spork.repos.repository_factory import AllRepositories
from spork.schema.oauth.oauth import OAuthAccessTokenSave, OAuthAuthorizationCodeSave, OAuthGrantOut
from spork.services.scheduler.tasks.purge_oauth_records import purge_oauth_records
from tests.utils.fixture_schemas import TestUser

REDIRECT_URI = "https://client.example.com/callback"


def _repos(session: Session) -> AllRepositories:
    return get_repositories(session, group_id=None, household_id=None)


def _register(session: Session, registered_ago: timedelta) -> str:
    client_id = str(uuid4())
    OAuthService(_repos(session)).register_client(
        client_id=client_id,
        client_name="Claude",
        redirect_uris=[REDIRECT_URI],
        metadata={"client_id": client_id, "redirect_uris": [REDIRECT_URI]},
        confidential=False,
    )
    session.execute(
        update(OAuthClient)
        .where(OAuthClient.client_id == client_id)
        .values(created_at=datetime.now(UTC) - registered_ago)
    )
    session.commit()
    return client_id


def _approve(session: Session, user: TestUser, client_id: str) -> OAuthGrantOut:
    return _repos(session).oauth_grants.approve(user.user_id, client_id, datetime.now(UTC))


def test_no_records():
    purge_oauth_records()


def test_unapproved_client_is_deleted_after_a_day(session: Session):
    old = _register(session, timedelta(hours=25))
    recent = _register(session, timedelta(hours=23))

    purge_oauth_records()

    repos = _repos(session)
    assert repos.oauth_clients.get_one(old) is None
    assert repos.oauth_clients.get_one(recent) is not None


def test_approved_client_is_kept(session: Session, unique_user: TestUser):
    client_id = _register(session, timedelta(hours=25))
    _approve(session, unique_user, client_id)

    purge_oauth_records()

    assert _repos(session).oauth_clients.get_one(client_id) is not None


def test_revoked_client_is_kept(session: Session, unique_user: TestUser):
    """The app still holds its client_id after the user disconnects it, so it can ask to connect again."""
    client_id = _register(session, timedelta(hours=25))
    grant = _approve(session, unique_user, client_id)
    _repos(session).oauth_grants.revoke(grant.id)

    purge_oauth_records()

    session.expire_all()
    assert _repos(session).oauth_clients.get_one(client_id) is not None


def test_expired_codes_and_tokens_are_deleted(session: Session, unique_user: TestUser):
    repos = _repos(session)
    grant = _approve(session, unique_user, _register(session, timedelta(hours=1)))
    now = datetime.now(UTC)

    def code(expires_at: datetime) -> str:
        code_hash = hash_token(str(uuid4()))
        repos.oauth_authorization_codes.create(
            OAuthAuthorizationCodeSave(
                code_hash=code_hash,
                grant_id=grant.id,
                redirect_uri=REDIRECT_URI,
                redirect_uri_provided_explicitly=True,
                code_challenge="challenge",
                scopes="spork",
                expires_at=expires_at,
            )
        )
        return code_hash

    def access_token(expires_at: datetime) -> str:
        token_hash = hash_token(str(uuid4()))
        repos.oauth_access_tokens.create(
            OAuthAccessTokenSave(token_hash=token_hash, grant_id=grant.id, expires_at=expires_at)
        )
        return token_hash

    expired_code, live_code = code(now - timedelta(minutes=1)), code(now + timedelta(minutes=5))
    expired_token, live_token = access_token(now - timedelta(minutes=1)), access_token(now + timedelta(minutes=30))

    purge_oauth_records()

    session.expire_all()
    assert repos.oauth_authorization_codes.get_by_hash(expired_code) is None
    assert repos.oauth_authorization_codes.get_by_hash(live_code) is not None
    assert repos.oauth_access_tokens.get_by_hash(expired_token) is None
    assert repos.oauth_access_tokens.get_by_hash(live_token) is not None


def test_idle_refresh_tokens_are_deleted(session: Session, unique_user: TestUser):
    repos = _repos(session)
    grant = _approve(session, unique_user, _register(session, timedelta(hours=1)))
    service = OAuthService(repos)

    idle = service._issue_tokens(grant.id)
    active = service._issue_tokens(grant.id)
    session.execute(
        update(OAuthRefreshToken)
        .where(OAuthRefreshToken.token_hash == hash_token(idle.refresh_token))
        .values(last_used_at=datetime.now(UTC) - timedelta(days=91))
    )
    session.commit()

    purge_oauth_records()

    session.expire_all()
    assert repos.oauth_refresh_tokens.get_by_hash(hash_token(idle.refresh_token)) is None
    assert repos.oauth_access_tokens.get_by_hash(hash_token(idle.access_token)) is None
    assert repos.oauth_refresh_tokens.get_by_hash(hash_token(active.refresh_token)) is not None
    # The grant stays: the app is still connected and only has to sign in again
    assert repos.oauth_grants.get_one(grant.id) is not None
