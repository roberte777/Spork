from urllib.parse import urlsplit

from spork.core.config import get_app_settings
from spork.core.settings.settings import AppSettings

LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1"})

MCP_PATH = "/mcp"


def oauth_available(settings: AppSettings | None = None) -> bool:
    """
    Whether Spork can act as an OAuth authorization server. Its issuer is BASE_URL, which OAuth clients need to
    reach over HTTPS, so BASE_URL must be changed from its default and use HTTPS, or point at this machine. It
    must also be the root of its host: clients look for the RFC 8414 metadata at the origin root, which a
    sub-path deployment doesn't route to Spork.
    """
    settings = settings or get_app_settings()
    if not settings.BASE_URL or settings.is_default_base_url:
        return False

    url = urlsplit(settings.BASE_URL)
    if url.path not in ("", "/"):
        return False

    return url.scheme == "https" or (url.scheme == "http" and url.hostname in LOCAL_HOSTS)


def mcp_url_for(base_url: str) -> str:
    """The MCP server's address under a base URL. The MCP server is served at the root of BASE_URL."""
    return f"{base_url.rstrip('/')}{MCP_PATH}"


def mcp_url(settings: AppSettings | None = None) -> str | None:
    """
    The address MCP clients connect to, or None when BASE_URL is empty or still the default, since that address
    wouldn't reach this server. Clients then use the address the browser reached Spork at.
    """
    settings = settings or get_app_settings()
    if not settings.BASE_URL or settings.is_default_base_url:
        return None

    return mcp_url_for(settings.BASE_URL)
