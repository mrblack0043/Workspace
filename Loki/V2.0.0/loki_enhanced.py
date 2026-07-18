import os
import json
import asyncio
import time
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from telethon import TelegramClient, events
import requests
from threading import Thread
import signal
import sys

# Enhanced logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('loki.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class BotStats:
    """Data class to track bot statistics"""
    media_processed: int = 0
    successful_uploads: int = 0
    failed_uploads: int = 0
    errors_count: int = 0
    start_time: str = ""
    last_activity: str = ""
    uptime_seconds: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class BotConfig:
    """Data class for bot configuration"""
    bot_token: str = ""
    api_id: int = 15442190
    api_hash: str = "eb69c94027850b40964f7c0dba5bdcb0"
    user_id: int = 0
    webhook_url: str = "https://hook.eu2.make.com/xrud2eeqhxo56rggqwcban83sxxl0buz"
    max_retries: int = 5
    retry_delay: int = 1
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

class ConfigManager:
    """Manages configuration loading and saving"""
    
    def __init__(self, config_path: str = 'config.json'):
        self.config_path = config_path
        
    def load_config(self) -> Optional[BotConfig]:
        """Load configuration from JSON file"""
        try:
            with open(self.config_path, 'r') as file:
                data = json.load(file)
                return BotConfig(**data)
        except FileNotFoundError:
            logger.warning(f"Configuration file {self.config_path} not found")
            return None
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            return None
    
    def save_config(self, config: BotConfig) -> bool:
        """Save configuration to JSON file"""
        try:
            with open(self.config_path, 'w') as file:
                json.dump(config.to_dict(), file, indent=4)
            return True
        except Exception as e:
            logger.error(f"Error saving configuration: {e}")
            return False
    
    def get_config(self) -> BotConfig:
        """Get configuration, prompting user if necessary"""
        config = self.load_config()
        if config is None:
            print("Configuration file not found. Please provide the following details:")
            bot_token = input("Enter your bot token: ").strip()
            user_id_input = input("Enter your user ID: ").strip()
            
            try:
                user_id = int(user_id_input)
            except ValueError:
                print("User ID must be an integer. Please restart the script and enter a valid integer.")
                sys.exit(1)
            
            config = BotConfig(
                bot_token=bot_token,
                user_id=user_id
            )
            
            if self.save_config(config):
                logger.info("Configuration saved successfully")
            else:
                logger.error("Failed to save configuration")
        
        return config

class StatsManager:
    """Manages bot statistics"""
    
    def __init__(self, stats_path: str = 'stats.json'):
        self.stats_path = stats_path
        self.stats = self.load_stats()
        if not self.stats.start_time:
            self.stats.start_time = datetime.now().isoformat()
            self.save_stats()
    
    def load_stats(self) -> BotStats:
        """Load statistics from JSON file"""
        try:
            with open(self.stats_path, 'r') as file:
                data = json.load(file)
                return BotStats(**data)
        except FileNotFoundError:
            return BotStats(start_time=datetime.now().isoformat())
        except Exception as e:
            logger.error(f"Error loading statistics: {e}")
            return BotStats(start_time=datetime.now().isoformat())
    
    def save_stats(self) -> bool:
        """Save statistics to JSON file"""
        try:
            self.stats.uptime_seconds = int(time.time() - datetime.fromisoformat(self.stats.start_time).timestamp())
            with open(self.stats_path, 'w') as file:
                json.dump(self.stats.to_dict(), file, indent=4)
            return True
        except Exception as e:
            logger.error(f"Error saving statistics: {e}")
            return False
    
    def increment_media_processed(self):
        """Increment media processed counter"""
        self.stats.media_processed += 1
        self.stats.last_activity = datetime.now().isoformat()
        self.save_stats()
    
    def increment_successful_upload(self):
        """Increment successful upload counter"""
        self.stats.successful_uploads += 1
        self.save_stats()
    
    def increment_failed_upload(self):
        """Increment failed upload counter"""
        self.stats.failed_uploads += 1
        self.save_stats()
    
    def increment_errors(self):
        """Increment error counter"""
        self.stats.errors_count += 1
        self.save_stats()

class MediaProcessor:
    """Handles media processing and uploading"""
    
    def __init__(self, config: BotConfig, stats_manager: StatsManager):
        self.config = config
        self.stats_manager = stats_manager
    
    async def process_media(self, bot: TelegramClient, message) -> bool:
        """Process and upload media"""
        try:
            download_path = await bot.download_media(message)
            if not download_path:
                logger.warning("No media downloaded")
                return False
            
            logger.info(f"Downloaded media: {download_path}")
            
            # Upload to webhook
            webhook_success = await self._upload_to_webhook(download_path)
            
            # Send to user
            user_success = await self._send_to_user(bot, download_path)
            
            # Clean up
            self._cleanup_file(download_path)
            
            # Update stats
            if webhook_success:
                self.stats_manager.increment_successful_upload()
            else:
                self.stats_manager.increment_failed_upload()
            
            return webhook_success and user_success
            
        except Exception as e:
            logger.error(f"Error processing media: {e}")
            self.stats_manager.increment_errors()
            return False
    
    async def _upload_to_webhook(self, file_path: str) -> bool:
        """Upload file to webhook with retries"""
        for attempt in range(self.config.max_retries):
            try:
                with open(file_path, 'rb') as file:
                    files = {'file': file.read()}
                    response = requests.post(self.config.webhook_url, files=files, timeout=30)
                    
                if response.status_code == 200:
                    logger.info("Media sent to webhook successfully")
                    return True
                else:
                    logger.warning(f"Webhook upload failed (attempt {attempt + 1}): {response.text}")
                    
            except Exception as e:
                logger.error(f"Webhook upload error (attempt {attempt + 1}): {e}")
            
            if attempt < self.config.max_retries - 1:
                await asyncio.sleep(self.config.retry_delay)
        
        logger.error("Failed to upload to webhook after all retries")
        return False
    
    async def _send_to_user(self, bot: TelegramClient, file_path: str) -> bool:
        """Send file to specified user"""
        try:
            await bot.send_file(self.config.user_id, file_path)
            logger.info(f"Media sent to user {self.config.user_id}")
            return True
        except Exception as e:
            logger.error(f"Error sending media to user: {e}")
            return False
    
    def _cleanup_file(self, file_path: str):
        """Remove downloaded file"""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.debug(f"Cleaned up file: {file_path}")
        except Exception as e:
            logger.error(f"Error removing file {file_path}: {e}")

class LokiBot:
    """Enhanced Loki Bot with improved architecture"""
    
    def __init__(self):
        self.config_manager = ConfigManager()
        self.config = self.config_manager.get_config()
        self.stats_manager = StatsManager()
        self.media_processor = MediaProcessor(self.config, self.stats_manager)
        self.bot: Optional[TelegramClient] = None
        self.running = False
        
        # Keywords that trigger the bot
        self.trigger_keywords = [
            'واسا دان بشه', 'واسا دان شه', 'بصبر دان بشه', 'بصبر دان شه',
            'واسا', 'صبر', 'wait', 'waitaesc'
        ]
    
    async def initialize(self):
        """Initialize the Telegram bot"""
        try:
            self.bot = TelegramClient('SecretBot', self.config.api_id, self.config.api_hash)
            await self.bot.start(bot_token=self.config.bot_token)
            logger.info("Bot initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize bot: {e}")
            return False
    
    def setup_handlers(self):
        """Setup event handlers"""
        if not self.bot:
            logger.error("Bot not initialized")
            return
            
        pattern = '|'.join(f'({keyword})' for keyword in self.trigger_keywords)
        
        @self.bot.on(events.NewMessage(pattern=pattern, func=lambda e: e.is_reply))
        async def handle_media_request(event):
            try:
                logger.info("Received message matching trigger pattern")
                
                # Get the replied message
                reply_message = await event.get_reply_message()
                if not reply_message:
                    logger.warning("No reply message found")
                    return
                
                # Check if the reply has media
                if not reply_message.media:
                    logger.warning("Reply message has no media")
                    return
                
                # Update stats
                self.stats_manager.increment_media_processed()
                
                # Process the media
                success = await self.media_processor.process_media(self.bot, reply_message)
                
                if not success:
                    try:
                        await self.bot.send_message(
                            self.config.user_id,
                            "❌ خطایی در پردازش رسانه رخ داد"
                        )
                    except Exception as e:
                        logger.error(f"Failed to send error notification: {e}")
                
            except Exception as e:
                logger.error(f"Error in message handler: {e}")
                self.stats_manager.increment_errors()
                try:
                    await self.bot.send_message(
                        self.config.user_id,
                        f"❌ خطایی دریافت شد:\n\n{str(e)}"
                    )
                except Exception as send_error:
                    logger.error(f"Failed to send error message: {send_error}")
    
    def print_status(self):
        """Print colorful status information"""
        stats = self.stats_manager.stats
        uptime_hours = stats.uptime_seconds // 3600
        uptime_minutes = (stats.uptime_seconds % 3600) // 60
        
        print("\033[92m" + "=" * 60 + "\033[0m")
        print("\033[92m" + "                    🔥 LOKI BOT V2.0.0 Enhanced 🔥" + "\033[0m")
        print("\033[92m" + "=" * 60 + "\033[0m")
        print(f"\033[94m📊 Status: {'🟢 Running' if self.running else '🔴 Stopped'}\033[0m")
        print(f"\033[94m📈 Media Processed: {stats.media_processed}\033[0m")
        print(f"\033[94m✅ Successful Uploads: {stats.successful_uploads}\033[0m")
        print(f"\033[94m❌ Failed Uploads: {stats.failed_uploads}\033[0m")
        print(f"\033[94m🔄 Uptime: {uptime_hours}h {uptime_minutes}m\033[0m")
        print(f"\033[94m⏰ Last Activity: {stats.last_activity or 'None'}\033[0m")
        print("\033[92m" + "=" * 60 + "\033[0m")
    
    async def start(self):
        """Start the bot"""
        if not await self.initialize():
            return False
        
        self.setup_handlers()
        self.running = True
        
        # Print status
        self.print_status()
        
        # Setup signal handlers for graceful shutdown
        def signal_handler(signum, frame):
            logger.info("Received shutdown signal")
            self.running = False
            asyncio.create_task(self.stop())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        logger.info("Bot is running... Press Ctrl+C to stop")
        
        try:
            await self.bot.run_until_disconnected()
        except KeyboardInterrupt:
            logger.info("Bot stopped by user")
        finally:
            await self.stop()
        
        return True
    
    async def stop(self):
        """Stop the bot gracefully"""
        self.running = False
        if self.bot:
            await self.bot.disconnect()
        logger.info("Bot stopped")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get current bot statistics"""
        return self.stats_manager.stats.to_dict()
    
    def get_config(self) -> Dict[str, Any]:
        """Get current bot configuration"""
        # Don't expose sensitive data
        config_dict = self.config.to_dict()
        config_dict['bot_token'] = '***HIDDEN***'
        return config_dict

async def main():
    """Main function to run the bot"""
    bot = LokiBot()
    await bot.start()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)