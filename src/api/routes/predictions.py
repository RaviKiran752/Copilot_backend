"""
Prediction-related API endpoints.
"""
import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends

from src.api.dependencies import get_backend_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/predictions")
async def get_predictions(
    station_id: Optional[str] = None,
    limit: int = 10,
    backend = Depends(get_backend_service)
):
    """
    Get congestion predictions.

    Args:
        station_id: Optional station ID to filter by
        limit: Maximum number of predictions to return

    Returns:
        dict: List of predictions
    """
    try:
        logger.info(f"Fetching predictions (station_id={station_id}, limit={limit})")

        # Run congestion predictions
        results = backend.congestion_agent.run(limit=limit if not station_id else 100)

        # Filter by station if specified
        if station_id:
            results = [r for r in results if r.get('station_id') == station_id]
            results = results[:limit]

        return {
            "status": "success",
            "count": len(results),
            "predictions": results,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/uptime")
async def get_uptime_predictions(
    device_id: Optional[str] = None,
    limit: int = 10,
    backend = Depends(get_backend_service)
):
    """
    Get uptime predictions for devices.

    Args:
        device_id: Optional device ID to filter by
        limit: Maximum number of predictions to return

    Returns:
        dict: List of uptime predictions
    """
    try:
        logger.info(f"Fetching uptime predictions (device_id={device_id}, limit={limit})")

        # Run uptime predictions
        results = backend.uptime_agent.run(limit=limit if not device_id else 100)

        # Filter by device if specified
        if device_id:
            results = [r for r in results if r.get('device_id') == device_id]
            results = results[:limit]

        return {
            "status": "success",
            "count": len(results),
            "predictions": results,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Uptime prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/predictions/trigger")
async def trigger_predictions(backend = Depends(get_backend_service)):
    """
    Manually trigger prediction cycle.

    Returns:
        dict: Trigger status
    """
    try:
        logger.info("Manual prediction trigger requested")

        # Run predictions
        congestion_results = backend.congestion_agent.run(limit=10)
        uptime_results = backend.uptime_agent.run(limit=10)

        return {
            "status": "success",
            "message": "Predictions triggered successfully",
            "congestion_count": len(congestion_results),
            "uptime_count": len(uptime_results),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Trigger error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/explanation/congestion")
async def explain_congestion(
    station_id: str,
    backend = Depends(get_backend_service)
):
    """
    Get AI explanation for congestion prediction.

    Args:
        station_id: Station identifier

    Returns:
        dict: AI-generated explanation
    """
    try:
        logger.info(f"🤖 Generating congestion explanation for {station_id}")

        # Get latest prediction for station
        results = backend.congestion_agent.run(limit=1)
        station_data = next((r for r in results if r.get('station_id') == station_id), None)

        if not station_data:
            raise HTTPException(status_code=404, detail=f"No data found for station {station_id}")

        # Generate explanation using Claude
        prompt = f"""Explain why station {station_id} has {station_data.get('risk_level', 'UNKNOWN')} congestion risk.

Data:
- Predicted congestion: {station_data.get('predicted_congestion', 'N/A')}
- Vehicle count: {station_data.get('vehicle_count', 'N/A')}
- Available inventory: {station_data.get('available_inventory', 'N/A')}

Provide a brief, actionable explanation."""

        explanation = backend.call_claude(prompt, max_tokens=200)

        return {
            "status": "success",
            "station_id": station_id,
            "explanation": explanation,
            "data": station_data,
            "timestamp": datetime.utcnow().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Explanation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/recommendation/reroute")
async def get_reroute_recommendation(
    station_id: str,
    backend = Depends(get_backend_service)
):
    """
    Get AI recommendation for rerouting from congested station.

    Args:
        station_id: Congested station identifier

    Returns:
        dict: AI-generated reroute recommendation
    """
    try:
        logger.info(f"🤖 Generating reroute recommendation for {station_id}")

        # Get congestion data
        results = backend.congestion_agent.run(limit=10)

        prompt = f"""Station {station_id} is congested. Recommend alternative stations for drivers to reroute to.

Available stations data:
{results[:5]}

Provide a brief recommendation with 2-3 alternative stations."""

        recommendation = backend.call_claude(prompt, max_tokens=250)

        return {
            "status": "success",
            "station_id": station_id,
            "recommendation": recommendation,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Recommendation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
