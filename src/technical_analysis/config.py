from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    supabase_url: str
    supabase_service_key: str
    max_workers: int = 3
    start_cash: float = 100_000.0
    commission: float = 0.001
    history_years: int = 5

    history_years: int = 5
    holdout_days: int = 5  # last N candles reserved for validation

    risk_free_rate: float = 0.06  # annual, used in Sharpe
    min_week_return: float = 0.0  # validation passes if holdout return >= this


settings = Settings()
