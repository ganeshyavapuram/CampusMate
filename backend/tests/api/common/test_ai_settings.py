"""AI-01: the key and model names come from the environment (ADR-005)."""
from core.config import Settings


def test_the_key_and_models_are_read_from_the_environment(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-value")
    monkeypatch.setenv("AI_MODEL", "main:free")
    monkeypatch.setenv("AI_FALLBACK_MODELS", " second:free, ,third:free ")
    settings = Settings(_env_file=None)
    assert settings.openrouter_api_key == "test-value"
    assert settings.ai_models == ["main:free", "second:free", "third:free"]


def test_no_models_are_configured_by_default(monkeypatch):
    for name in ("AI_MODEL", "AI_FALLBACK_MODELS"):
        monkeypatch.delenv(name, raising=False)
    assert Settings(_env_file=None).ai_models == []
