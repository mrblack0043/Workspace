"""
Main FastAPI application for Loki V3.0.0 Server
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List
from fastapi import FastAPI, HTTPException, Depends, status, WebSocket, WebSocketDisconnect
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from config.settings import settings
from config.database import get_db, init_db
from models.database import License, BotInstance, ActivityLog
from schemas.api import (
    LicenseValidation, AuthResponse, AuthToken, BotInstanceCreate,
    BotInstanceResponse, APIResponse, HealthCheck, WebSocketMessage,
    BotConfig, BotStatus
)
from utils.auth import jwt_manager, license_manager, security_utils
from app.bot_manager import bot_manager

# Logging setup
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(settings.log_file) if settings.log_file else logging.NullHandler()
    ]
)
logger = logging.getLogger(__name__)

# Security
security = HTTPBearer()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting Loki V3.0.0 Server")
    await init_db()
    yield
    # Shutdown
    logger.info("Shutting down Loki V3.0.0 Server")

# FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Server-Client Telegram Bot System with Licensing",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict = {}
    
    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info(f"Client {client_id} connected via WebSocket")
    
    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            logger.info(f"Client {client_id} disconnected from WebSocket")
    
    async def send_personal_message(self, message: dict, client_id: str):
        if client_id in self.active_connections:
            try:
                await self.active_connections[client_id].send_json(message)
            except Exception as e:
                logger.error(f"Error sending message to {client_id}: {e}")
                self.disconnect(client_id)
    
    async def broadcast(self, message: dict):
        for client_id, connection in self.active_connections.items():
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to {client_id}: {e}")

manager = ConnectionManager()

# Authentication dependency
async def get_current_license(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> License:
    """Get current authenticated license from JWT token"""
    token = credentials.credentials
    payload = jwt_manager.verify_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token"
        )
    
    license_id = payload.get("license_id")
    if not license_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload"
        )
    
    # Get license from database
    result = await db.execute(select(License).where(License.id == license_id))
    license_obj = result.scalar_one_or_none()
    
    if not license_obj:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="License not found"
        )
    
    if not license_obj.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="License is inactive"
        )
    
    if security_utils.is_license_expired(license_obj.expires_at):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="License has expired"
        )
    
    return license_obj

# API Routes

@app.post("/api/auth/validate-license", response_model=AuthResponse)
async def validate_license(
    license_data: LicenseValidation,
    db: AsyncSession = Depends(get_db)
):
    """Validate license and return authentication token"""
    try:
        # Check license format
        if not license_manager.validate_license_format(license_data.license_key):
            return AuthResponse(
                success=False,
                message="Invalid license key format"
            )
        
        # Find license in database
        result = await db.execute(
            select(License).where(
                License.phone_number == license_data.phone_number,
                License.license_key == license_data.license_key
            )
        )
        license_obj = result.scalar_one_or_none()
        
        if not license_obj:
            return AuthResponse(
                success=False,
                message="Invalid license credentials"
            )
        
        if not license_obj.is_active:
            return AuthResponse(
                success=False,
                message="License is inactive"
            )
        
        if security_utils.is_license_expired(license_obj.expires_at):
            return AuthResponse(
                success=False,
                message="License has expired"
            )
        
        # Update hardware fingerprint if provided
        if license_data.hardware_fingerprint:
            license_obj.hardware_fingerprint = license_data.hardware_fingerprint
        
        # Update last activity
        license_obj.last_activity = datetime.utcnow()
        await db.commit()
        
        # Create JWT token
        token_data = {
            "license_id": str(license_obj.id),
            "phone_number": license_obj.phone_number,
            "subscription_type": license_obj.subscription_type
        }
        
        access_token = jwt_manager.create_access_token(token_data)
        
        auth_token = AuthToken(
            access_token=access_token,
            expires_in=settings.access_token_expire_minutes * 60,
            license_id=str(license_obj.id),
            subscription_type=license_obj.subscription_type
        )
        
        logger.info(f"License validated successfully for {license_obj.phone_number}")
        
        return AuthResponse(
            success=True,
            token=auth_token,
            message="Authentication successful"
        )
        
    except Exception as e:
        logger.error(f"Error validating license: {e}")
        return AuthResponse(
            success=False,
            message="Internal server error"
        )

@app.post("/api/bot/create", response_model=APIResponse)
async def create_bot_instance(
    bot_data: BotInstanceCreate,
    current_license: License = Depends(get_current_license),
    db: AsyncSession = Depends(get_db)
):
    """Create a new bot instance for authenticated license"""
    try:
        # Check bot limits
        result = await db.execute(
            select(BotInstance).where(BotInstance.license_id == current_license.id)
        )
        existing_bots = result.scalars().all()
        
        if len(existing_bots) >= current_license.max_concurrent_bots:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"License allows maximum {current_license.max_concurrent_bots} bot instances"
            )
        
        # Create new bot instance
        bot_instance = BotInstance(
            license_id=current_license.id,
            bot_token=bot_data.config.bot_token,
            user_id=bot_data.config.user_id,
            webhook_url=bot_data.config.webhook_url,
            config=bot_data.config.dict(),
            status=BotStatus.STOPPED
        )
        
        db.add(bot_instance)
        await db.commit()
        await db.refresh(bot_instance)
        
        # Log activity
        log_entry = ActivityLog(
            bot_instance_id=bot_instance.id,
            license_id=current_license.id,
            event_type="bot_created",
            message=f"Bot instance created with token {bot_data.config.bot_token[:10]}..."
        )
        db.add(log_entry)
        await db.commit()
        
        logger.info(f"Bot instance created: {bot_instance.id}")
        
        return APIResponse(
            success=True,
            message="Bot instance created successfully",
            data={"bot_id": str(bot_instance.id)}
        )
        
    except Exception as e:
        logger.error(f"Error creating bot instance: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create bot instance"
        )

@app.get("/api/bot/list", response_model=List[BotInstanceResponse])
async def list_bot_instances(
    current_license: License = Depends(get_current_license),
    db: AsyncSession = Depends(get_db)
):
    """List all bot instances for authenticated license"""
    result = await db.execute(
        select(BotInstance).where(BotInstance.license_id == current_license.id)
    )
    bot_instances = result.scalars().all()
    
    return [
        BotInstanceResponse(
            id=str(bot.id),
            license_id=str(bot.license_id),
            status=bot.status,
            config=bot.config,
            statistics=bot.statistics,
            created_at=bot.created_at,
            updated_at=bot.updated_at,
            last_activity=bot.last_activity
        )
        for bot in bot_instances
    ]

@app.post("/api/bot/{bot_id}/start", response_model=APIResponse)
async def start_bot_instance(
    bot_id: str,
    current_license: License = Depends(get_current_license),
    db: AsyncSession = Depends(get_db)
):
    """Start a specific bot instance"""
    # Verify bot belongs to current license
    result = await db.execute(
        select(BotInstance).where(
            BotInstance.id == bot_id,
            BotInstance.license_id == current_license.id
        )
    )
    bot_instance = result.scalar_one_or_none()
    
    if not bot_instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot instance not found"
        )
    
    success = await bot_manager.start_bot(bot_id)
    
    if success:
        return APIResponse(
            success=True,
            message="Bot started successfully"
        )
    else:
        return APIResponse(
            success=False,
            message="Failed to start bot"
        )

@app.post("/api/bot/{bot_id}/stop", response_model=APIResponse)
async def stop_bot_instance(
    bot_id: str,
    current_license: License = Depends(get_current_license),
    db: AsyncSession = Depends(get_db)
):
    """Stop a specific bot instance"""
    # Verify bot belongs to current license
    result = await db.execute(
        select(BotInstance).where(
            BotInstance.id == bot_id,
            BotInstance.license_id == current_license.id
        )
    )
    bot_instance = result.scalar_one_or_none()
    
    if not bot_instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot instance not found"
        )
    
    success = await bot_manager.stop_bot(bot_id)
    
    if success:
        return APIResponse(
            success=True,
            message="Bot stopped successfully"
        )
    else:
        return APIResponse(
            success=False,
            message="Failed to stop bot"
        )

@app.get("/api/bot/{bot_id}/status", response_model=APIResponse)
async def get_bot_instance_status(
    bot_id: str,
    current_license: License = Depends(get_current_license),
    db: AsyncSession = Depends(get_db)
):
    """Get status of a specific bot instance"""
    # Verify bot belongs to current license
    result = await db.execute(
        select(BotInstance).where(
            BotInstance.id == bot_id,
            BotInstance.license_id == current_license.id
        )
    )
    bot_instance = result.scalar_one_or_none()
    
    if not bot_instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot instance not found"
        )
    
    status_data = await bot_manager.get_bot_status(bot_id)
    
    return APIResponse(
        success=True,
        message="Status retrieved successfully",
        data=status_data
    )

@app.get("/api/health", response_model=HealthCheck)
async def health_check(db: AsyncSession = Depends(get_db)):
    """Health check endpoint"""
    try:
        # Test database connection
        await db.execute(select(1))
        db_healthy = True
    except Exception:
        db_healthy = False
    
    # Count active bots
    try:
        result = await db.execute(
            select(BotInstance).where(BotInstance.status == BotStatus.RUNNING)
        )
        active_bots = len(result.scalars().all())
    except Exception:
        active_bots = 0
    
    return HealthCheck(
        database=db_healthy,
        redis=True,  # TODO: Implement Redis health check
        active_bots=active_bots
    )

@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """WebSocket endpoint for real-time communication"""
    await manager.connect(websocket, client_id)
    try:
        while True:
            data = await websocket.receive_json()
            # Handle incoming WebSocket messages
            logger.info(f"Received WebSocket message from {client_id}: {data}")
            
            # Echo back for now (implement actual command handling)
            await manager.send_personal_message({
                "type": "response",
                "data": {"message": "Message received"},
                "timestamp": datetime.utcnow().isoformat()
            }, client_id)
            
    except WebSocketDisconnect:
        manager.disconnect(client_id)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )