import pytest
from pydantic import ValidationError

from app.core.config import Settings, get_settings


def test_environment_overrides_default(monkeypatch):
    monkeypatch.setenv("BROWSEWISE_SESSION_GAP_MINUTES", "45")
    get_settings.cache_clear()
    assert get_settings().session_gap_minutes == 45
    get_settings.cache_clear()


def test_invalid_provider_is_rejected():
    with pytest.raises(ValidationError):
        Settings(llm_provider="unknown")
