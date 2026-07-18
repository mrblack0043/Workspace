#!/usr/bin/env python3
\"\"\"
Loki V3.0.0 Server - Main Entry Point
\"\"\"

import asyncio
import uvicorn
from config.settings import settings
from config.database import init_db

def main():
    \"\"\"Start the Loki server\"\"\"
    print(\"🔥 Loki V3.0.0 Server Starting...\")
    print(f\"🌐 Server: http://{settings.host}:{settings.port}\")
    print(f\"📚 API Docs: http://{settings.host}:{settings.port}/docs\")
    
    # Run the server
    uvicorn.run(
        \"app.main:app\",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        access_log=True
    )

if __name__ == \"__main__\":
    main()