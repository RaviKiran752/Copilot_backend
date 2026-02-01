"""
Station endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException

from app.services.station_service import StationService
from app.dependencies import get_station_service

router = APIRouter(prefix="/stations", tags=["Stations"])


@router.get("/nearby")
async def get_nearby_stations(
    latitude: float,
    longitude: float,
    radius_km: float = 5.0,
    limit: int = 10,
    service: StationService = Depends(get_station_service)
):
    """
    Get stations near given coordinates.
    
    Query Parameters:
        - latitude: User latitude
        - longitude: User longitude
        - radius_km: Search radius in kilometers (default: 5.0)
        - limit: Maximum number of results (default: 10)
    """
    try:
        result = await service.get_nearby_stations(
            latitude, longitude, radius_km, limit
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
