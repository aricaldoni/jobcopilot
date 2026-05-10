"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central configuration. All values come from env vars or .env file."""

    # App
    app_name: str = "JobCopilot API"
    debug: bool = False

    # CORS — comma-separated allowed origins
    cors_origins: str = "http://localhost:3000"

    # Database (Supabase Postgres)
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/jobcopilot"

    # Anthropic
    anthropic_api_key: str = ""
    claude_model: str = "claude-sonnet-4-20250514"
    claude_max_tokens: int = 4000

    # Google OAuth
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/google/callback"
    frontend_url: str = "http://localhost:3000"
    secret_key: str = ""

    # Supabase Auth — Project URL from dashboard → Settings → API
    supabase_url: str = ""

    # Rate limiting
    analyze_rate_limit: str = "20/hour"

    # Validation
    max_jd_characters: int = 10_000

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }


settings = Settings()
