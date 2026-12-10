from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from spork.core.config import get_app_settings
from spork.routes import spa
from tests.utils.oauth import BASE_URL, build_app, write_spa


@pytest.fixture(scope="module")
def spa_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return write_spa(tmp_path_factory.mktemp("spa"))


def _app_client(base_url: str, spa_dir: Path) -> Generator[TestClient]:
    """
    An app assembled like production, with OAuth set up for `base_url` and the SPA mounted last. BASE_URL stays
    patched while the client is in use, since the provider builds approval page URLs from it.
    """
    settings = get_app_settings()
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(settings, "BASE_URL", base_url)
        mp.setattr(settings, "STATIC_FILES", str(spa_dir))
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
