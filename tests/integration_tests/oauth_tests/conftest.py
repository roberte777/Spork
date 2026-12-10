from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from spork.core.config import get_app_settings
from spork.mcp_server.oauth import routes as oauth_routes
from spork.routes import spa
from tests.utils.oauth import BASE_URL, build_app, write_spa


@pytest.fixture(scope="module")
def spa_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return write_spa(tmp_path_factory.mktemp("spa"))


def _app_client(base_url: str, spa_dir: Path, registrations_per_hour: int = 10_000) -> Generator[TestClient]:
    """
    An app assembled like production, with OAuth set up for `base_url` and the SPA mounted last. BASE_URL stays
    patched while the client is in use, since the provider builds approval page URLs from it. Every test client
    shares one address, so the registration limit is raised unless a test sets it.
    """
    settings = get_app_settings()
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(oauth_routes, "REGISTRATIONS_PER_HOUR", registrations_per_hour)
        mp.setattr(settings, "BASE_URL", base_url)
        mp.setattr(settings, "STATIC_FILES", str(spa_dir))
        # The SPA module keeps the settings it imported; a test that cleared the settings cache leaves that an
        # older object than `settings`, so point it at the one patched here
        mp.setattr(spa, "__app_settings", settings)
        # mount_spa reads the index page into the module; put the test suite's value back afterwards
        mp.setattr(spa, "__contents", getattr(spa, "__contents"))
        yield TestClient(build_app(spa_dir))


@pytest.fixture(scope="module")
def oauth_client(spa_dir: Path) -> Generator[TestClient]:
    """OAuth available at https://spork.example.com."""
    yield from _app_client(BASE_URL, spa_dir)


@pytest.fixture(scope="module")
def lan_client(spa_dir: Path) -> Generator[TestClient]:
    """BASE_URL over plain HTTP on a LAN address, so OAuth is unavailable."""
    yield from _app_client("http://192.168.1.10:9000", spa_dir)


@pytest.fixture(scope="module")
def default_base_url_client(spa_dir: Path) -> Generator[TestClient]:
    """BASE_URL left at its default, so OAuth is unavailable."""
    yield from _app_client("http://localhost:8080", spa_dir)


@pytest.fixture
def rate_limited_client(spa_dir: Path) -> Generator[TestClient]:
    """OAuth available, with each address allowed two registrations an hour."""
    yield from _app_client(BASE_URL, spa_dir, registrations_per_hour=2)
