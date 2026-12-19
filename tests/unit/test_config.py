from __future__ import annotations

import os

import pytest

from backend.core.config import load_app_environment


def test_loads_environment_from_configured_external_file(
    monkeypatch, tmp_path
) -> None:
    env_file = tmp_path / "copilot.env"
    env_file.write_text("COPILOT_TEST_SETTING=loaded\n", encoding="utf-8")
    monkeypatch.setenv("ENV_FILE", str(env_file))
    monkeypatch.delenv("COPILOT_TEST_SETTING", raising=False)

    load_app_environment()

    assert os.environ["COPILOT_TEST_SETTING"] == "loaded"


def test_missing_configured_environment_file_is_reported(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("ENV_FILE", str(tmp_path / "missing.env"))

    with pytest.raises(FileNotFoundError, match="Configured ENV_FILE"):
        load_app_environment()
