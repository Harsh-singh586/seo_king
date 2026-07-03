from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "SEO King"
    database_path: Path = Path("data/seo_king.db")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="SEO_KING_",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
