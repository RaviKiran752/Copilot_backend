"""
Pydantic schemas for alert-related data models.
"""
from pydantic import BaseModel, Field
from typing import List, Literal, Optional


class AlertNotification(BaseModel):
    """Alert notification schema."""
    alert_id: str = Field(..., description="Unique alert identifier")
    station_id: Optional[str] = Field(None, description="Related station ID (if applicable)")
    device_id: Optional[str] = Field(None, description="Related device ID (if applicable)")
    alert_type: Literal["CONGESTION", "UPTIME", "INVENTORY"] = Field(
        ..., description="Type of alert"
    )
    risk_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] = Field(
        ..., description="Risk severity level"
    )
    message: str = Field(..., description="Alert message")
    nearby_drivers: List[str] = Field(default_factory=list, description="List of nearby driver IDs")
    created_at: str = Field(..., description="Alert creation timestamp")
    recommended_action: str = Field(..., description="Recommended action to take")

    class Config:
        json_schema_extra = {
            "example": {
                "alert_id": "CONG_P0249_2026-02-01T10:30:00",
                "station_id": "P0249",
                "alert_type": "CONGESTION",
                "risk_level": "HIGH",
                "message": "HIGH congestion predicted at P0249",
                "nearby_drivers": ["DRV001", "DRV002"],
                "created_at": "2026-02-01T10:30:00Z",
                "recommended_action": "Suggest rerouting to reduce load"
            }
        }


class AlertQuery(BaseModel):
    """Query parameters for filtering alerts."""
    risk_level: Optional[Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]] = None
    alert_type: Optional[Literal["CONGESTION", "UPTIME", "INVENTORY"]] = None
    limit: int = Field(default=50, ge=1, le=100)


class AlertsResponse(BaseModel):
    """Response model for alerts list."""
    status: str
    count: int
    alerts: List[AlertNotification]
    timestamp: str
