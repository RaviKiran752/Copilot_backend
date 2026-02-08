"""
Station-related API endpoints.
"""
import logging
from datetime import datetime
from typing import List

from fastapi import APIRouter, HTTPException, Depends

from src.schemas import StationDataInput, SOCDataInput, NearbyStationQuery
from src.api.dependencies import get_backend_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/station-data")
async def ingest_station_data(data: StationDataInput):
    """
    Ingest station data from frontend.

    Args:
        data: Station data input

    Returns:
        dict: Success status and timestamp
    """
    try:
        logger.info(f"📥 Received station data: {data.stationID}")


        # repository.insert_station_data(data.dict())

        return {
            "status": "success",
            "message": f"Station data for {data.stationID} ingested",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Ingest error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/soc-data")
async def ingest_soc_data(data: SOCDataInput):
    """
    Ingest SOC (State of Charge) data from IoT devices.

    Args:
        data: SOC data input

    Returns:
        dict: Success status and timestamp
    """
    try:
        logger.info(f"📥 Received SOC data: {data.deviceId}")


        # repository.insert_soc_data(data.dict())

        return {
            "status": "success",
            "message": f"SOC data for {data.deviceId} ingested",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Ingest error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/stations/all")
async def get_all_stations(backend = Depends(get_backend_service)):
    """
    Get all stations from the database.

    Returns:
        dict: List of all stations
    """
    try:

        # stations = repository.get_all_stations()

        return {
            "status": "success",
            "count": 0,
            "stations": [],
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error fetching stations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stations/nearby")
async def get_nearby_stations(
    latitude: float,
    longitude: float,
    radius_km: float = 5.0,
    limit: int = 10,
    backend = Depends(get_backend_service)
):
    """
    Find nearby stations based on coordinates.

    Args:
        latitude: User latitude
        longitude: User longitude
        radius_km: Search radius in kilometers
        limit: Maximum number of results

    Returns:
        dict: List of nearby stations with distances
    """
    try:

        # stations = repository.find_nearby_stations(latitude, longitude, radius_km, limit)

        return {
            "status": "success",
            "query": {
                "latitude": latitude,
                "longitude": longitude,
                "radius_km": radius_km
            },
            "count": 0,
            "stations": [],
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error finding nearby stations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stations/predict-congestion")
async def predict_station_congestion(
    station_id: str,
    backend = Depends(get_backend_service)
):
    """
    Predict congestion for a specific station.

    Args:
        station_id: Station identifier

    Returns:
        dict: Congestion prediction for the station
    """
    try:
        logger.info(f"🔮 Predicting congestion for station: {station_id}")

        # Run congestion prediction for specific station
        results = backend.congestion_agent.run(limit=1)
        filtered = [r for r in results if r.get('station_id') == station_id]

        if not filtered:
            raise HTTPException(status_code=404, detail=f"Station {station_id} not found")

        return {
            "status": "success",
            "prediction": filtered[0],
            "timestamp": datetime.utcnow().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
