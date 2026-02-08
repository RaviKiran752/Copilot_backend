#!/usr/bin/env python
"""
Main entry point for the Operations Copilot Backend.
Run from the backend/ directory.
"""
import sys
from pathlib import Path

# Add backend directory to Python path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

import uvicorn
from src.config import settings


if __name__ == "__main__":
    print(f"🚀 Starting Operations Copilot Backend on {settings.app_host}:{settings.app_port}")

    uvicorn.run(
        "src.api.app:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
