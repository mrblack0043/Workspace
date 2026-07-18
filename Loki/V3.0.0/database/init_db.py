#!/usr/bin/env python3
\"\"\"
Database initialization script for Loki V3.0.0
\"\"\"

import asyncio
import sys
from config.database import init_db
from config.settings import settings

async def setup_database():
    \"\"\"Initialize database tables\"\"\"
    try:
        print(\"🔧 Initializing Loki V3.0.0 database...\")
        print(f\"📍 Database URL: {settings.database_url.split('@')[-1] if '@' in settings.database_url else 'local'}\")
        
        await init_db()
        
        print(\"✅ Database initialized successfully!\")
        print(\"📊 Tables created:\")
        print(\"  • licenses\")
        print(\"  • bot_instances\")
        print(\"  • bot_sessions\")
        print(\"  • activity_logs\")
        
    except Exception as e:
        print(f\"❌ Database initialization failed: {e}\")
        sys.exit(1)

if __name__ == \"__main__\":
    asyncio.run(setup_database())