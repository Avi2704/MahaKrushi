from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # App
    APP_NAME: str = "MahaKrushi AI"
    DEBUG: bool = True
    
    # Auth
    SECRET_KEY: str = "mahakrushi-super-secret-key-2024-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    
    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./mahakrushi.db"
    
    # External APIs (all free, no key needed)
    OPEN_METEO_BASE: str = "https://api.open-meteo.com/v1"
    DATA_GOV_MANDI_URL: str = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
    
    # Cache TTL (seconds)
    WEATHER_CACHE_TTL: int = 600   # 10 minutes
    MANDI_CACHE_TTL: int = 1800    # 30 minutes
    
    class Config:
        env_file = ".env"
        extra = "ignore"

@lru_cache()
def get_settings():
    return Settings()
