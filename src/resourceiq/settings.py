"""Validated local environment settings for ResourceIQ AI."""

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
LOCAL_DEVELOPMENT_SQL_SERVER = r"ANURAGSC-73\SQLEXPRESS01"


class DatabaseSettings(BaseModel):
    server: str = ""
    name: str = "ResourceIQ_DB"
    database_schema: str = "dbo"
    auth_mode: Literal["WINDOWS", "SQL"] = "WINDOWS"
    user: str = ""
    password: SecretStr | None = None
    driver: str = "ODBC Driver 18 for SQL Server"
    encrypt: bool = True
    trust_server_certificate: bool = False

    @model_validator(mode="after")
    def validate_auth(self) -> "DatabaseSettings":
        if self.auth_mode == "SQL":
            if not self.user or self.password is None:
                raise ValueError("SQL authentication requires DB_USER and DB_PASSWORD")
        if self.trust_server_certificate and not self.encrypt:
            raise ValueError("certificate trust requires encrypted SQL connections")
        return self


class GroqSettings(BaseModel):
    api_key: SecretStr | None = None
    model_id: str = "openai/gpt-oss-120b"
    timeout_seconds: int = Field(default=12, ge=1, le=120)


class EmbeddingSettings(BaseModel):
    model_id: str = "sentence-transformers/all-MiniLM-L6-v2"
    revision: str | None = None
    hf_token: SecretStr | None = None


class ChromaSettings(BaseModel):
    persist_dir: str = "data/chroma"
    manifest_path: str = "data/chroma/active_manifest.json"


class ResourceIQSettings(BaseSettings):
    db_server: str = ""
    db_name: str = "ResourceIQ_DB"
    db_schema: str = "dbo"
    db_auth_mode: Literal["WINDOWS", "SQL"] = "WINDOWS"
    db_user: str = ""
    db_password: SecretStr | None = None
    odbc_driver_name: str = "ODBC Driver 18 for SQL Server"
    db_encrypt: bool = True
    db_trust_server_certificate: bool = False

    groq_api_key: SecretStr | None = None
    groq_model_id: str = "openai/gpt-oss-120b"
    hf_embedding_model_id: str = "sentence-transformers/all-MiniLM-L6-v2"
    hf_embedding_revision: str | None = None
    hf_token: SecretStr | None = None

    chroma_persist_dir: str = "data/chroma"
    chroma_manifest_path: str = "data/chroma/active_manifest.json"
    dataset_version: str = "RESOURCEIQ-V1-SYN-001"
    langsmith_tracing: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    sql_timeout_seconds: int = Field(default=5, ge=1, le=60)
    llm_timeout_seconds: int = Field(default=12, ge=1, le=120)
    turn_timeout_seconds: int = Field(default=20, ge=1, le=300)
    retrieval_top_k: int = Field(default=3, ge=1, le=5)

    model_config = SettingsConfigDict(
        env_file=REPOSITORY_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="forbid",
        case_sensitive=False,
    )

    @model_validator(mode="after")
    def validate_sql(self) -> "ResourceIQSettings":
        if self.db_auth_mode == "SQL" and (
            not self.db_server
            or not self.db_user
            or self.db_password is None
        ):
            raise ValueError("SQL authentication requires DB_SERVER, DB_USER and DB_PASSWORD")
        if self.db_trust_server_certificate:
            if not self.db_encrypt:
                raise ValueError("certificate trust requires encrypted SQL connections")
            if self.db_server.casefold() != LOCAL_DEVELOPMENT_SQL_SERVER.casefold():
                raise ValueError(
                    "DB_TRUST_SERVER_CERTIFICATE=true is restricted to the approved "
                    "local ANURAGSC-73\\SQLEXPRESS01 development instance"
                )
        if self.langsmith_tracing:
            raise ValueError("LANGSMITH_TRACING must be false for V1")
        return self

    @property
    def database(self) -> DatabaseSettings:
        return DatabaseSettings(
            server=self.db_server,
            name=self.db_name,
            database_schema=self.db_schema,
            auth_mode=self.db_auth_mode,
            user=self.db_user,
            password=self.db_password,
            driver=self.odbc_driver_name,
            encrypt=self.db_encrypt,
            trust_server_certificate=self.db_trust_server_certificate,
        )

    @property
    def groq(self) -> GroqSettings:
        return GroqSettings(
            api_key=self.groq_api_key,
            model_id=self.groq_model_id,
            timeout_seconds=self.llm_timeout_seconds,
        )

    @property
    def embedding(self) -> EmbeddingSettings:
        return EmbeddingSettings(
            model_id=self.hf_embedding_model_id,
            revision=self.hf_embedding_revision or None,
            hf_token=self.hf_token,
        )

    @property
    def chroma(self) -> ChromaSettings:
        return ChromaSettings(
            persist_dir=self.chroma_persist_dir,
            manifest_path=self.chroma_manifest_path,
        )

    def safe_dict(self) -> dict[str, object]:
        data = self.model_dump()
        for key in (
            "db_password",
            "groq_api_key",
            "hf_token",
        ):
            if data.get(key) is not None:
                data[key] = "***REDACTED***"
        return data
