import pytest

from url_shortener.database import store


@pytest.fixture(autouse=True)
def isolated_storage(tmp_path, monkeypatch):
    monkeypatch.setenv("URL_SHORTENER_ROOT", str(tmp_path))
    monkeypatch.setenv("URL_SHORTENER_DATABASE_DIR", str(tmp_path / "database"))
    monkeypatch.setenv("URL_SHORTENER_CACHE_DIR", str(tmp_path / "cache"))
    store.clear()
    yield
    store.clear()
