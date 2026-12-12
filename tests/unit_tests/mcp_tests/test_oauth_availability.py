import pytest
from mcp.server.auth.routes import build_metadata
from mcp.server.auth.settings import ClientRegistrationOptions, RevocationOptions

from spork.core.config import get_app_settings
from spork.mcp_server.oauth.availability import mcp_url, oauth_available, oauth_issuer


@pytest.mark.parametrize(
    ("base_url", "available"),
    [
        ("http://localhost:8080", False),  # the default
        ("http://192.168.1.10:9000", False),
        ("http://spork.example.com", False),
        ("https://spork.example.com", True),
        ("https://192.168.1.10", True),
        ("http://localhost:9000", True),
        ("http://127.0.0.1:9000", True),
        ("", False),
        ("https://spork.example.com/", True),
        ("https://example.com/spork", False),  # RFC 8414 metadata sits at the origin root
        ("http://localhost:9000/spork", False),
    ],
)
def test_oauth_available(base_url: str, available: bool):
    settings = get_app_settings().model_copy(update={"BASE_URL": base_url})
    assert oauth_available(settings) is available


@pytest.mark.parametrize(
    ("base_url", "url"),
    [
        ("http://localhost:8080", None),  # the default, which wouldn't reach most installs
        ("", None),
        ("https://spork.example.com", "https://spork.example.com/mcp"),
        ("http://192.168.1.10:9925", "http://192.168.1.10:9925/mcp"),
        ("https://example.com/spork", "https://example.com/spork/mcp"),
    ],
)
def test_mcp_url(base_url: str, url: str | None):
    settings = get_app_settings().model_copy(update={"BASE_URL": base_url})
    assert mcp_url(settings) == url


@pytest.mark.parametrize("base_url", ["https://spork.example.com", "https://spork.example.com/"])
def test_oauth_issuer_matches_the_metadata(base_url: str):
    """RFC 9207 clients compare `iss` to the metadata's issuer as a string, trailing slash and all."""
    metadata = build_metadata(oauth_issuer(base_url), None, ClientRegistrationOptions(), RevocationOptions())
    assert metadata.model_dump(mode="json")["issuer"] == oauth_issuer(base_url)
