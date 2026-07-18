"""
Application settings and configuration
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import validator
from functools import lru_cache

class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # Server settings
    app_name: str = "Loki V3.0.0 Server"
    app_version: str = "3.0.0"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Security settings
    secret_key: str = "your-super-secret-key-change-this-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    license_expire_days: int = 365
    
    # Database settings
    database_url: str = "postgresql+asyncpg://postgres:password@localhost:5432/loki"
    redis_url: str = "redis://localhost:6379"
    
    # Telegram API settings (default values, can be overridden)
    telegram_api_id: int = 15442190
    telegram_api_hash: str = "eb69c94027850b40964f7c0dba5bdcb0"
    
    # Bot instance limits
    max_bots_per_license: int = 1
    bot_session_timeout: int = 3600  # 1 hour
    
    # Webhook settings
    webhook_timeout: int = 30
    webhook_retries: int = 3
    webhook_retry_delay: int = 1
    
    # Logging
    log_level: str = "INFO"
    log_file: Optional[str] = "loki_server.log"
    
    # License generation
    license_encryption_key: Optional[str] = None
    
    @validator('license_encryption_key', pre=True)
    def generate_license_key(cls, v):
        if v is None:
            import secrets
            return secrets.token_urlsafe(32)
        return v
    
    class Config:
        env_file = ".env"
        env_prefix = "LOKI_"

@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings"""
    return Settings()

# Global settings instance
settings = get_settings()