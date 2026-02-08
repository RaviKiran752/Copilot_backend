from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime

# ============================================================================
# SHARED PYDANTIC MODELS
# ============================================================================

class StationDataInput(BaseModel):
    """Input schema for station data"""
    timestamp: str
    stationID: str
    avg_soc: float
    location: str
    swap_rate: float
    vehicle_count: int
    available_inventory: int
    congestion: str


class SOCDataInput(BaseModel):
    """Input schema for SOC data"""
    date: str
    deviceId: str
    ts: str
    lat: float
    lon: float
    soc: float
    discharging_time: str
    charge_start_time: str


class PredictionResponse(BaseModel):
    """Response schema for predictions"""
    station_id: str
    predicted_congestion: str
    risk_level: str
    vehicle_count: int
    available_inventory: int
    timestamp: str
    confidence: float = 0.95


class AlertNotification(BaseModel):
    """Alert notification schema"""
    alert_id: str
    station_id: Optional[str] = None
    device_id: Optional[str] = None
    type: str
    risk_level: str
    message: str
    created_at: str
    recommended_action: str
    nearby_drivers: List[str] = []

class OrchestrationRequest(BaseModel):
    """Request payload for full orchestration"""
    station_data: List[Dict[str, Any]] = []
    soc_data: List[Dict[str, Any]] = []

class AgentStateModel(BaseModel):
    """
    Serializable version of AgentState for inter-service communication
    """
    timestamp: str
    demand_analysis: Optional[Dict[str, Any]] = None
    uptime_analysis: Optional[Dict[str, Any]] = None
    inventory_analysis: Optional[Dict[str, Any]] = None
    error_analysis: Optional[Dict[str, Any]] = None
    rss_context: Optional[Dict[str, Any]] = None
    db_context: Optional[Dict[str, Any]] = None
    reroute_recommendations: List[Dict[str, Any]] = []
    maintenance_tickets: List[Dict[str, Any]] = []
    rebalancing_suggestions: List[Dict[str, Any]] = []
    escalations: List[Dict[str, Any]] = []
    reasoning: str = ""
