import os
from pathlib import Path

import pytest

os.environ.setdefault("OPENAI_API_KEY", "test-only-no-external-provider")


@pytest.fixture(autouse=True)
def isolated_storage(monkeypatch, tmp_path):
    from helpers.config import get_config
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "assets"))
    get_config.cache_clear()
    yield
    get_config.cache_clear()


@pytest.fixture
def api():
    url = os.environ.get("RAG_API_URL")
    if not url:
        pytest.skip("Run Docker integration tests to provide RAG_API_URL and a disposable database")
    import httpx
    with httpx.Client(base_url=url, timeout=90) as client:
        yield client
