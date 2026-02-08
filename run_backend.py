#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Start the Operations Copilot Backend Server
Usage: python run_backend.py
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    from backend_server import app
    import uvicorn
    
    port = int(os.getenv("PORT", 8000))
    
    print("\n" + "="*70)
    print("[OPERATIONS COPILOT BACKEND SERVER]")
    print("="*70)
    print(f"\n🚀 Starting server on http://0.0.0.0:{port}")
    print("\n📚 API Documentation:")
    print(f"   Swagger UI: http://localhost:{port}/docs")
    print(f"   ReDoc: http://localhost:{port}/redoc")
    print("\n🔄 Predictions scheduled every 10 minutes")
    print("="*70 + "\n")
    
    uvicorn.run(
        "backend_server:app",
        host="0.0.0.0",
        port=port,
        reload=False,
        log_level="info"
    )
