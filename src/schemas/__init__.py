"""
Pydantic schemas for API request/response validation.
"""
from src.schemas.station import (
    StationDataInput,
    SOCDataInput,
    StationLocation,
    NearbyStationQuery,
    NearbyStationResponse,
)
from src.schemas.prediction import (
    PredictionResponse,
    UptimePredictionResponse,
    PredictionTriggerResponse,
)
from src.schemas.alert import (
    AlertNotification,
    AlertQuery,
    AlertsResponse,
)
from src.schemas.websocket import (
    WebSocketMessage,
    ChatMessage,
    CommandMessage,
    SystemMessage,
    TypingIndicator,
    AlertMessage,
    DataMessage,
    OrchestrationMessage,
)

__all__ = [
    # Station schemas
    "StationDataInput",
    "SOCDataInput",
    "StationLocation",
    "NearbyStationQuery",
    "NearbyStationResponse",
    # Prediction schemas
    "PredictionResponse",
    "UptimePredictionResponse",
    "PredictionTriggerResponse",
    # Alert schemas
    "AlertNotification",
    "AlertQuery",
    "AlertsResponse",
    # WebSocket schemas
    "WebSocketMessage",
    "ChatMessage",
    "CommandMessage",
    "SystemMessage",
    "TypingIndicator",
    "AlertMessage",
    "DataMessage",
    "OrchestrationMessage",
]
