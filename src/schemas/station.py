"""
Pydantic schemas for station-related data models.
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class StationDataInput(BaseModel):
    """Input schema for station data ingestion."""
    timestamp: str = Field(..., description="ISO 8601 timestamp")
    stationID: str = Field(..., description="Unique station identifier")
    avg_soc: float = Field(..., ge=0, le=100, description="Average state of charge (%)")
    location: str = Field(..., description="Station location name")
    swap_rate: float = Field(..., ge=0, description="Swaps per hour")
    vehicle_count: int = Field(..., ge=0, description="Number of vehicles queued")
    available_inventory: int = Field(..., ge=0, description="Available batteries")
    congestion: str = Field(..., description="Congestion level (low/mid/high)")

    class Config:
        json_schema_extra = {
            "example": {
                "timestamp": "2026-02-01T10:30:00Z",
                "stationID": "P0249",
                "avg_soc": 65.5,
                "location": "Downtown",
                "swap_rate": 8.5,
                "vehicle_count": 12,
                "available_inventory": 8,
                "congestion": "mid"
            }
        }


class SOCDataInput(BaseModel):
    """Input schema for State of Charge (SOC) data from IoT devices."""
    date: str = Field(..., description="Date string")
    deviceId: str = Field(..., description="Unique device identifier")
    ts: str = Field(..., description="Timestamp")
    lat: float = Field(..., description="Latitude")
    lon: float = Field(..., description="Longitude")
    soc: float = Field(..., ge=0, le=100, description="State of charge (%)")
    discharging_time: str = Field(..., description="Discharging timestamp")
    charge_start_time: str = Field(..., description="Charge start timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "date": "2026-02-01",
                "deviceId": "BAT001",
                "ts": "2026-02-01T10:30:00Z",
                "lat": 12.9716,
                "lon": 77.5946,
                "soc": 85.0,
                "discharging_time": "2026-02-01T08:00:00Z",
                "charge_start_time": "2026-02-01T09:30:00Z"
            }
        }


class StationLocation(BaseModel):
    """Station location information."""
    latitude: float = Field(..., description="Latitude coordinate")
    longitude: float = Field(..., description="Longitude coordinate")


class NearbyStationQuery(BaseModel):
    """Query parameters for finding nearby stations."""
    latitude: float = Field(..., description="User latitude")
    longitude: float = Field(..., description="User longitude")
    radius_km: float = Field(default=5.0, ge=0, le=50, description="Search radius in kilometers")
    limit: int = Field(default=10, ge=1, le=50, description="Maximum number of results")


class NearbyStationResponse(BaseModel):
    """Response model for nearby station."""
    station_id: str
    latitude: float
    longitude: float
    distance_km: float
    name: str
    location: str
