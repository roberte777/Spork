import pytest
from starlette.requests import Request

from spork.routes.auth import auth


def make_request(scheme: str = "https", host: str = "spork.example.com") -> Request:
    return Request(
        {
            "type": "http",
            "scheme": scheme,
            "server": (host, 443 if scheme == "https" else 80),
            "path": "/api/auth/oauth",
            "headers": [(b"host", host.encode())],
            "query_string": b"",
        }
    )


@pytest.mark.parametrize(
    ("base_url", "scheme", "expected"),
    [
        ("https://spork.example.com", "http", "https://spork.example.com/login"),
        # a BASE_URL without a scheme must not become a relative redirect URI (#6417)
        ("spork.example.com", "https", "https://spork.example.com/login"),
        ("spork.example.com", "http", "http://spork.example.com/login"),
        ("spork.example.com/sub", "https", "https://spork.example.com/sub/login"),
        # the default BASE_URL is ignored in favour of the request
        ("http://localhost:8080", "https", "https://spork.example.com/login"),
    ],
)
def test_oidc_login_redirect_url(monkeypatch: pytest.MonkeyPatch, base_url: str, scheme: str, expected: str):
    monkeypatch.setattr(auth.settings, "PRODUCTION", True)
    monkeypatch.setattr(auth.settings, "BASE_URL", base_url)

    assert auth.oidc_login_redirect_url(make_request(scheme)) == expected
