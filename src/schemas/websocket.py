"""
Pydantic schemas for WebSocket communication.
"""
from pydantic import BaseModel, Field
from typing import Literal, Optional, Dict, Any, List


class WebSocketMessage(BaseModel):
    """Base WebSocket message schema."""
    type: Literal["message", "command", "system", "typing", "alert", "data", "orchestration"]
    timestamp: Optional[str] = None


class ChatMessage(WebSocketMessage):
    """Chat message from user or assistant."""
    type: Literal["message"] = "message"
    sender: Optional[Literal["user", "assistant"]] = None
    message: str = Field(..., description="Message content")
    context_used: Optional[List[str]] = Field(default=None, description="Context keys used in response")


class CommandMessage(WebSocketMessage):
    """Command message for special operations."""
    type: Literal["command"] = "command"
    command: Literal[
        "get_predictions",
        "get_uptime",
        "get_alerts",
        "trigger_predictions"
    ] = Field(..., description="Command to execute")


class SystemMessage(WebSocketMessage):
    """System notification message."""
    type: Literal["system"] = "system"
    message: str = Field(..., description="System message content")


class TypingIndicator(WebSocketMessage):
    """Typing indicator message."""
    type: Literal["typing"] = "typing"


class AlertMessage(WebSocketMessage):
    """Alert broadcast message."""
    type: Literal["alert"] = "alert"
    data: Dict[str, Any] = Field(..., description="Alert data")


class DataMessage(WebSocketMessage):
    """Data response message."""
    type: Literal["data"] = "data"
    data_type: Literal["predictions", "uptime", "alerts"] = Field(
        ..., description="Type of data"
    )
    count: int = Field(..., description="Number of items")
    preview: Optional[List[Dict[str, Any]]] = Field(None, description="Preview of data")
    alerts: Optional[List[Dict[str, Any]]] = Field(None, description="Full alerts list")


class OrchestrationMessage(WebSocketMessage):
    """Orchestration result message."""
    type: Literal["orchestration"] = "orchestration"
    result: Dict[str, Any] = Field(..., description="Orchestration result")
