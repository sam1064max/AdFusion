"""Application settings loaded from environment variables.

Settings are sourced from environment variables prefixed with ``ADFUSION_``.
For example, ``ADFUSION_DATABASE_URL`` overrides ``DATABASE_URL``.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for the AdFusion decision engine.

    Values are resolved in order: constructor kwargs → environment variables → defaults.
    Environment variables use the ``ADFUSION_`` prefix (case-insensitive).
    """

    model_config = SettingsConfigDict(
        env_prefix="ADFUSION_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    # ── Datastore ──────────────────────────────────────────────────────
    DATABASE_URL: str = "sqlite+aiosqlite:///./adfusion.db"

    # ── SLM / LLM pipeline knobs ──────────────────────────────────────
    SLM_TOP_K: int = 10
    LLM_TOP_K: int = 3
    MAX_LATENCY_MS: float = 50.0
    SLM_MODEL_NAME: str = "slm-ad-filter"
    LLM_MODEL_NAME: str = "llm-ad-reranker"

    # ── Budget & frequency ─────────────────────────────────────────────
    DEFAULT_BUDGET_UTILIZATION_TARGET: float = 0.8
    FREQUENCY_CAP_DEFAULT: int = 5

    # ── Server ─────────────────────────────────────────────────────────
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    # ── Observability ──────────────────────────────────────────────────
    LOG_LEVEL: str = "INFO"


settings = Settings()
