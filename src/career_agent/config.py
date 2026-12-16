"""Runtime settings, read from environment variables or a local .env file."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="CAREER_", extra="ignore")

    database_url: str = "sqlite:///./career_agent.db"
    profile_path: str = "profile/profile.yaml"

    # Claude models. Opus 5.5 everywhere by default; point the pre-filter at
    # claude-haiku-5-5 to cut cost once you have measured that quality holds.
    prefilter_model: str = "claude-opus-5-5"
    prefilter_effort: str = "low"
    scoring_model: str = "claude-opus-5-5"
    scoring_effort: str = "medium"
    drafting_model: str = "claude-opus-5-5"
    drafting_effort: str = "high"

    # Job-alert mailbox (IMAP, read-only). Use a dedicated inbox and an app password.
    imap_host: str = ""
    imap_user: str = ""
    imap_password: str = ""
    imap_folder: str = "INBOX"
    imap_days: int = 2

    shortlist_threshold: float = 75.0
    alert_threshold: float = 85.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
