from spork.db.db_setup import session_context
from spork.mcp_server.oauth.service import OAuthService
from spork.repos.all_repositories import get_repositories


def purge_oauth_records() -> None:
    """Deletes unapproved OAuth clients after a day, expired codes and access tokens, and idle refresh tokens."""
    with session_context() as session:
        OAuthService(get_repositories(session, group_id=None, household_id=None)).purge()
