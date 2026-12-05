"""Centralized, validated application configuration for OpsGraph."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_prefix="OPSGRAPH_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    env: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # Database
    database_url: str = Field(
        default="sqlite:///data/opsgraph.db",
        min_length=1,
    )

    # LLM Provider
    llm_provider: Literal["mock", "openai"] = "mock"
    llm_model: str = "gpt-4o-mini"
    llm_api_key: str = ""
    llm_timeout_seconds: int = Field(default=30, gt=0, le=300)

    # Knowledge & Vector Store
    chroma_persist_dir: Path = Path("data/chroma")
    ontology_path: Path = Path("data/ontology/enterprise.ttl")

    @property
    def is_mock_mode(self) -> bool:
        """Return True when the deterministic mock LLM provider is active."""
        return self.llm_provider == "mock"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()