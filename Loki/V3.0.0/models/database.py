"""
Database models for Loki V3.0.0
"""
import uuid
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import Column, String, DateTime, Boolean, Integer, Text, ForeignKey, JSON, LargeBinary
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from config.database import Base

class License(Base):
    """License model for client authentication"""
    __tablename__ = "licenses"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    phone_number = Column(String(20), unique=True, nullable=False, index=True)
    license_key = Column(String(255), unique=True, nullable=False, index=True)
    client_name = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    is_active = Column(Boolean, default=True)
    max_concurrent_bots = Column(Integer, default=1)
    subscription_type = Column(String(50), default="basic")
    hardware_fingerprint = Column(String(255), nullable=True)
    last_activity = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    bot_instances = relationship("BotInstance", back_populates="license", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<License(phone={self.phone_number}, type={self.subscription_type}, active={self.is_active})>"

class BotInstance(Base):
    """Bot instance model for individual bot configurations"""
    __tablename__ = "bot_instances"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    license_id = Column(UUID(as_uuid=True), ForeignKey("licenses.id"), nullable=False)
    bot_token = Column(String(255), nullable=False)
    user_id = Column(String(50), nullable=False)  # Telegram user ID as string
    webhook_url = Column(Text, nullable=True)
    status = Column(String(20), default="stopped")  # stopped, starting, running, stopping, error
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_activity = Column(DateTime(timezone=True), nullable=True)
    config = Column(JSON, default=dict)  # Bot configuration as JSON
    statistics = Column(JSON, default=dict)  # Bot statistics as JSON
    
    # Relationships
    license = relationship("License", back_populates="bot_instances")
    sessions = relationship("BotSession", back_populates="bot_instance", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<BotInstance(id={self.id}, status={self.status}, license_id={self.license_id})>"

class BotSession(Base):
    """Bot session storage for TDLib persistence"""
    __tablename__ = "bot_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    bot_instance_id = Column(UUID(as_uuid=True), ForeignKey("bot_instances.id"), nullable=False)
    session_data = Column(LargeBinary, nullable=False)  # Encrypted session data
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    bot_instance = relationship("BotInstance", back_populates="sessions")
    
    def __repr__(self):
        return f"<BotSession(id={self.id}, bot_instance_id={self.bot_instance_id})>"

class ActivityLog(Base):
    """Activity logging for bot instances"""
    __tablename__ = "activity_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    bot_instance_id = Column(UUID(as_uuid=True), ForeignKey("bot_instances.id"), nullable=True)
    license_id = Column(UUID(as_uuid=True), ForeignKey("licenses.id"), nullable=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    level = Column(String(20), default="INFO")  # INFO, WARNING, ERROR, DEBUG
    event_type = Column(String(50), nullable=False)  # bot_start, bot_stop, media_processed, etc.
    message = Column(Text, nullable=False)
    details = Column(JSON, nullable=True)  # Additional event details
    
    def __repr__(self):
        return f"<ActivityLog(id={self.id}, level={self.level}, event_type={self.event_type})>"