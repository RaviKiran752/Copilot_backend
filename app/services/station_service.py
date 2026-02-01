"""
Station Service - Business logic for station operations.
"""
import csv
import math
import os
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class StationService:
    """
    Service for managing station-related operations.
    Handles nearby station queries, station data, etc.
    """
    
    def __init__(self):
        """Initialize station service"""
        logger.info("✅ Station service initialized")
    
    async def get_nearby_stations(
        self,
        latitude: float,
        longitude: float,
        radius_km: float = 5.0,
        limit: int = 10
    ) -> Dict[str, Any]:
        """
        Find stations near given coordinates.
        
        Args:
            latitude: User latitude
            longitude: User longitude
            radius_km: Search radius in kilometers
            limit: Maximum number of results
            
        Returns:
            Nearby stations with distances
        """
        try:
            logger.info(f"🔍 Finding stations near ({latitude}, {longitude}) within {radius_km}km")
            
            # Load station coordinates from CSV
            csv_path = os.path.join(
                os.path.dirname(__file__),
                '../../Ai_Copilot/station_distances_with_coords.csv'
            )
            
            if not os.path.exists(csv_path):
                logger.warning(f"CSV not found at {csv_path}")
                return {
                    "status": "success",
                    "nearby_stations": [],
                    "user_location": {"latitude": latitude, "longitude": longitude},
                    "timestamp": datetime.utcnow().isoformat()
                }
            
            stations_data = []
            
            with open(csv_path, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        station_id = row.get('stationId', row.get('station_id', ''))
                        lat = float(row.get('latitude', row.get('lat', 0)))
                        lon = float(row.get('longitude', row.get('lon', 0)))
                        
                        distance = self._haversine_distance(latitude, longitude, lat, lon)
                        
                        if distance <= radius_km:
                            stations_data.append({
                                'station_id': station_id,
                                'latitude': lat,
                                'longitude': lon,
                                'distance_km': round(distance, 2),
                                'name': f'Station {station_id}',
                                'location': f'{lat:.4f}, {lon:.4f}'
                            })
                    except (ValueError, KeyError):
                        continue
            
            # Sort by distance and limit
            stations_data.sort(key=lambda x: x['distance_km'])
            nearby_stations = stations_data[:limit]
            
            logger.info(f"✅ Found {len(nearby_stations)} stations within {radius_km}km")
            
            return {
                "status": "success",
                "user_location": {"latitude": latitude, "longitude": longitude},
                "radius_km": radius_km,
                "count": len(nearby_stations),
                "nearby_stations": nearby_stations,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Nearby stations error: {e}")
            raise
    
    def _haversine_distance(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float
    ) -> float:
        """
        Calculate distance between two coordinates using Haversine formula.
        
        Args:
            lat1, lon1: First coordinate
            lat2, lon2: Second coordinate
            
        Returns:
            Distance in kilometers
        """
        R = 6371  # Earth radius in km
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (
            math.sin(dlat/2)**2 +
            math.cos(math.radians(lat1)) *
            math.cos(math.radians(lat2)) *
            math.sin(dlon/2)**2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        return R * c
