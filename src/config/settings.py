"""Application settings loaded from environment / .env."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List, Optional, Union

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]

_DEFAULT_CORS_ORIGINS = (
    "http://localhost:3000,"
    "http://127.0.0.1:3000,"
    "http://localhost:3001,"
    "http://127.0.0.1:3001"
)


class Settings(BaseSettings):
    """Runtime configuration. Secrets stay in env vars — never hardcode them."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM (Groq OpenAI-compatible API)
    # Prefer LLM_API_KEY; GROQ_API_KEY is accepted as a fallback alias.
    llm_api_key: str = Field(default="", alias="LLM_API_KEY")
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    llm_base_url: str = Field(
        default="https://api.groq.com/openai/v1",
        alias="LLM_BASE_URL",
    )
    llm_model: str = Field(default="openai/gpt-oss-20b", alias="LLM_MODEL")
    llm_temperature: float = Field(default=0.2, alias="LLM_TEMPERATURE")
    llm_max_tokens: int = Field(default=1200, alias="LLM_MAX_TOKENS")
    llm_timeout_seconds: float = Field(default=30.0, alias="LLM_TIMEOUT_SECONDS")
    llm_max_retries: int = Field(default=1, alias="LLM_MAX_RETRIES")
    llm_allow_filter_fallback: bool = Field(
        default=True,
        alias="LLM_ALLOW_FILTER_FALLBACK",
    )
    max_additional_preferences_chars: int = Field(
        default=500,
        alias="MAX_ADDITIONAL_PREFERENCES_CHARS",
    )
    max_explanation_chars: int = Field(default=280, alias="MAX_EXPLANATION_CHARS")

    # App server
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    # Railway / PaaS inject PORT; when set it wins over APP_PORT (see bind_port).
    port: Optional[int] = Field(default=None, alias="PORT")
    app_debug: bool = Field(default=False, alias="APP_DEBUG")

    # Comma-separated browser origins allowed to call the API (Vercel + local Next.js).
    cors_origins: str = Field(default=_DEFAULT_CORS_ORIGINS, alias="CORS_ORIGINS")
    # Optional regex for preview URLs, e.g. https://.*\.vercel\.app
    # (FastAPI allow_origins does not treat * inside a host as a wildcard.)
    cors_origin_regex: Optional[str] = Field(default=None, alias="CORS_ORIGIN_REGEX")

    # Pipeline
    candidate_cap: int = Field(default=30, alias="CANDIDATE_CAP")
    default_result_limit: int = Field(default=5, alias="DEFAULT_RESULT_LIMIT")
    max_result_limit: int = Field(default=10, alias="MAX_RESULT_LIMIT")

    # Data
    processed_data_path: Path = Field(
        default=Path("data/processed/restaurants.parquet"),
        alias="PROCESSED_DATA_PATH",
    )

    @field_validator("processed_data_path", mode="before")
    @classmethod
    def _resolve_processed_path(cls, value: Union[str, Path]) -> Path:
        path = Path(value)
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        return path

    @property
    def project_root(self) -> Path:
        return PROJECT_ROOT

    @property
    def bind_port(self) -> int:
        """Port to listen on: platform PORT (Railway) wins over APP_PORT."""
        if self.port is not None:
            return self.port
        # Fallback if Settings was constructed without PORT but the env is set
        # (e.g. after process start in some PaaS setups).
        raw = os.environ.get("PORT")
        if raw:
            try:
                return int(raw)
            except ValueError:
                pass
        return self.app_port

    @property
    def cors_origin_list(self) -> List[str]:
        """Parsed CORS allow-list from CORS_ORIGINS."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_llm_api_key(self) -> str:
        """LLM_API_KEY wins; otherwise fall back to GROQ_API_KEY."""
        primary = self.llm_api_key.strip()
        if primary:
            return primary
        return self.groq_api_key.strip()

    @property
    def llm_configured(self) -> bool:
        return bool(self.resolved_llm_api_key)

    @property
    def processed_data_exists(self) -> bool:
        return self.processed_data_path.is_file()

    def configuration_issues(self) -> List[str]:
        """Non-fatal bootstrap warnings; used for graceful degraded startup."""
        issues: List[str] = []
        if not self.llm_configured:
            issues.append(
                "LLM_API_KEY (or GROQ_API_KEY) is not set. Copy .env.example to .env "
                "and add a Groq key before using LLM-backed recommendations."
            )
        if not self.processed_data_exists:
            issues.append(
                f"Processed dataset not found at {self.processed_data_path}. "
                "Run data ingestion (Phase 1) before serving recommendations."
            )
        if self.candidate_cap < 1:
            issues.append("CANDIDATE_CAP must be >= 1.")
        if self.max_result_limit < 1:
            issues.append("MAX_RESULT_LIMIT must be >= 1.")
        if self.default_result_limit < 1 or self.default_result_limit > self.max_result_limit:
            issues.append(
                "DEFAULT_RESULT_LIMIT must be between 1 and MAX_RESULT_LIMIT."
            )
        return issues


@lru_cache
def get_settings() -> Settings:
    return Settings()
