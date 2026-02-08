"""
Pydantic schemas for prediction-related data models.
"""
from pydantic import BaseModel, Field
from typing import Optional, Literal


class PredictionResponse(BaseModel):
    """Response schema for congestion predictions."""
    station_id: str = Field(..., description="Station identifier")
    predicted_congestion: str = Field(..., description="Predicted congestion level")
    risk_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] = Field(
        ..., description="Risk classification"
    )
    vehicle_count: int = Field(..., ge=0, description="Predicted vehicle count")
    available_inventory: int = Field(..., ge=0, description="Predicted available inventory")
    timestamp: str = Field(..., description="Prediction timestamp")
    confidence: float = Field(default=0.95, ge=0, le=1, description="Prediction confidence score")

    class Config:
        json_schema_extra = {
            "example": {
                "station_id": "P0249",
                "predicted_congestion": "high",
                "risk_level": "HIGH",
                "vehicle_count": 15,
                "available_inventory": 3,
                "timestamp": "2026-02-01T10:30:00Z",
                "confidence": 0.92
            }
        }


class UptimePredictionResponse(BaseModel):
    """Response schema for uptime predictions."""
    device_id: str = Field(..., description="Device identifier")
    predicted_uptime: float = Field(..., ge=0, le=1, description="Predicted uptime (0-1)")
    predicted_soc: float = Field(..., ge=0, le=100, description="Predicted state of charge (%)")
    risk_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] = Field(
        ..., description="Risk classification"
    )
    timestamp: str = Field(..., description="Prediction timestamp")
    confidence: float = Field(default=0.95, ge=0, le=1, description="Prediction confidence score")

    class Config:
        json_schema_extra = {
            "example": {
                "device_id": "BAT001",
                "predicted_uptime": 0.85,
                "predicted_soc": 75.0,
                "risk_level": "LOW",
                "timestamp": "2026-02-01T10:30:00Z",
                "confidence": 0.88
            }
        }


class PredictionTriggerResponse(BaseModel):
    """Response for manual prediction trigger."""
    status: str = Field(..., description="Operation status")
    message: str = Field(..., description="Status message")
    timestamp: str = Field(..., description="Trigger timestamp")
