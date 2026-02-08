"""
Health check endpoints.
"""
from fastapi import APIRouter
from datetime import datetime

router = APIRouter()


@router.get("/health")
async def health_check():
    """
    Health check endpoint.

    Returns:
        dict: Health status and timestamp
    """
    return {
        "status": "healthy",
        "service": "Operations Copilot Backend",
        "version": "2.0.0",
        "timestamp": datetime.utcnow().isoformat()
    }
