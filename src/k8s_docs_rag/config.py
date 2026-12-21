"""Runtime settings, read from environment variables and an optional .env file."""

from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configuration lives here. Nothing is hardcoded elsewhere."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="RAG_", extra="ignore")

    corpus_dir: Path = Path("data/k8s-website/content/en/docs/concepts")
    anthropic_model: str = "claude-haiku-5-5"
    anthropic_api_key: SecretStr | None = Field(default=None, validation_alias="ANTHROPIC_API_KEY")
