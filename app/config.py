from functools import lru_cache
from pydantic import BaseModel
from typing import Optional
import os
from dotenv import load_dotenv

# Load variables from a local .env if present
load_dotenv()


class AppSettings(BaseModel):
    # A handful of environment‑driven settings. Defaults are fine for local dev.
    appName: str = os.getenv("APP_NAME", "Meal Calorie Count API")
    appEnv: str = os.getenv("APP_ENV", "development")

    jwtSecret: str = os.getenv("JWT_SECRET", "change-this-secret")
    jwtAlgorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    accessTokenExpireMinutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

    databaseUrl: Optional[str] = os.getenv("DATABASE_URL")

    usdaApiKey: Optional[str] = os.getenv("USDA_API_KEY")
    usdaPageSize: int = int(os.getenv("USDA_PAGE_SIZE", "5"))

    rateLimitMax: int = int(os.getenv("RATE_LIMIT_MAX", "15"))
    rateLimitWindowSeconds: int = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))

    # If true (or no USDA key), we'll use a small built‑in sample instead of calling the API.
    useFakeUsda: bool = os.getenv("USE_FAKE_USDA", "0") == "1"


@lru_cache(maxsize=1)
def getSettings() -> AppSettings:
    """Return settings once; avoids re-parsing env vars per request."""
    return AppSettings()


