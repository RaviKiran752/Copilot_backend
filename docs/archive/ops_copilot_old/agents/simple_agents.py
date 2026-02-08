"""
Simplified Congestion Analysis Agent
Works directly with Supabase data without PyTorch dependency
Uses heuristic congestion calculation from swap_rate and vehicle_count
"""

import logging
from datetime import datetime
from typing import List, Dict, Any
import numpy as np

from ops_copilot.db.supabase_adapter import get_supabase_adapter

logger = logging.getLogger(__name__)


class SimpleCongestionAgent:
    """
    Agent that analyzes station congestion from Supabase data
    Uses heuristic: congestion = (vehicle_count / available_inventory) with swap_rate adjustment
    """
    
    def __init__(self):
        self.adapter = get_supabase_adapter()
        logger.info("Congestion agent initialized (heuristic mode)")
    
    def calculate_congestion(self, swap_rate: float, vehicle_count: int, available_inventory: int, avg_soc: float) -> float:
        """
        Calculate congestion score (0.0 - 1.0) from operational metrics
        
        Args:
            swap_rate: Historical swaps per hour
            vehicle_count: Current vehicles waiting
            available_inventory: Available batteries
            avg_soc: Average state of charge
        
        Returns:
            Congestion score 0.0 (low) to 1.0 (high)
        """
        # Avoid division by zero
        if available_inventory == 0:
            return 1.0
        
        # Base congestion: ratio of vehicles to inventory
        base_congestion = min(1.0, vehicle_count / max(1, available_inventory))
        
        # Adjust by swap rate (high swap rate = high demand = higher congestion impact)
        if swap_rate > 0:
            # Normalize swap_rate (typical range 0-20 swaps/hour)
            swap_factor = min(1.0, swap_rate / 20.0)
            base_congestion = base_congestion * (0.7 + 0.3 * swap_factor)
        
        # Lower SOC increases effective congestion (less useful batteries)
        soc_factor = 1.0 - (avg_soc * 0.2)  # SOC reduces congestion pressure by up to 20%
        congestion = min(1.0, base_congestion * soc_factor)
        
        return float(congestion)
    
    def determine_risk_level(self, congestion: float) -> str:
        """Map congestion score to risk level"""
        if congestion >= 0.85:
            return "CRITICAL"
        elif congestion >= 0.65:
            return "HIGH"
        elif congestion >= 0.40:
            return "MEDIUM"
        else:
            return "LOW"
    
    def run(self) -> List[Dict[str, Any]]:
        """
        Analyze all stations and generate congestion alerts
        
        Returns:
            List of analysis results with station_id, congestion, risk_level
        """
        results = []
        
        try:
            # Get all stations
            station_ids = self.adapter.get_all_station_ids()
            logger.info(f"Analyzing {len(station_ids)} stations...")
            
            for station_id in station_ids:
                try:
                    # Get latest data
                    data = self.adapter.get_station_data(station_id=station_id, limit=1)
                    
                    if not data:
                        logger.warning(f"No data for station {station_id}")
                        continue
                    
                    latest = data[0]
                    
                    # Extract metrics
                    swap_rate = float(latest.get('swap_rate', 0.0))
                    vehicle_count = int(latest.get('vehicle_count', 0))
                    available_inventory = int(latest.get('available_inventory', 0))
                    avg_soc = float(latest.get('avg_soc', 0.5))
                    
                    # Calculate congestion
                    congestion = self.calculate_congestion(
                        swap_rate=swap_rate,
                        vehicle_count=vehicle_count,
                        available_inventory=available_inventory,
                        avg_soc=avg_soc
                    )
                    
                    risk_level = self.determine_risk_level(congestion)
                    
                    result = {
                        'station_id': station_id,
                        'predicted_congestion': congestion,
                        'confidence': 0.75,  # Heuristic-based
                        'risk_level': risk_level,
                        'swap_rate': swap_rate,
                        'vehicle_count': vehicle_count,
                        'available_inventory': available_inventory,
                        'avg_soc': avg_soc,
                        'timestamp': datetime.utcnow().isoformat()
                    }
                    
                    results.append(result)
                    
                    # Log if high risk
                    if risk_level in ['HIGH', 'CRITICAL']:
                        logger.warning(f"⚠️ {station_id}: {risk_level} congestion ({congestion:.1%})")
                    else:
                        logger.info(f"✅ {station_id}: {risk_level} congestion ({congestion:.1%})")
                
                except Exception as e:
                    logger.error(f"Error analyzing station {station_id}: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Congestion agent error: {e}")
        
        return results


class SimpleUptimeAgent:
    """
    Agent that analyzes charger uptime from Supabase SOC data
    Uptime based on SOC > 20% (usable battery)
    """
    
    def __init__(self):
        self.adapter = get_supabase_adapter()
        logger.info("Uptime agent initialized (heuristic mode)")
    
    def calculate_uptime(self, soc_values: List[float]) -> float:
        """
        Calculate uptime as percentage of samples with usable SOC (>20%)
        
        Args:
            soc_values: List of SOC values (0.0 - 1.0)
        
        Returns:
            Uptime percentage (0.0 - 1.0)
        """
        if not soc_values:
            return 0.5  # Unknown
        
        usable_count = sum(1 for soc in soc_values if soc > 0.2)
        return usable_count / len(soc_values)
    
    def determine_uptime_risk(self, uptime: float) -> str:
        """Map uptime to risk level"""
        if uptime < 0.40:
            return "CRITICAL"
        elif uptime < 0.60:
            return "HIGH"
        elif uptime < 0.80:
            return "MEDIUM"
        else:
            return "LOW"
    
    def run(self) -> List[Dict[str, Any]]:
        """
        Analyze all charger SOC data and generate uptime alerts
        
        Returns:
            List of uptime analysis results
        """
        results = []
        
        try:
            # Get sample of SOC data
            soc_data = self.adapter.get_soc_data(limit=500)
            
            if not soc_data:
                logger.warning("No SOC data available")
                return results
            
            # Group by device
            devices = {}
            for record in soc_data:
                device_id = record.get('deviceId')
                if not device_id:
                    continue
                
                if device_id not in devices:
                    devices[device_id] = []
                
                soc = float(record.get('soc', 0.5))
                devices[device_id].append(soc)
            
            logger.info(f"Analyzing {len(devices)} devices...")
            
            for device_id, soc_values in devices.items():
                try:
                    uptime = self.calculate_uptime(soc_values)
                    risk_level = self.determine_uptime_risk(uptime)
                    
                    result = {
                        'device_id': device_id,
                        'uptime': uptime,
                        'risk_level': risk_level,
                        'avg_soc': float(np.mean(soc_values)),
                        'samples': len(soc_values),
                        'timestamp': datetime.utcnow().isoformat()
                    }
                    
                    results.append(result)
                    
                    if risk_level in ['HIGH', 'CRITICAL']:
                        logger.warning(f"⚠️ {device_id}: {risk_level} uptime ({uptime:.1%})")
                    else:
                        logger.info(f"✅ {device_id}: {risk_level} uptime ({uptime:.1%})")
                
                except Exception as e:
                    logger.error(f"Error analyzing device {device_id}: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Uptime agent error: {e}")
        
        return results
