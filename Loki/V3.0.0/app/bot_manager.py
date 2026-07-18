"""
Bot Instance Manager - Handles multiple isolated bot instances
"""
import asyncio
import logging
import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional, Any, List
from asyncio import create_task, gather
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from telethon import TelegramClient, events
from telethon.sessions import StringSession
import httpx
import os

from config.settings import settings
from config.database import AsyncSessionLocal
from models.database import BotInstance, BotSession, ActivityLog, License
from schemas.api import BotStatus, BotStatistics

class BotStatistics:
    """Statistics tracking for bot instances"""
    def __init__(self):
        self.media_processed: int = 0
        self.successful_uploads: int = 0
        self.failed_uploads: int = 0
        self.webhook_calls: int = 0
        self.webhook_failures: int = 0
        self.user_forwards: int = 0
        self.errors_count: int = 0
        self.uptime_seconds: int = 0
        self.last_activity: Optional[datetime] = None
        self.success_rate: float = 0.0
        self.messages_per_hour: float = 0.0
    
    def dict(self) -> Dict[str, Any]:
        return {
            "media_processed": self.media_processed,
            "successful_uploads": self.successful_uploads,
            "failed_uploads": self.failed_uploads,
            "webhook_calls": self.webhook_calls,
            "webhook_failures": self.webhook_failures,
            "user_forwards": self.user_forwards,
            "errors_count": self.errors_count,
            "uptime_seconds": self.uptime_seconds,
            "last_activity": self.last_activity,
            "success_rate": self.success_rate,
            "messages_per_hour": self.messages_per_hour
        }

logger = logging.getLogger(__name__)

class BotInstanceManager:
    """Manages multiple isolated bot instances"""
    
    def __init__(self):
        self.active_bots: Dict[str, 'LokiBotInstance'] = {}
        self.session_factory = AsyncSessionLocal
        
    async def start_bot(self, bot_id: str) -> bool:
        """Start a specific bot instance"""
        try:
            async with self.session_factory() as db:
                # Get bot instance from database
                result = await db.execute(select(BotInstance).where(BotInstance.id == bot_id))
                bot_instance = result.scalar_one_or_none()
                
                if not bot_instance:
                    logger.error(f"Bot instance {bot_id} not found")
                    return False
                
                if bot_instance.status == BotStatus.RUNNING:
                    logger.warning(f"Bot {bot_id} is already running")
                    return True
                
                # Update status to starting
                bot_instance.status = BotStatus.STARTING
                await db.commit()
                
                # Create and start bot
                loki_bot = LokiBotInstance(bot_instance, db)
                success = await loki_bot.start()
                
                if success:
                    self.active_bots[bot_id] = loki_bot
                    bot_instance.status = BotStatus.RUNNING
                    bot_instance.last_activity = datetime.utcnow()
                    
                    # Log activity
                    log_entry = ActivityLog(
                        bot_instance_id=bot_instance.id,
                        license_id=bot_instance.license_id,
                        event_type="bot_started",
                        message=f"Bot instance {bot_id} started successfully"
                    )
                    db.add(log_entry)
                else:
                    bot_instance.status = BotStatus.ERROR
                
                await db.commit()
                return success
                
        except Exception as e:
            logger.error(f"Error starting bot {bot_id}: {e}")
            await self._update_bot_status(bot_id, BotStatus.ERROR)
            return False
    
    async def stop_bot(self, bot_id: str) -> bool:
        """Stop a specific bot instance"""
        try:
            async with self.session_factory() as db:
                # Update status to stopping
                await db.execute(
                    update(BotInstance)
                    .where(BotInstance.id == bot_id)
                    .values(status=BotStatus.STOPPING)
                )
                await db.commit()
                
                # Stop the bot if it's active
                if bot_id in self.active_bots:
                    await self.active_bots[bot_id].stop()
                    del self.active_bots[bot_id]
                
                # Update status to stopped
                await db.execute(
                    update(BotInstance)
                    .where(BotInstance.id == bot_id)
                    .values(status=BotStatus.STOPPED, last_activity=datetime.utcnow())
                )
                await db.commit()
                
                # Log activity
                async with self.session_factory() as log_db:
                    result = await log_db.execute(select(BotInstance).where(BotInstance.id == bot_id))
                    bot_instance = result.scalar_one_or_none()
                    
                    if bot_instance:
                        log_entry = ActivityLog(
                            bot_instance_id=bot_instance.id,
                            license_id=bot_instance.license_id,
                            event_type="bot_stopped",
                            message=f"Bot instance {bot_id} stopped successfully"
                        )
                        log_db.add(log_entry)
                        await log_db.commit()
                
                logger.info(f"Bot {bot_id} stopped successfully")
                return True
                
        except Exception as e:
            logger.error(f"Error stopping bot {bot_id}: {e}")
            return False
    
    async def get_bot_status(self, bot_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a bot instance"""
        try:
            async with self.session_factory() as db:
                result = await db.execute(select(BotInstance).where(BotInstance.id == bot_id))
                bot_instance = result.scalar_one_or_none()
                
                if not bot_instance:
                    return None
                
                # Get real-time statistics if bot is active
                if bot_id in self.active_bots:
                    stats = self.active_bots[bot_id].get_statistics()
                else:
                    stats = bot_instance.statistics or {}
                
                return {
                    "id": str(bot_instance.id),
                    "status": bot_instance.status,
                    "statistics": stats,
                    "last_activity": bot_instance.last_activity,
                    "config": bot_instance.config
                }
                
        except Exception as e:
            logger.error(f"Error getting bot status {bot_id}: {e}")
            return None
    
    async def update_bot_config(self, bot_id: str, new_config: Dict[str, Any]) -> bool:
        """Update bot configuration"""
        try:
            async with self.session_factory() as db:
                await db.execute(
                    update(BotInstance)
                    .where(BotInstance.id == bot_id)
                    .values(config=new_config, updated_at=datetime.utcnow())
                )
                await db.commit()
                
                # If bot is running, restart it with new config
                if bot_id in self.active_bots:
                    await self.stop_bot(bot_id)
                    await asyncio.sleep(2)  # Wait a moment
                    await self.start_bot(bot_id)
                
                logger.info(f"Bot {bot_id} configuration updated")
                return True
                
        except Exception as e:
            logger.error(f"Error updating bot config {bot_id}: {e}")
            return False
    
    async def _update_bot_status(self, bot_id: str, status: BotStatus):
        """Internal method to update bot status"""
        try:
            async with self.session_factory() as db:
                await db.execute(
                    update(BotInstance)
                    .where(BotInstance.id == bot_id)
                    .values(status=status, updated_at=datetime.utcnow())
                )
                await db.commit()
        except Exception as e:
            logger.error(f"Error updating bot status: {e}")
    
    async def cleanup_inactive_bots(self):
        """Cleanup inactive or stale bot instances"""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=1)
            
            async with self.session_factory() as db:
                result = await db.execute(
                    select(BotInstance).where(
                        BotInstance.status == BotStatus.RUNNING,
                        BotInstance.last_activity < cutoff_time
                    )
                )
                stale_bots = result.scalars().all()
                
                for bot in stale_bots:
                    logger.warning(f"Cleaning up stale bot: {bot.id}")
                    await self.stop_bot(str(bot.id))
                    
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")

class LokiBotInstance:
    """Individual bot instance using Telethon"""
    
    def __init__(self, bot_instance: BotInstance, db_session: AsyncSession):
        self.bot_instance = bot_instance
        self.db_session = db_session
        self.client: Optional[TelegramClient] = None
        self.statistics = BotStatistics()
        self.start_time = None
        self._running = False
        
        # Extract config
        self.config = bot_instance.config
        self.bot_token = bot_instance.bot_token
        self.user_id = int(bot_instance.user_id)
        self.webhook_url = bot_instance.webhook_url
        self.custom_triggers = self.config.get('custom_triggers', [])
        self.retry_attempts = self.config.get('retry_attempts', 3)
        self.retry_delay = self.config.get('retry_delay', 1)
    
    async def start(self) -> bool:
        """Start the bot instance"""
        try:
            # Create Telegram client
            self.client = TelegramClient(
                StringSession(),  # Use string session for stateless operation
                settings.telegram_api_id,
                settings.telegram_api_hash
            )
            
            # Start client with bot token
            await self.client.start(bot_token=self.bot_token)
            
            # Register event handlers
            self._register_handlers()
            
            self._running = True
            self.start_time = datetime.utcnow()
            
            logger.info(f"Bot instance {self.bot_instance.id} started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error starting bot instance {self.bot_instance.id}: {e}")
            return False
    
    async def stop(self):
        """Stop the bot instance"""
        try:
            self._running = False
            if self.client:
                await self.client.disconnect()
            
            # Save final statistics
            await self._save_statistics()
            
            logger.info(f"Bot instance {self.bot_instance.id} stopped")
            
        except Exception as e:
            logger.error(f"Error stopping bot instance {self.bot_instance.id}: {e}")
    
    def _register_handlers(self):
        """Register Telegram event handlers"""
        # Define trigger patterns
        persian_triggers = ['واسا دان بشه', 'واسا دان شه', 'بصبر دان بشه', 'بصبر دان شه', 'واسا', 'صبر']
        english_triggers = ['wait', 'waitaesc']
        all_triggers = persian_triggers + english_triggers + self.custom_triggers
        
        # Create pattern for triggers
        pattern = '|'.join(all_triggers)
        
        @self.client.on(events.NewMessage(pattern=rf'({pattern})', func=lambda e: e.is_reply))
        async def handle_media_request(event):
            """Handle media download requests"""
            if not self._running:
                return
                
            try:
                logger.info(f"Bot {self.bot_instance.id}: Received trigger message")
                self.statistics.media_processed += 1
                
                # Get replied message
                reply_message = await event.get_reply_message()
                if not reply_message:
                    logger.warning("No reply message found")
                    return
                
                # Download media
                if reply_message.media:
                    download_path = await self.client.download_media(reply_message)
                    logger.info(f"Downloaded media: {download_path}")
                    
                    # Send to webhook
                    if self.webhook_url and self.config.get('enable_webhook', True):
                        await self._send_to_webhook(download_path)
                    
                    # Forward to user
                    if self.config.get('enable_user_forwarding', True):
                        await self._forward_to_user(download_path)
                    
                    # Cleanup
                    if download_path and os.path.exists(download_path):
                        os.remove(download_path)
                    
                    self.statistics.successful_uploads += 1
                    self.statistics.last_activity = datetime.utcnow()
                else:
                    logger.warning("No media found in reply message")
                
            except Exception as e:
                logger.error(f"Error handling media request: {e}")
                self.statistics.failed_uploads += 1
                self.statistics.errors_count += 1
                
                # Send error to user
                try:
                    await self.client.send_message(
                        self.user_id, 
                        f"خطایی در پردازش رسانه رخ داد:\n\n{str(e)}"
                    )
                except Exception as send_error:
                    logger.error(f"Failed to send error message: {send_error}")
    
    async def _send_to_webhook(self, file_path: str):
        """Send media to webhook URL"""
        if not self.webhook_url:
            return
            
        try:
            async with httpx.AsyncClient(timeout=settings.webhook_timeout) as client:
                with open(file_path, 'rb') as f:
                    files = {'file': f}
                    response = await client.post(self.webhook_url, files=files)
                    
                if response.status_code == 200:
                    self.statistics.webhook_calls += 1
                    logger.info("Media sent to webhook successfully")
                else:
                    self.statistics.webhook_failures += 1
                    logger.error(f"Webhook failed with status {response.status_code}")
                    
        except Exception as e:
            self.statistics.webhook_failures += 1
            logger.error(f"Error sending to webhook: {e}")
    
    async def _forward_to_user(self, file_path: str):
        """Forward media to specified user"""
        try:
            await self.client.send_file(self.user_id, file_path)
            self.statistics.user_forwards += 1
            logger.info("Media forwarded to user successfully")
            
        except Exception as e:
            logger.error(f"Error forwarding to user: {e}")
    
    async def _save_statistics(self):
        """Save current statistics to database"""
        try:
            # Calculate uptime
            if self.start_time:
                uptime = datetime.utcnow() - self.start_time
                self.statistics.uptime_seconds = int(uptime.total_seconds())
            
            # Calculate success rate
            total_attempts = self.statistics.successful_uploads + self.statistics.failed_uploads
            if total_attempts > 0:
                self.statistics.success_rate = (self.statistics.successful_uploads / total_attempts) * 100
            
            # Update database
            await self.db_session.execute(
                update(BotInstance)
                .where(BotInstance.id == self.bot_instance.id)
                .values(statistics=self.statistics.dict(), last_activity=datetime.utcnow())
            )
            await self.db_session.commit()
            
        except Exception as e:
            logger.error(f"Error saving statistics: {e}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get current statistics"""
        if self.start_time:
            uptime = datetime.utcnow() - self.start_time
            self.statistics.uptime_seconds = int(uptime.total_seconds())
        
        total_attempts = self.statistics.successful_uploads + self.statistics.failed_uploads
        if total_attempts > 0:
            self.statistics.success_rate = (self.statistics.successful_uploads / total_attempts) * 100
        
        return self.statistics.dict()

# Global bot manager instance
bot_manager = BotInstanceManager()