import os
import json
import asyncio
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_socketio import SocketIO, emit
import threading
import time
from typing import Dict, Any
import logging

# Import our enhanced bot - ensure it's in the same directory
try:
    from loki_enhanced import LokiBot, ConfigManager, StatsManager, BotConfig
except ImportError:
    print("Error: Could not import loki_enhanced. Make sure loki_enhanced.py is in the same directory.")
    exit(1)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'loki-secret-key-2024'
socketio = SocketIO(app, cors_allowed_origins="*")

class WebInterface:
    """Web interface for Loki Bot management"""
    
    def __init__(self):
        self.bot = None
        self.bot_thread = None
        self.config_manager = ConfigManager()
        self.stats_manager = StatsManager()
        self.running = False
        self.loop = None
        
        # Start background task for real-time updates
        self.start_background_tasks()
    
    def start_background_tasks(self):
        """Start background tasks for real-time updates"""
        def background_task():
            while True:
                if self.running and self.bot:
                    stats = self.stats_manager.stats.to_dict()
                    stats['status'] = 'running' if self.running else 'stopped'
                    socketio.emit('stats_update', stats, namespace='/')
                time.sleep(2)  # Update every 2 seconds
        
        thread = threading.Thread(target=background_task, daemon=True)
        thread.start()
    
    async def start_bot_async(self):
        """Start the bot asynchronously"""
        try:
            self.bot = LokiBot()
            await self.bot.start()
        except Exception as e:
            logger.error(f"Error starting bot: {e}")
            self.running = False
    
    def start_bot(self):
        """Start the bot in a separate thread"""
        if self.running:
            return {"success": False, "message": "Bot is already running"}
        
        try:
            self.running = True
            
            def run_bot():
                self.loop = asyncio.new_event_loop()
                asyncio.set_event_loop(self.loop)
                self.loop.run_until_complete(self.start_bot_async())
            
            self.bot_thread = threading.Thread(target=run_bot, daemon=True)
            self.bot_thread.start()
            
            return {"success": True, "message": "Bot started successfully"}
        except Exception as e:
            self.running = False
            logger.error(f"Error starting bot: {e}")
            return {"success": False, "message": f"Failed to start bot: {str(e)}"}
    
    def stop_bot(self):
        """Stop the bot"""
        if not self.running:
            return {"success": False, "message": "Bot is not running"}
        
        try:
            self.running = False
            if self.bot and self.loop:
                asyncio.run_coroutine_threadsafe(self.bot.stop(), self.loop)
            
            return {"success": True, "message": "Bot stopped successfully"}
        except Exception as e:
            logger.error(f"Error stopping bot: {e}")
            return {"success": False, "message": f"Failed to stop bot: {str(e)}"}
    
    def get_status(self):
        """Get current bot status"""
        stats = self.stats_manager.stats.to_dict()
        config = self.config_manager.load_config()
        
        return {
            "running": self.running,
            "stats": stats,
            "config": config.to_dict() if config else None
        }
    
    def update_config(self, new_config: Dict[str, Any]):
        """Update bot configuration"""
        try:
            # Load current config
            current_config = self.config_manager.load_config()
            if not current_config:
                current_config = BotConfig()
            
            # Update fields
            for key, value in new_config.items():
                if hasattr(current_config, key):
                    setattr(current_config, key, value)
            
            # Save config
            if self.config_manager.save_config(current_config):
                return {"success": True, "message": "Configuration updated successfully"}
            else:
                return {"success": False, "message": "Failed to save configuration"}
        except Exception as e:
            logger.error(f"Error updating config: {e}")
            return {"success": False, "message": f"Error updating configuration: {str(e)}"}

# Global web interface instance
web_interface = WebInterface()

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('index.html')

@app.route('/config')
def config_page():
    """Configuration page"""
    return render_template('config.html')

@app.route('/logs')
def logs_page():
    """Logs page"""
    return render_template('logs.html')

# Mobile routes
@app.route('/mobile')
@app.route('/mobile/')
def mobile_dashboard():
    """Mobile dashboard page"""
    return render_template('mobile.html')

@app.route('/mobile/config')
def mobile_config():
    """Mobile configuration page"""
    return render_template('mobile.html')

@app.route('/mobile/logs')
def mobile_logs():
    """Mobile logs page"""
    return render_template('mobile.html')

@app.route('/mobile/features')
def mobile_features():
    """Mobile features page"""
    return render_template('mobile.html')

@app.route('/mobile/offline')
def mobile_offline():
    """Mobile offline page"""
    return render_template('mobile.html')

@app.route('/api/status')
def get_status():
    """API endpoint to get bot status"""
    return jsonify(web_interface.get_status())

@app.route('/api/start', methods=['POST'])
def start_bot():
    """API endpoint to start bot"""
    result = web_interface.start_bot()
    return jsonify(result)

@app.route('/api/stop', methods=['POST'])
def stop_bot():
    """API endpoint to stop bot"""
    result = web_interface.stop_bot()
    return jsonify(result)

@app.route('/api/config', methods=['GET', 'POST'])
def handle_config():
    """API endpoint to get/update configuration"""
    if request.method == 'GET':
        config = web_interface.config_manager.load_config()
        if config:
            config_dict = config.to_dict()
            # Hide sensitive data
            config_dict['bot_token'] = '***HIDDEN***' if config_dict['bot_token'] else ''
            return jsonify(config_dict)
        return jsonify({})
    
    elif request.method == 'POST':
        new_config = request.json
        result = web_interface.update_config(new_config)
        return jsonify(result)

@app.route('/api/logs')
def get_logs():
    """API endpoint to get recent logs"""
    try:
        log_file = 'loki.log'
        if os.path.exists(log_file):
            with open(log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                # Return last 100 lines
                recent_logs = lines[-100:] if len(lines) > 100 else lines
                return jsonify({"logs": recent_logs})
        return jsonify({"logs": []})
    except Exception as e:
        logger.error(f"Error reading logs: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/clear-stats', methods=['POST'])
def clear_stats():
    """API endpoint to clear statistics"""
    try:
        # Reset stats
        web_interface.stats_manager.stats = web_interface.stats_manager.__class__.__bases__[0]()
        web_interface.stats_manager.stats.start_time = datetime.now().isoformat()
        web_interface.stats_manager.save_stats()
        return jsonify({"success": True, "message": "Statistics cleared successfully"})
    except Exception as e:
        logger.error(f"Error clearing stats: {e}")
        return jsonify({"success": False, "message": f"Error clearing statistics: {str(e)}"})

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    logger.info('Client connected')
    emit('status_update', web_interface.get_status())

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    logger.info('Client disconnected')

@socketio.on('request_status')
def handle_status_request():
    """Handle status request from client"""
    emit('status_update', web_interface.get_status())

def create_app():
    """Create and configure the Flask app"""
    # Create templates directory if it doesn't exist
    templates_dir = os.path.join(os.path.dirname(__file__), 'templates')
    static_dir = os.path.join(os.path.dirname(__file__), 'static')
    
    os.makedirs(templates_dir, exist_ok=True)
    os.makedirs(static_dir, exist_ok=True)
    
    return app

if __name__ == '__main__':
    print("🚀 Starting Loki Bot Web Interface...")
    print("📊 Dashboard will be available at: http://localhost:5000")
    print("🔧 Configuration page: http://localhost:5000/config")
    print("📝 Logs page: http://localhost:5000/logs")
    print("=" * 60)
    
    socketio.run(app, host='0.0.0.0', port=5000, debug=False)