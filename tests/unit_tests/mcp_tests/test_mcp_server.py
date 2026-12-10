import pytest

from spork.core.config import get_app_settings
from spork.mcp_server.server import build_mcp_server


@pytest.mark.parametrize("base_url", ["", "spork.lan:9000", "192.168.1.5:9000"])
def test_api_token_server_builds_with_a_base_url_without_a_scheme(base_url: str, monkeypatch: pytest.MonkeyPatch):
    """Such a BASE_URL only turns OAuth off; it must not stop the app from starting."""
    monkeypatch.setattr(get_app_settings(), "BASE_URL", base_url)

    server = build_mcp_server(oauth=False)

    assert server.settings.auth is not None
    assert server.settings.auth.resource_server_url is None
