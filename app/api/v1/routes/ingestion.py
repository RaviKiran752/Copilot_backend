"""
Data ingestion endpoints.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime
import logging

router = APIRouter(prefix="/ingest", tags=["Data Ingestion"])
logger = logging.getLogger(__name__)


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


@router.post("/station-data")
async def ingest_station_data(data: StationDataInput):
    """
    Ingest station data from frontend or IoT devices.
    
    Request Body:
        StationDataInput schema
    """
    try:
        logger.info(f"📥 Received station data: {data.stationID}")
        
        # TODO: Store in database
        # await db.store_station_data(data.dict())
        
        return {
            "status": "success",
            "message": f"Station data for {data.stationID} ingested",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"❌ Ingest error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/soc-data")
async def ingest_soc_data(data: SOCDataInput):
    """
    Ingest SOC data from IoT devices.
    
    Request Body:
        SOCDataInput schema
    """
    try:
        logger.info(f"📥 Received SOC data: {data.deviceId}")
        
        # TODO: Store in database
        # await db.store_soc_data(data.dict())
        
        return {
            "status": "success",
            "message": f"SOC data for {data.deviceId} ingested",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"❌ Ingest error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
