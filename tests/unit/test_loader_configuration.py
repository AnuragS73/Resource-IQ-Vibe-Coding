import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import load_employee_data as loader
from resourceiq.settings import ResourceIQSettings


@pytest.mark.unit
def test_windows_auth_connection_uses_validated_shared_settings() -> None:
    settings = ResourceIQSettings(
        _env_file=None,
        db_server=r"synthetic-host\SQLEXPRESS",
        db_name="ResourceIQ_DB",
        db_schema="dbo",
        db_auth_mode="WINDOWS",
        odbc_driver_name="ODBC Driver 18 for SQL Server",
        db_encrypt=True,
        db_trust_server_certificate=False,
    )

    connection_string = loader.build_odbc_connection_string(settings, "master")

    assert "Trusted_Connection=yes" in connection_string
    assert "DATABASE={master}" in connection_string
    assert "Encrypt=yes" in connection_string
    assert "TrustServerCertificate=no" in connection_string
    assert "UID=" not in connection_string
    assert "PWD=" not in connection_string


@pytest.mark.unit
def test_loader_refuses_wrong_target_database_or_schema(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_SERVER", r"synthetic-host\SQLEXPRESS")
    monkeypatch.setenv("DB_NAME", "OtherDatabase")
    monkeypatch.setenv("DB_SCHEMA", "dbo")

    with pytest.raises(loader.LoadError, match="configured target"):
        loader.load_settings(None)
