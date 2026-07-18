"""Loads all settings from environment / .env in one place."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Every secret and tunable the app needs, read from the environment."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    database_url: str = "postgresql+psycopg://middleman:middleman@localhost:5432/middleman"

    # OpenAI (LangGraph agent LLM)
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"

    # LandingAI ADE
    landingai_api_key: str = ""
    landingai_base_url: str = "https://api.va.landing.ai"

    # Vocal Bridge (server-side only)
    vocalbridge_api_key: str = ""
    vocalbridge_base_url: str = "https://vocalbridgeai.com"
    vocalbridge_agent_inbound_id: str = ""   # Middleman Claims Agent (user-facing)
    vocalbridge_agent_outbound_id: str = ""  # Middleman Outbound Agent (provider-facing)

    # Notifications
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    notify_from: str = "middleman@example.com"

    # Storage
    storage_dir: str = "./storage"

    # App
    app_base_url: str = "http://localhost:8000"


@lru_cache
def get_settings() -> Settings:
    """Returns a cached Settings instance so we read the environment once."""
    return Settings()
