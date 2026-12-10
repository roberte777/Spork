import jwt
from anyio import to_thread
from mcp.server.auth.provider import AccessToken, TokenVerifier
from pydantic import UUID4
from sqlalchemy.orm import Session

from spork.core.config import get_app_settings
from spork.core.dependencies.dependencies import find_long_live_token
from spork.core.security.tokens import ALGORITHM
from spork.db.db_setup import session_context

from .oauth.service import SCOPE

API_TOKEN_CLIENT_PREFIX = "api-token:"


class SporkAccessToken(AccessToken):
    """
    A token /mcp accepted, from OAuth or an API token, that knows who it acts for: the user, and a label naming
    the client (the OAuth client's name or the API token's name).
    """

    user_id: UUID4
    client_label: str
    grant_id: UUID4 | None = None
    """The OAuth grant the token belongs to. None for an API token."""


def load_api_token(session: Session, token: str) -> SporkAccessToken | None:
    """
    The API token a Bearer value names, checked like every other API request: a JWT with a `long_token` claim
    that's still stored, so a token the user deleted stops working.
    """
    try:
        payload = jwt.decode(token, get_app_settings().SECRET, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None
    if not payload.get("long_token"):
        return None

    stored = find_long_live_token(session, token, payload.get("id"))
    # End the read transaction, as the request auth does, so the connection isn't left idle in it
    session.commit()
    if stored is None:
        return None

    exp = payload.get("exp")
    return SporkAccessToken(
        token=token,
        client_id=f"{API_TOKEN_CLIENT_PREFIX}{stored.id}",
        scopes=[SCOPE],
        expires_at=int(exp) if exp is not None else None,
        subject=str(stored.user_id),
        user_id=stored.user_id,
        client_label=stored.name,
    )


class ApiTokenVerifier(TokenVerifier):
    """Accepts API tokens only, for when OAuth is unavailable."""

    async def verify_token(self, token: str) -> SporkAccessToken | None:
        def work() -> SporkAccessToken | None:
            with session_context() as session:
                return load_api_token(session, token)

        return await to_thread.run_sync(work)
