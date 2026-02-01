"""
Alert endpoints.
"""
from fastapi import APIRouter, Depends
from typing import Optional

from app.services.alert_service import AlertService
from app.dependencies import get_alert_service

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("")
async def get_alerts(
    risk_level: Optional[str] = None,
    limit: int = 50,
    service: AlertService = Depends(get_alert_service)
):
    """
    Get active alerts.
    
    Query Parameters:
        - risk_level: Optional filter by risk level (LOW, MEDIUM, HIGH, CRITICAL)
        - limit: Maximum number of results (default: 50)
    """
    alerts = service.get_alerts(risk_level, limit)
    
    return {
        "status": "success",
        "count": len(alerts),
        "alerts": alerts
    }
