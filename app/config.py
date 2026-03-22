from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    APP_NAME: str = "DeepResearch"
    APP_ENV: str = "development"
    DEBUG: bool = True
    
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost:5432/deepresearch"
    REDIS_URL: str = "redis://localhost:6379/0"
    
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    OAUTH2_CLIENT_ID: Optional[str] = None
    OAUTH2_CLIENT_SECRET: Optional[str] = None
    OAUTH2_AUTHORIZATION_URL: Optional[str] = None
    OAUTH2_TOKEN_URL: Optional[str] = None
    OAUTH2_USERINFO_URL: Optional[str] = None
    OAUTH2_REDIRECT_URI: Optional[str] = None
    
    SSO_ENABLED: bool = False
    SSO_PROVIDER: str = "internal"
    
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_API_BASE: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4-turbo-preview"
    
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE: int = 52428800
    ALLOWED_EXTENSIONS: str = "pdf,docx,xlsx,xls,csv,txt"

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
