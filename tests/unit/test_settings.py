from pathlib import Path

import pytest
from pydantic import ValidationError

from resourceiq.settings import ResourceIQSettings


@pytest.mark.unit
def test_default_settings_are_secret_safe(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DB_SERVER", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.delenv("LANGSMITH_TRACING", raising=False)

    settings = ResourceIQSettings(_env_file=None)

    assert settings.db_name == "ResourceIQ_DB"
    assert settings.db_schema == "dbo"
    assert settings.db_auth_mode == "WINDOWS"
    assert settings.groq_api_key is None
    assert settings.hf_token is None
    assert settings.langsmith_tracing is False
    assert "***REDACTED***" not in repr(settings)


@pytest.mark.unit
def test_sql_auth_requires_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_SERVER", "T02-DISPOSABLE")
    monkeypatch.setenv("DB_AUTH_MODE", "SQL")
    monkeypatch.delenv("DB_USER", raising=False)
    monkeypatch.delenv("DB_PASSWORD", raising=False)

    with pytest.raises(ValidationError):
        ResourceIQSettings(_env_file=None)


@pytest.mark.unit
def test_sql_auth_accepts_secret_values(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_SERVER", "T02-DISPOSABLE")
    monkeypatch.setenv("DB_AUTH_MODE", "SQL")
    monkeypatch.setenv("DB_USER", "test_runtime")
    monkeypatch.setenv("DB_PASSWORD", "test-only-secret")

    settings = ResourceIQSettings(_env_file=None)

    assert settings.database.password is not None
    assert "test-only-secret" not in repr(settings)
    assert settings.safe_dict()["db_password"] == "***REDACTED***"


@pytest.mark.unit
def test_secret_values_are_redacted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-secret")
    monkeypatch.setenv("HF_TOKEN", "test-hf-secret")

    settings = ResourceIQSettings(_env_file=None)
    rendered = repr(settings.safe_dict())

    assert "test-groq-secret" not in rendered
    assert "test-hf-secret" not in rendered
    assert "***REDACTED***" in rendered


@pytest.mark.unit
@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("SQL_TIMEOUT_SECONDS", "0"),
        ("LLM_TIMEOUT_SECONDS", "121"),
        ("TURN_TIMEOUT_SECONDS", "301"),
        ("RETRIEVAL_TOP_K", "6"),
    ],
)
def test_numeric_settings_are_bounded(
    monkeypatch: pytest.MonkeyPatch,
    variable: str,
    value: str,
) -> None:
    monkeypatch.setenv(variable, value)

    with pytest.raises(ValidationError):
        ResourceIQSettings(_env_file=None)


@pytest.mark.unit
def test_langsmith_must_remain_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LANGSMITH_TRACING", "true")

    with pytest.raises(ValidationError):
        ResourceIQSettings(_env_file=None)


@pytest.mark.unit
def test_certificate_trust_requires_encryption(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_ENCRYPT", "false")
    monkeypatch.setenv("DB_TRUST_SERVER_CERTIFICATE", "true")

    with pytest.raises(ValidationError):
        ResourceIQSettings(_env_file=None)


@pytest.mark.unit
def test_certificate_trust_is_restricted_to_approved_local_instance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DB_SERVER", r"REMOTE-SQL\PRODUCTION")
    monkeypatch.setenv("DB_ENCRYPT", "true")
    monkeypatch.setenv("DB_TRUST_SERVER_CERTIFICATE", "true")

    with pytest.raises(ValidationError):
        ResourceIQSettings(_env_file=None)


@pytest.mark.unit
def test_certificate_trust_accepts_approved_local_instance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DB_SERVER", r"ANURAGSC-73\SQLEXPRESS01")
    monkeypatch.setenv("DB_ENCRYPT", "true")
    monkeypatch.setenv("DB_TRUST_SERVER_CERTIFICATE", "true")

    settings = ResourceIQSettings(_env_file=None)

    assert settings.db_encrypt is True
    assert settings.db_trust_server_certificate is True


@pytest.mark.unit
def test_log_level_is_allowlisted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "TRACE")

    with pytest.raises(ValidationError):
        ResourceIQSettings(_env_file=None)
