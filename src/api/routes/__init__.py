"""
API route modules.
"""
from src.api.routes import health, stations, predictions, alerts, websocket

__all__ = ["health", "stations", "predictions", "alerts", "websocket"]
