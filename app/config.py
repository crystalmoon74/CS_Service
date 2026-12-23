from pydantic_settings import BaseSettings
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    log_level: str = "INFO"

    model_config = {"env_file": str(BASE_DIR.parent / ".env"), "extra": "ignore"}


settings = Settings()
