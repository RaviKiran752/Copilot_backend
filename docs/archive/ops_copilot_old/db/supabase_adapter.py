"""
Supabase Data Adapter
Direct SQL queries to Supabase tables without ORM overhead
"""

import os
from sqlalchemy import text, create_engine
from typing import Dict, List, Tuple, Any
import logging
import pandas as pd

logger = logging.getLogger(__name__)

# Direct Supabase connection
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:password@localhost:5432/postgres"
)


class SupabaseAdapter:
    """Direct connection to Supabase for raw data access"""
    
    def __init__(self):
        """Initialize Supabase engine"""
        try:
            self.engine = create_engine(
                DATABASE_URL,
                pool_size=5,
                max_overflow=10,
                pool_pre_ping=True
            )
            # Test connection
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("✅ Supabase connection successful")
        except Exception as e:
            logger.error(f"❌ Supabase connection failed: {e}")
            raise
    
    def get_station_data(self, station_id: str = None, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Fetch station data from Supabase
        
        Columns: timestamp, stationID, avg_soc, location, swap_rate, 
                 vehicle_count, available_inventory, congestion
        """
        try:
            with self.engine.connect() as conn:
                if station_id:
                    query = text("""
                        SELECT * FROM station_data 
                        WHERE "stationID" = :station_id 
                        ORDER BY timestamp DESC 
                        LIMIT :limit
                    """)
                    result = conn.execute(
                        query, 
                        {"station_id": station_id, "limit": limit}
                    )
                else:
                    query = text("""
                        SELECT * FROM station_data 
                        ORDER BY timestamp DESC 
                        LIMIT :limit
                    """)
                    result = conn.execute(query, {"limit": limit})
                
                rows = result.fetchall()
                return [dict(row._mapping) for row in rows]
        except Exception as e:
            logger.error(f"Failed to fetch station data: {e}")
            return []
    
    def get_soc_data(self, device_id: str = None, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Fetch SOC (State of Charge) data from Supabase
        
        Columns: date, deviceId, ts, lat, lon, soc, discharging_time, charge_start_time
        """
        try:
            with self.engine.connect() as conn:
                if device_id:
                    query = text("""
                        SELECT * FROM soc_data 
                        WHERE deviceId = :device_id 
                        ORDER BY ts DESC 
                        LIMIT :limit
                    """)
                    result = conn.execute(
                        query,
                        {"device_id": device_id, "limit": limit}
                    )
                else:
                    query = text("""
                        SELECT * FROM soc_data 
                        ORDER BY ts DESC 
                        LIMIT :limit
                    """)
                    result = conn.execute(query, {"limit": limit})
                
                rows = result.fetchall()
                return [dict(row._mapping) for row in rows]
        except Exception as e:
            logger.error(f"Failed to fetch SOC data: {e}")
            return []
    
    def get_all_station_ids(self) -> List[str]:
        """Get list of all unique station IDs"""
        try:
            with self.engine.connect() as conn:
                query = text('SELECT DISTINCT "stationID" FROM station_data ORDER BY "stationID"')
                result = conn.execute(query)
                rows = result.fetchall()
                return [row[0] for row in rows if row[0]]
        except Exception as e:
            logger.error(f"Failed to fetch station IDs: {e}")
            return []
    
    def get_all_device_ids(self) -> List[str]:
        """Get list of all unique device IDs from SOC data"""
        try:
            with self.engine.connect() as conn:
                query = text("SELECT DISTINCT deviceId FROM soc_data ORDER BY deviceId")
                result = conn.execute(query)
                rows = result.fetchall()
                return [row[0] for row in rows if row[0]]
        except Exception as e:
            logger.error(f"Failed to fetch device IDs: {e}")
            return []
    
    def get_station_sequence(self, station_id: str, lookback_hours: int = 24) -> pd.DataFrame:
        """
        Get historical sequence for a station (for LSTM input)
        
        Returns DataFrame with shape (seq_len, num_features)
        """
        try:
            with self.engine.connect() as conn:
                query = text("""
                    SELECT 
                        avg_soc, swap_rate, vehicle_count, 
                        available_inventory, congestion
                    FROM station_data
                    WHERE "stationID" = :station_id
                    AND timestamp >= NOW() - INTERVAL ':lookback hours'
                    ORDER BY timestamp ASC
                """)
                result = conn.execute(
                    query,
                    {"station_id": station_id, "lookback": lookback_hours}
                )
                
                rows = result.fetchall()
                if not rows:
                    return None
                
                df = pd.DataFrame(rows, columns=['avg_soc', 'swap_rate', 'vehicle_count', 'available_inventory', 'congestion'])
                return df
        except Exception as e:
            logger.error(f"Failed to fetch station sequence: {e}")
            return None
    
    def get_charger_sequence(self, device_id: str, lookback_hours: int = 24) -> pd.DataFrame:
        """
        Get historical SOC sequence for a charger/device
        
        Returns DataFrame with SOC values for LSTM input
        """
        try:
            with self.engine.connect() as conn:
                query = text("""
                    SELECT soc, lat, lon
                    FROM soc_data
                    WHERE deviceId = :device_id
                    AND ts >= NOW() - INTERVAL ':lookback hours'
                    ORDER BY ts ASC
                """)
                result = conn.execute(
                    query,
                    {"device_id": device_id, "lookback": lookback_hours}
                )
                
                rows = result.fetchall()
                if not rows:
                    return None
                
                df = pd.DataFrame(rows, columns=['soc', 'lat', 'lon'])
                return df
        except Exception as e:
            logger.error(f"Failed to fetch charger sequence: {e}")
            return None
    
    def save_congestion_alert(self, station_id: str, congestion: float, risk_level: str) -> bool:
        """
        Save congestion alert to Supabase (or log for external storage)
        """
        try:
            logger.info(f"🚨 Alert: Station {station_id} - Congestion {congestion:.1%} ({risk_level})")
            # In production, insert into alerts table
            # For now, just log
            return True
        except Exception as e:
            logger.error(f"Failed to save alert: {e}")
            return False
    
    def save_uptime_alert(self, device_id: str, uptime: float, risk_level: str) -> bool:
        """Save uptime alert"""
        try:
            logger.info(f"🚨 Alert: Device {device_id} - Uptime {uptime:.1%} ({risk_level})")
            return True
        except Exception as e:
            logger.error(f"Failed to save uptime alert: {e}")
            return False
    
    def health_check(self) -> bool:
        """Test Supabase connection"""
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("✅ Supabase health check passed")
            return True
        except Exception as e:
            logger.error(f"❌ Supabase health check failed: {e}")
            return False


# Singleton instance
_adapter_instance = None


def get_supabase_adapter() -> SupabaseAdapter:
    """Get or create singleton Supabase adapter"""
    global _adapter_instance
    if _adapter_instance is None:
        _adapter_instance = SupabaseAdapter()
    return _adapter_instance
