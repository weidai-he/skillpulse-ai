import pytest

from skillpulse.core.config import Environment, LogLevel, Settings, load_settings


def test_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SKILLPULSE_ENV", raising=False)
    monkeypatch.delenv("SKILLPULSE_LOG_LEVEL", raising=False)
    assert load_settings() == Settings(
        environment=Environment.DEVELOPMENT, log_level=LogLevel.INFO
    )


def test_settings_are_read_on_each_call(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SKILLPULSE_ENV", " Test ")
    monkeypatch.setenv("SKILLPULSE_LOG_LEVEL", " warning ")
    assert load_settings() == Settings(
        environment=Environment.TEST, log_level=LogLevel.WARNING
    )
    monkeypatch.setenv("SKILLPULSE_ENV", "production")
    assert load_settings().environment is Environment.PRODUCTION


@pytest.mark.parametrize("key", ["SKILLPULSE_ENV", "SKILLPULSE_LOG_LEVEL"])
@pytest.mark.parametrize("value", [" ", "invalid-input"])
def test_invalid_values(monkeypatch: pytest.MonkeyPatch, key: str, value: str) -> None:
    monkeypatch.setenv("SKILLPULSE_ENV", "test")
    monkeypatch.setenv("SKILLPULSE_LOG_LEVEL", "INFO")
    monkeypatch.setenv(key, value)
    with pytest.raises(ValueError, match=key) as error:
        load_settings()
    assert "invalid-input" not in str(error.value)
