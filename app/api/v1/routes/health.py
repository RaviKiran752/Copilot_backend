"""
Health check endpoints.
"""
from fastapi import APIRouter, Depends
from datetime import datetime

from app.dependencies import get_settings
from app.config import Settings

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check(settings: Settings = Depends(get_settings)):
    """
    Health check endpoint.
    Returns server status and configuration info.
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "Operations Copilot Backend",
        "version": "2.0.0",
        "environment": settings.environment
    }


@router.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Operations Copilot Backend API",
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/health"
    }
