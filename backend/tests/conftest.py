import os
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def mock_env(tmp_path, monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "true")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("WORKSPACE_ROOT", str(tmp_path / "workspace"))
    Path(os.environ["WORKSPACE_ROOT"]).mkdir(parents=True, exist_ok=True)
    from app.config import get_settings

    get_settings.cache_clear()
