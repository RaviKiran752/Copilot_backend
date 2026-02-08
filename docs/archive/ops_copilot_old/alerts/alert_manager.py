"""
Alert Manager
Orchestrates alert generation, escalation, and notification
"""

from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging

from ops_copilot.db.engine import db_engine
from ops_copilot.db.queries import AlertQueries, RecommendationQueries
from ops_copilot.db.models import AlertSeverity
from ops_copilot.alerts.alert_rules import AlertRuleEngine
from ops_copilot.agents.congestion_agent import CongestionPredictionResult
from ops_copilot.agents.soc_uptime_agent import UptimePredictionResult
from ops_copilot.agents.inventory_agent import InventoryForecastResult

logger = logging.getLogger(__name__)


class AlertManager:
    """Manages alert lifecycle and escalation"""
    
    def __init__(self):
        self.rule_engine = AlertRuleEngine()
    
    def process_agent_outputs(self, congestion: List[CongestionPredictionResult],
                             uptime: List[UptimePredictionResult],
                             inventory: List[InventoryForecastResult]) -> Dict:
        """
        Main entry point: Process all agent predictions and trigger alerts
        
        Returns:
            Dict with alert results and statistics
        """
        logger.info("Alert Manager: Processing agent predictions")
        
        # Run rule engine
        rule_results = self.rule_engine.process_predictions(
            congestion=congestion,
            uptime=uptime,
            inventory=inventory
        )
        
        # Get all active alerts (for escalation tracking)
        with db_engine.session_generator() as session:
            active_alerts = AlertQueries.get_active_alerts(session)
            critical_alerts = AlertQueries.get_critical_alerts(session)
        
        result = {
            'alerts_created': rule_results['stats']['alerts_created'],
            'active_alerts': len(active_alerts),
            'critical_alerts': len(critical_alerts),
            'stats': rule_results['stats'],
            'alerts': rule_results['alerts']
        }
        
        logger.info(f"Alert summary: {result['alerts_created']} created, "
                   f"{result['active_alerts']} active, {result['critical_alerts']} critical")
        
        return result
    
    def get_active_alerts(self, station_id: Optional[str] = None) -> List:
        """Get all active unacknowledged alerts"""
        with db_engine.session_generator() as session:
            return AlertQueries.get_active_alerts(session, station_id=station_id)
    
    def get_critical_alerts(self) -> List:
        """Get all CRITICAL severity alerts"""
        with db_engine.session_generator() as session:
            return AlertQueries.get_critical_alerts(session)
    
    def acknowledge_alert(self, alert_id: str, acknowledged_by: str) -> bool:
        """Acknowledge an alert"""
        try:
            with db_engine.session_generator() as session:
                alert = AlertQueries.acknowledge_alert(session, alert_id, acknowledged_by)
                logger.info(f"Alert {alert_id} acknowledged by {acknowledged_by}")
                return alert is not None
        except Exception as e:
            logger.error(f"Failed to acknowledge alert: {e}")
            return False
    
    def get_alert_summary(self) -> Dict:
        """Get summary of current alert state"""
        try:
            with db_engine.session_generator() as session:
                active = AlertQueries.get_active_alerts(session)
                critical = AlertQueries.get_critical_alerts(session)
                
                # Count by type
                by_type = {}
                for alert in active:
                    alert_type = alert.alert_type
                    by_type[alert_type] = by_type.get(alert_type, 0) + 1
                
                # Count by station
                by_station = {}
                for alert in active:
                    station_id = alert.station_id
                    by_station[station_id] = by_station.get(station_id, 0) + 1
                
                return {
                    'active_count': len(active),
                    'critical_count': len(critical),
                    'by_type': by_type,
                    'by_station': by_station,
                    'last_updated': datetime.utcnow().isoformat()
                }
        except Exception as e:
            logger.error(f"Failed to get alert summary: {e}")
            return {
                'error': str(e),
                'active_count': 0,
                'critical_count': 0
            }
