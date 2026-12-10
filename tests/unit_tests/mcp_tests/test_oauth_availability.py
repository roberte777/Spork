import pytest

from spork.core.config import get_app_settings
from spork.mcp_server.oauth.availability import oauth_available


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
    ],
)
def test_oauth_available(base_url: str, available: bool):
    settings = get_app_settings().model_copy(update={"BASE_URL": base_url})
    assert oauth_available(settings) is available
