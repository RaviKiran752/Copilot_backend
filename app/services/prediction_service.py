"""
Prediction Service - Business logic for ML predictions and forecasting.
"""
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from ops_copilot.agents.lstm_agents import SimpleCongestionAgent, SimpleUptimeAgent

logger = logging.getLogger(__name__)


class PredictionService:
    """
    Service for managing prediction operations.
    Orchestrates ML agents and coordinates with alert service.
    """
    
    def __init__(self):
        """Initialize prediction service with ML agents"""
        self.congestion_agent = SimpleCongestionAgent()
        self.uptime_agent = SimpleUptimeAgent()
        logger.info("✅ Prediction service initialized")
    
    async def run_prediction_cycle(self) -> Dict[str, Any]:
        """
        Run full prediction cycle for all stations and devices.
        
        Returns:
            Dict containing prediction results and metadata
        """
        try:
            logger.info("[PREDICTION CYCLE] Starting...")
            start_time = datetime.utcnow()
            
            # Run congestion predictions
            congestion_results = self.congestion_agent.run()
            logger.info(f"✅ Congestion predictions: {len(congestion_results)} stations")
            
            # Run uptime predictions
            uptime_results = self.uptime_agent.run()
            logger.info(f"✅ Uptime predictions: {len(uptime_results)} devices")
            
            # Calculate duration
            duration = (datetime.utcnow() - start_time).total_seconds()
            
            return {
                "status": "success",
                "timestamp": datetime.utcnow().isoformat(),
                "duration_seconds": duration,
                "congestion": {
                    "count": len(congestion_results),
                    "results": congestion_results
                },
                "uptime": {
                    "count": len(uptime_results),
                    "results": uptime_results
                }
            }
            
        except Exception as e:
            logger.error(f"❌ Prediction cycle failed: {e}")
            raise
    
    async def get_congestion_predictions(
        self,
        station_id: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get congestion predictions.
        
        Args:
            station_id: Optional station ID to filter by
            limit: Maximum number of results
            
        Returns:
            List of prediction results
        """
        try:
            results = self.congestion_agent.run(limit=limit)
            
            if station_id:
                results = [r for r in results if r.get('station_id') == station_id]
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Failed to get congestion predictions: {e}")
            raise
    
    async def get_uptime_predictions(
        self,
        device_id: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get uptime predictions.
        
        Args:
            device_id: Optional device ID to filter by
            limit: Maximum number of results
            
        Returns:
            List of prediction results
        """
        try:
            results = self.uptime_agent.run(limit=limit)
            
            if device_id:
                results = [r for r in results if r.get('device_id') == device_id]
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Failed to get uptime predictions: {e}")
            raise
    
    async def trigger_predictions(self) -> Dict[str, Any]:
        """
        Manually trigger prediction cycle.
        
        Returns:
            Status message
        """
        logger.info("🔄 Manual prediction trigger requested")
        return await self.run_prediction_cycle()
