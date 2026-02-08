"""
Alert-related API endpoints.
"""
import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends

from src.api.dependencies import get_backend_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/alerts")
async def get_alerts(
    risk_level: Optional[str] = None,
    limit: int = 50,
    backend = Depends(get_backend_service)
):
    """
    Get active alerts.

    Args:
        risk_level: Optional filter by risk level (LOW/MEDIUM/HIGH/CRITICAL)
        limit: Maximum number of alerts to return

    Returns:
        dict: List of alerts
    """
    try:
        logger.info(f"📢 Fetching alerts (risk_level={risk_level}, limit={limit})")

        # Get alerts from backend
        alerts = backend.alerts

        # Filter by risk level if specified
        if risk_level:
            alerts = [a for a in alerts if a.get('risk_level') == risk_level.upper()]

        # Limit results
        alerts = alerts[:limit]

        return {
            "status": "success",
            "count": len(alerts),
            "alerts": alerts,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Alert fetch error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
