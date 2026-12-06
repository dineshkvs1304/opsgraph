"""Unit tests for OpsGraph configuration settings."""

import pytest
from pydantic import ValidationError

from opsgraph.config import Settings, get_settings


def test_default_settings_use_mock_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPSGRAPH_ENV", raising=False)
    monkeypatch.delenv("OPSGRAPH_LLM_PROVIDER", raising=False)
    monkeypatch.delenv("OPSGRAPH_DATABASE_URL", raising=False)

    settings = Settings(_env_file=None)  # type: ignore[call-arg]

    assert settings.env == "development"
    assert settings.llm_provider == "mock"
    assert settings.is_mock_mode is True
    assert settings.database_url == "sqlite:///data/opsgraph.db"
    assert settings.llm_timeout_seconds == 30


def test_env_variable_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPSGRAPH_ENV", "test")
    monkeypatch.setenv("OPSGRAPH_LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPSGRAPH_LLM_TIMEOUT_SECONDS", "45")

    settings = Settings(_env_file=None)  # type: ignore[call-arg]

    assert settings.env == "test"
    assert settings.llm_provider == "openai"
    assert settings.is_mock_mode is False
    assert settings.llm_timeout_seconds == 45


def test_invalid_timeout_raises_validation_error() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, llm_timeout_seconds=0)  # type: ignore[call-arg]


def test_get_settings_is_cached() -> None:
    get_settings.cache_clear()
    first = get_settings()
    second = get_settings()
    assert first is second