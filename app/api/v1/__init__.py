"""
API v1 routes initialization.
"""
from fastapi import APIRouter

from app.api.v1.routes import health, predictions, alerts, stations, ingestion

# Create main v1 router
api_router = APIRouter(prefix="/api/v1")

# Include all route modules
api_router.include_router(predictions.router)
api_router.include_router(alerts.router)
api_router.include_router(stations.router)
api_router.include_router(ingestion.router)

# Health routes at root level (not under /api/v1)
root_router = APIRouter()
root_router.include_router(health.router)
