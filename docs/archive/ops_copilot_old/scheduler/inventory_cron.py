"""
Inventory Rebalancing Scheduler
Cron-based task for daily inventory rebalancing recommendations
"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import json

from ops_copilot.config import REBALANCE_RECOMMENDATION_THRESHOLD
from ops_copilot.db.engine import db_engine
from ops_copilot.db.queries import StationQueries, RecommendationQueries
from ops_copilot.db.models import Station
from ops_copilot.agents.inventory_agent import InventoryAgent
from ops_copilot.reasoning.bedrock_claude import BedrockClaude

logger = logging.getLogger(__name__)


class InventoryRebalancingScheduler:
    """Scheduler for daily inventory rebalancing recommendations"""
    
    def __init__(self):
        self.inventory_agent = InventoryAgent()
        self.bedrock = BedrockClaude()
        self.recommendation_ttl_hours = 24  # Recommendations expire after 24 hours
    
    def run(self) -> Dict:
        """
        Execute daily inventory rebalancing check
        
        This is called by scheduler (e.g., Celery, APScheduler)
        """
        logger.info("Inventory Rebalancing Scheduler: Starting daily run")
        
        try:
            with db_engine.session_generator() as session:
                # Get all stations
                stations = StationQueries.get_all_active_stations(session)
                
                if not stations:
                    logger.warning("No active stations found")
                    return {'status': 'no_stations', 'recommendations': 0}
                
                # Prepare station data
                station_data = {}
                for station in stations:
                    station_data[station.station_id] = {
                        'available': self._get_available_inventory(station),
                        'capacity': station.capacity,
                        'historical_swaps': self._get_historical_swaps(station)
                    }
                
                # Run inventory agent
                forecasts = self.inventory_agent.run(station_data)
                
                recommendations_created = 0
                
                # Generate recommendations for high imbalance
                for forecast in forecasts:
                    if forecast.forecast_imbalance >= REBALANCE_RECOMMENDATION_THRESHOLD:
                        # Get explanation from Claude
                        explanation = self.bedrock.explain_inventory_recommendation(
                            station_id=forecast.station_id,
                            forecast_imbalance=forecast.forecast_imbalance,
                            available=forecast.available_inventory,
                            needed=forecast.needed_inventory
                        )
                        
                        # Calculate required shipment
                        deficit = forecast.needed_inventory - forecast.available_inventory
                        
                        # Find nearby stations with surplus
                        nearby_surplus = self._find_nearby_surplus_stations(session, forecast.station_id)
                        
                        if nearby_surplus:
                            source_stations = ", ".join([s[0] for s in nearby_surplus[:2]])
                            action = f"Transfer {deficit} units from nearby stations ({source_stations}) to {forecast.station_id}"
                        else:
                            action = f"Request external shipment of {deficit} units to {forecast.station_id}"
                        
                        # Save recommendation
                        expires_at = datetime.utcnow() + timedelta(hours=self.recommendation_ttl_hours)
                        
                        rec = RecommendationQueries.save_recommendation(
                            session=session,
                            station_id=forecast.station_id,
                            rec_type="REBALANCE",
                            action=action,
                            rationale=explanation.get('rationale', forecast.rationale),
                            expected_impact=explanation.get('expected_benefit', 'Improved inventory balance'),
                            confidence=forecast.confidence,
                            priority=explanation.get('priority', 'MEDIUM'),
                            expires_at=expires_at
                        )
                        
                        recommendations_created += 1
                        logger.info(f"Recommendation created for {forecast.station_id}: {rec.id}")
                
                return {
                    'status': 'success',
                    'stations_checked': len(stations),
                    'forecasts': len(forecasts),
                    'recommendations': recommendations_created,
                    'timestamp': datetime.utcnow().isoformat()
                }
        
        except Exception as e:
            logger.error(f"Inventory rebalancing scheduler error: {e}", exc_info=True)
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _get_available_inventory(self, station: Station) -> int:
        """Get current available inventory for a station"""
        # In production, query from real-time inventory system
        # For now, return random value
        import random
        return random.randint(2, station.capacity)
    
    def _get_historical_swaps(self, station: Station) -> List[int]:
        """Get historical swap counts for demand forecasting"""
        # In production, query from transactions table
        # For now, return typical pattern
        return [5, 6, 4, 7, 5, 6, 8, 5, 7, 4, 6, 5] * 2  # 24 hourly values
    
    def _find_nearby_surplus_stations(self, session, station_id: str, radius_km: float = 10.0) -> List:
        """Find nearby stations with surplus inventory"""
        station = StationQueries.get_station(session, station_id)
        if not station:
            return []
        
        nearby = StationQueries.get_nearby_stations(session, station.latitude, station.longitude, radius_km)
        
        # Filter for stations with surplus
        surplus_stations = []
        for s in nearby:
            if s.station_id == station_id:
                continue
            
            available = self._get_available_inventory(s)
            if available >= s.capacity * 0.7:  # 70%+ utilization = surplus
                surplus_stations.append((s.station_id, available))
        
        return sorted(surplus_stations, key=lambda x: x[1], reverse=True)


# Singleton instance
inventory_scheduler = InventoryRebalancingScheduler()


def run_inventory_rebalancing() -> Dict:
    """Entry point for scheduler"""
    return inventory_scheduler.run()
