from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ANTHROPIC_API_KEY: str = ""
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_ADMIN_ID: int = 0
    TELEGRAM_COMMUNITY_CHANNEL: str = ""
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    CRON_SECRET: str = ""
    DAILY_MSG_LIMIT: int = 30
    FLAG_THRESHOLD: int = 3
    ASIAN_GROCER_URLS: str = "[]"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
