"""
Inventory Agent
Forecasts inventory imbalance across stations
"""

import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass
import logging

from ops_copilot.db.engine import db_engine
from ops_copilot.db.models import Station, Charger
from ops_copilot.db.queries import StationQueries

logger = logging.getLogger(__name__)


@dataclass
class InventoryForecastResult:
    """Result from inventory forecasting"""
    station_id: str
    forecast_imbalance: float  # 0.0 to 1.0
    available_inventory: int
    needed_inventory: int
    confidence: float
    rationale: str


class InventoryAgent:
    """Agent for forecasting inventory imbalance"""
    
    def __init__(self):
        self.lookback_hours = 24
        self.forecast_horizon = 6  # hours
    
    def calculate_imbalance(self, available: int, capacity: int) -> float:
        """
        Calculate inventory imbalance metric
        
        Args:
            available: Number of available batteries
            capacity: Station capacity
        
        Returns:
            Imbalance metric 0.0 to 1.0 (0=perfect, 1=critically low)
        """
        if capacity == 0:
            return 0.0
        
        utilization = available / capacity
        
        # Imbalance increases as we move away from 50% utilization
        if utilization >= 0.5:
            # More surplus = lower imbalance (surplus is good)
            imbalance = 1.0 - utilization
        else:
            # Less than 50% = high imbalance risk
            imbalance = 1.0 - utilization
        
        return max(0.0, min(1.0, imbalance))
    
    def forecast_demand(self, historical_swaps: List[int]) -> int:
        """
        Simple demand forecasting using average
        In production, use ARIMA or ML models
        """
        if not historical_swaps:
            return 5  # Default
        return int(np.mean(historical_swaps[-self.lookback_hours:]))
    
    def run(self, station_data: Dict[str, Dict]) -> List[InventoryForecastResult]:
        """
        Run inventory forecasting
        
        Args:
            station_data: Dict mapping station_id to {
                'available': int,
                'capacity': int,
                'historical_swaps': List[int]
            }
        
        Returns:
            List of forecast results
        """
        results = []
        
        try:
            with db_engine.session_generator() as session:
                for station_id, data in station_data.items():
                    available = data.get('available', 0)
                    capacity = data.get('capacity', 10)
                    historical = data.get('historical_swaps', [])
                    
                    # Forecast demand for next 6 hours
                    avg_demand = self.forecast_demand(historical)
                    total_demand = avg_demand * self.forecast_horizon
                    
                    # Projected inventory
                    projected_available = max(0, available - total_demand)
                    
                    # Imbalance
                    imbalance = self.calculate_imbalance(projected_available, capacity)
                    
                    # Risk level
                    if imbalance >= 0.80:
                        risk = "CRITICAL"
                        confidence = 0.90
                    elif imbalance >= 0.60:
                        risk = "HIGH"
                        confidence = 0.85
                    elif imbalance >= 0.40:
                        risk = "MEDIUM"
                        confidence = 0.80
                    else:
                        risk = "LOW"
                        confidence = 0.75
                    
                    result = InventoryForecastResult(
                        station_id=station_id,
                        forecast_imbalance=imbalance,
                        available_inventory=projected_available,
                        needed_inventory=capacity // 2,  # Target 50% utilization
                        confidence=confidence,
                        rationale=f"Forecast {imbalance:.1%} imbalance; expect {total_demand} swaps in {self.forecast_horizon}h"
                    )
                    
                    results.append(result)
                    logger.info(f"Station {station_id}: {risk} inventory imbalance ({imbalance:.1%})")
        
        except Exception as e:
            logger.error(f"Inventory agent error: {e}", exc_info=True)
        
        return results
