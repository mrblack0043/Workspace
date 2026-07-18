# 🔥 Loki Bot V2.0.0 Enhanced

A powerful Telegram bot with live web interface for media processing and monitoring.

## ✨ Features

### Core Bot Features
- **Smart Keyword Detection**: Responds to Persian and English trigger words
- **Media Processing**: Downloads and forwards media from replied messages
- **Webhook Integration**: Sends media to external webhooks
- **User Notification**: Forwards media to specified Telegram users
- **Robust Error Handling**: Comprehensive error logging and recovery
- **Statistics Tracking**: Detailed analytics and performance metrics

### Web Interface Features
- **Live Dashboard**: Real-time monitoring with WebSocket updates
- **Configuration Management**: Easy setup and modification of bot settings
- **Statistics Visualization**: Interactive charts and progress tracking
- **Log Monitoring**: Live log viewing with filtering capabilities
- **Remote Control**: Start/stop bot from web interface
- **Responsive Design**: Modern, mobile-friendly interface

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- Telegram Bot Token (from @BotFather)
- Telegram API credentials

### Installation

1. **Clone or download the enhanced bot files**
   ```bash
   cd "d:\Code\DONE\Loki\V2.0.0"
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the web interface**
   ```bash
   python web_interface.py
   ```

4. **Access the dashboard**
   - Open your browser and go to: http://localhost:5000
   - Configure your bot settings in the Configuration page
   - Start the bot from the Control Panel

### Alternative: Run bot standalone
```bash
python loki_enhanced.py
```

## 📊 Web Interface

### Dashboard (http://localhost:5000)
- Real-time bot status and statistics
- Control panel for starting/stopping the bot
- Activity charts and success rate monitoring
- Recent activity feed

### Configuration (http://localhost:5000/config)
- Bot token and API credentials setup
- Webhook URL configuration
- Advanced settings (retry attempts, delays)
- Trigger keywords reference

### Logs (http://localhost:5000/logs)
- Live log monitoring with filtering
- Log level filtering (Info, Warning, Error)
- Search functionality
- Auto-scrolling activity feed

## 🔧 Configuration

### Required Settings
- **Bot Token**: Your Telegram bot token from @BotFather
- **User ID**: Telegram user ID to receive forwarded media
- **Webhook URL**: External URL to send media files

### Trigger Keywords
The bot responds to these keywords when used in reply to media:

**Persian Keywords:**
- واسا دان بشه
- واسا دان شه
- بصبر دان بشه
- بصبر دان شه
- واسا
- صبر

**English Keywords:**
- wait
- waitaesc

## 📈 Enhanced Features

### Improvements from Original
1. **Object-Oriented Design**: Clean, maintainable code structure
2. **Configuration Management**: JSON-based settings with validation
3. **Statistics Tracking**: Comprehensive metrics and analytics
4. **Error Handling**: Robust error recovery and logging
5. **Web Interface**: Live monitoring and control dashboard
6. **Real-time Updates**: WebSocket-based live updates
7. **Logging System**: Structured logging with different levels
8. **Responsive Design**: Mobile-friendly web interface

### Statistics Tracked
- Media processed count
- Successful/failed uploads
- Error occurrences
- Bot uptime
- Success rate percentage
- Last activity timestamp

## 🛠️ Technical Details

### Architecture
- **Bot Core**: Enhanced Telegram bot with improved error handling
- **Web Interface**: Flask-based dashboard with Socket.IO
- **Data Storage**: JSON files for configuration and statistics
- **Real-time Updates**: WebSocket communication for live updates

### File Structure
```
V2.0.0/
├── loki_enhanced.py      # Enhanced bot core
├── web_interface.py      # Flask web application
├── requirements.txt      # Python dependencies
├── README.md            # This file
├── templates/           # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── config.html
│   └── logs.html
└── static/             # CSS and JavaScript
    ├── css/
    │   └── style.css
    └── js/
        └── main.js
```

### Data Files (auto-generated)
- `config.json`: Bot configuration
- `stats.json`: Statistics and metrics
- `loki.log`: Application logs
- `*.session`: Telegram session files

## 🔒 Security Notes

- Bot token is hidden in the web interface
- Configuration files should be kept secure
- Use HTTPS in production environments
- Consider firewall rules for the web interface port

## 🐛 Troubleshooting

### Common Issues

1. **Bot won't start**
   - Check bot token validity
   - Verify API credentials
   - Check network connectivity

2. **Web interface not accessible**
   - Ensure port 5000 is not blocked
   - Check if another service is using the port
   - Verify Flask dependencies are installed

3. **Media not processing**
   - Verify webhook URL is accessible
   - Check user ID is correct
   - Ensure bot has necessary permissions

### Logs and Debugging
- Check `loki.log` for detailed error messages
- Use the web interface logs page for real-time monitoring
- Enable debug mode in development: `app.run(debug=True)`

## 📝 License

This enhanced version maintains the core functionality while adding significant improvements for monitoring, management, and user experience.

## 🤝 Support

For issues or questions:
1. Check the logs page in the web interface
2. Review the `loki.log` file for detailed error messages
3. Ensure all dependencies are properly installed
4. Verify configuration settings are correct

---

**Note**: This enhanced version preserves all original functionality while adding a comprehensive web interface and improved architecture for better maintainability and monitoring.