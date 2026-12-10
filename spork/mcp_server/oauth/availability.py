from urllib.parse import urlsplit

from spork.core.config import get_app_settings
from spork.core.settings.settings import AppSettings

LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1"})

MCP_PATH = "/mcp"


def oauth_available(settings: AppSettings | None = None) -> bool:
    """
    Whether Spork can act as an OAuth authorization server. Its issuer is BASE_URL, which OAuth clients need to
    reach over HTTPS, so BASE_URL must be changed from its default and use HTTPS, or point at this machine.
    """
    settings = settings or get_app_settings()
    if not settings.BASE_URL or settings.is_default_base_url:
        return False

    url = urlsplit(settings.BASE_URL)
    return url.scheme == "https" or (url.scheme == "http" and url.hostname in LOCAL_HOSTS)


def mcp_url(settings: AppSettings | None = None) -> str:
    """The address MCP clients connect to. The MCP server is served at the root of BASE_URL."""
    settings = settings or get_app_settings()
    return f"{settings.BASE_URL}{MCP_PATH}"
