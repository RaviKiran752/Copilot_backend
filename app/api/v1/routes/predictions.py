"""
Prediction endpoints.
"""
from fastapi import APIRouter, Depends, BackgroundTasks
from typing import Optional

from app.services.prediction_service import PredictionService
from app.dependencies import get_prediction_service

router = APIRouter(prefix="/predictions", tags=["Predictions"])


@router.get("")
async def get_predictions(
    station_id: Optional[str] = None,
    limit: int = 10,
    service: PredictionService = Depends(get_prediction_service)
):
    """
    Get latest congestion predictions.
    
    Query Parameters:
        - station_id: Optional filter by station ID
        - limit: Maximum number of results (default: 10)
    """
    predictions = await service.get_congestion_predictions(station_id, limit)
    
    return {
        "status": "success",
        "count": len(predictions),
        "predictions": predictions
    }


@router.get("/uptime")
async def get_uptime(
    device_id: Optional[str] = None,
    limit: int = 10,
    service: PredictionService = Depends(get_prediction_service)
):
    """
    Get latest uptime predictions.
    
    Query Parameters:
        - device_id: Optional filter by device ID
        - limit: Maximum number of results (default: 10)
    """
    results = await service.get_uptime_predictions(device_id, limit)
    
    return {
        "status": "success",
        "count": len(results),
        "results": results
    }


@router.post("/trigger")
async def trigger_predictions(
    background_tasks: BackgroundTasks,
    service: PredictionService = Depends(get_prediction_service)
):
    """
    Manually trigger prediction cycle.
    Runs in background to avoid blocking.
    """
    background_tasks.add_task(service.run_prediction_cycle)
    
    return {
        "status": "success",
        "message": "Predictions triggered in background"
    }
