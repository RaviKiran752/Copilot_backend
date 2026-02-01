#!/usr/bin/env python
"""
Server startup script.
Runs the Operations Copilot backend server.
"""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import uvicorn
from app.config import settings


def print_banner():
    """Print startup banner"""
    banner = """
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║         🚀 Operations Copilot Backend v2.0                   ║
║         AI-Powered Battery Swap Station Management           ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝

📍 Environment: {env}
📍 Host: {host}
📍 Port: {port}
📍 Docs: http://{host}:{port}/docs
📍 Health: http://{host}:{port}/health

🔧 Configuration:
   - Database: {db}
   - AWS Region: {aws_region}
   - Prediction Interval: {interval} minutes

🚀 Starting server...
""".format(
        env=settings.environment,
        host=settings.host,
        port=settings.port,
        db=settings.database_url.split('@')[-1] if '@' in settings.database_url else 'configured',
        aws_region=settings.aws_region,
        interval=settings.prediction_interval_minutes
    )
    print(banner)


def main():
    """Main entry point"""
    print_banner()
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.environment == "development",
        log_level=settings.log_level.lower()
    )


if __name__ == "__main__":
    main()
