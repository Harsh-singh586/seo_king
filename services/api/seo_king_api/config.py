from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "SEO King"
    database_path: Path = Path("data/seo_king.db")
    # Not prefixed like the app's own settings - reads the shared,
    # unprefixed OPENAI_API_KEY already present in .env.
    openai_api_key: str = Field(default="", validation_alias="OPENAI_API_KEY")
    openai_model: str = "gpt-4o-mini"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="SEO_KING_",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
