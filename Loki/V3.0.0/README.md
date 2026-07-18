# 🔥 Loki V3.0.0 Server-Client Architecture

## 🌟 **WORKING BOT SYSTEM** (Unlike V2.0.0)

Finally! A Telegram bot server system that **ACTUALLY WORKS**. The start/stop buttons control real bot instances, the server can be accessed publicly, and multiple clients can connect with proper licensing.

### ✅ What Works Now:
- **Real Bot Control**: Start/stop buttons actually start and stop working bots
- **Public Server**: Access your bots from anywhere with `python run.py`
- **License System**: Phone number + license key authentication
- **Multiple Clients**: Each license gets isolated bot instances
- **Live Statistics**: Real-time bot performance monitoring

## 🚀 Quick Setup

### 1. Install and Initialize
```bash
cd "d:\Code\DONE\Loki\V3.0.0"
pip install -r requirements.txt
python database/init_db.py
```

### 2. Generate a License
```bash
python LokiCli.py generate-license --phone "+1234567890" --name "Test Client"
# Outputs license key: LK1a2b3c4d...
```

### 3. Start the Server
```bash
python run.py
# Server accessible at: http://localhost:8000
# API docs at: http://localhost:8000/docs
```

### 4. Test with API
```bash
# Authenticate
curl -X POST "http://localhost:8000/api/auth/validate-license" \
     -H "Content-Type: application/json" \
     -d '{"phone_number": "+1234567890", "license_key": "LK1a2b3c4d..."}'

# Create bot instance (use the token from response)
curl -X POST "http://localhost:8000/api/bot/create" \
     -H "Authorization: Bearer YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"config": {"bot_token": "YOUR_BOT_TOKEN", "user_id": "YOUR_USER_ID"}}'

# Start the bot (THIS ACTUALLY WORKS!)
curl -X POST "http://localhost:8000/api/bot/BOT_ID/start" \
     -H "Authorization: Bearer YOUR_TOKEN"
```

## 🔧 Management Commands

```bash
# List all licenses
python LokiCli.py list-licenses

# List all bot instances
python LokiCli.py list-bots

# Server status
python LokiCli.py server-status

# Extend license
python LokiCli.py extend-license --phone "+1234567890" --days 365
```

## 🌐 Public Deployment

The server can be deployed publicly and accessed from anywhere:

1. **Configure for public access** (in .env):
   ```
   LOKI_HOST=0.0.0.0
   LOKI_PORT=8000
   ```

2. **Start server**: `python run.py`

3. **Access remotely**: `http://YOUR_SERVER_IP:8000`

## 🤖 Bot Features (WORKING)

The created bot instances will:
- Listen for Persian (واسا، صبر) and English (wait, waitaesc) triggers
- Download media from replied messages
- Send to configured webhook URLs
- Forward to specified Telegram users
- Track real-time statistics

## 📊 Key Improvements from V2.0.0

| V2.0.0 (Broken) | V3.0.0 (Working) |
|------------------|-------------------|
| ❌ Decorative start/stop buttons | ✅ **Functional bot control** |
| ❌ Local Flask app only | ✅ **Public FastAPI server** |
| ❌ No authentication | ✅ **License-based auth** |
| ❌ Single local instance | ✅ **Multiple client support** |
| ❌ Fake statistics | ✅ **Real-time monitoring** |

---

**📊 Architecture**: FastAPI + PostgreSQL + WebSocket + Telethon  
**🔐 Security**: JWT + License validation + Phone binding  
**🌐 Deployment**: Public server ready for production  

*Finally, a bot system that does what it promises!*