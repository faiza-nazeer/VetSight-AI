from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# .../backend
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    PROJECT_NAME: str = "VetSight AI"
    API_V1_STR: str = "/api/v1"

    # Not used any more (data lives in MongoDB). Kept only so old imports don't break.
    DATABASE_URL: str = "sqlite:///./vetsight.db"

    # MongoDB, SECRET_KEY and ALGORITHM are read from auth_backend/.env,
    # so both servers always use the same database and the same JWT key.
    # (A backend/.env file, if it exists, is read first and can be overridden.)
    MONGODB_URI: str = ""
    DATABASE_NAME: str = "vetsight_ai"

    SECRET_KEY: str = "change-this-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    model_config = SettingsConfigDict(
        env_file=(
            BACKEND_DIR / ".env",
            BACKEND_DIR / "auth_backend" / ".env",
        ),
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()
