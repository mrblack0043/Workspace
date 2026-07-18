"""
Pydantic schemas for API requests and responses
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, validator
from enum import Enum

class SubscriptionType(str, Enum):
    BASIC = "basic"
    PREMIUM = "premium"
    ENTERPRISE = "enterprise"

class BotStatus(str, Enum):
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    ERROR = "error"
    DISCONNECTED = "disconnected"

class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"

# License schemas
class LicenseCreate(BaseModel):
    phone_number: str = Field(..., regex=r"^\+[1-9]\d{1,14}$")
    client_name: str = Field(..., min_length=1, max_length=100)
    subscription_type: SubscriptionType = SubscriptionType.BASIC
    max_concurrent_bots: int = Field(default=1, ge=1, le=10)
    expires_in_days: int = Field(default=365, ge=1, le=3650)

class LicenseValidation(BaseModel):
    phone_number: str = Field(..., regex=r"^\+[1-9]\d{1,14}$")
    license_key: str = Field(..., min_length=32, max_length=255)
    hardware_fingerprint: Optional[str] = Field(None, max_length=255)

class LicenseResponse(BaseModel):
    id: str
    phone_number: str
    client_name: Optional[str]
    subscription_type: str
    max_concurrent_bots: int
    created_at: datetime
    expires_at: datetime
    is_active: bool
    last_activity: Optional[datetime]

    class Config:
        from_attributes = True

class LicenseStatus(BaseModel):
    is_valid: bool
    expires_at: Optional[datetime]
    subscription_type: Optional[str]
    max_concurrent_bots: Optional[int]
    current_bot_count: Optional[int]
    message: str

# Authentication schemas
class AuthToken(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    license_id: str
    subscription_type: str

class AuthResponse(BaseModel):
    success: bool
    token: Optional[AuthToken]
    message: str

# Bot configuration schemas
class BotConfig(BaseModel):
    bot_token: str = Field(..., regex=r"^\d+:[A-Za-z0-9_-]+$")
    user_id: str = Field(..., regex=r"^\d+$")
    webhook_url: Optional[str] = Field(None, regex=r"^https?://.*")
    custom_triggers: List[str] = Field(default_factory=list)
    retry_attempts: int = Field(default=3, ge=1, le=10)
    retry_delay: int = Field(default=1, ge=1, le=60)
    enable_media_processing: bool = True
    enable_webhook: bool = True
    enable_user_forwarding: bool = True

class BotInstanceCreate(BaseModel):
    config: BotConfig
    name: Optional[str] = Field(None, max_length=100)

class BotInstanceUpdate(BaseModel):
    config: Optional[BotConfig]
    name: Optional[str] = Field(None, max_length=100)

class BotInstanceResponse(BaseModel):
    id: str
    license_id: str
    status: BotStatus
    config: Dict[str, Any]
    statistics: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    last_activity: Optional[datetime]

    class Config:
        from_attributes = True

# Statistics schemas
class BotStatistics(BaseModel):
    media_processed: int = 0
    successful_uploads: int = 0
    failed_uploads: int = 0
    webhook_calls: int = 0
    webhook_failures: int = 0
    user_forwards: int = 0
    errors_count: int = 0
    uptime_seconds: int = 0
    last_activity: Optional[datetime]
    success_rate: float = 0.0
    messages_per_hour: float = 0.0

class StatisticsResponse(BaseModel):
    bot_id: str
    statistics: BotStatistics
    period_start: datetime
    period_end: datetime

# WebSocket message schemas
class WebSocketMessage(BaseModel):
    type: str
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class BotStatusUpdate(BaseModel):
    bot_id: str
    status: BotStatus
    message: Optional[str]
    statistics: Optional[BotStatistics]

class ActivityLogEntry(BaseModel):
    id: str
    bot_instance_id: Optional[str]
    timestamp: datetime
    level: LogLevel
    event_type: str
    message: str
    details: Optional[Dict[str, Any]]

    class Config:
        from_attributes = True

# API response schemas
class APIResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None

class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    details: Optional[Dict[str, Any]] = None

class HealthCheck(BaseModel):
    status: str = "healthy"
    version: str = "3.0.0"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    database: bool = False
    redis: bool = False
    active_bots: int = 0