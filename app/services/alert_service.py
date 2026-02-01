"""
Alert Service - Business logic for alert management and broadcasting.
"""
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class AlertService:
    """
    Service for managing alerts and notifications.
    Handles alert generation, storage, and broadcasting.
    """
    
    def __init__(self):
        """Initialize alert service"""
        self.alerts: List[Dict[str, Any]] = []
        self.active_websocket_connections = set()
        logger.info("✅ Alert service initialized")
    
    def generate_alerts(
        self,
        congestion_results: List[Dict],
        uptime_results: List[Dict]
    ) -> List[Dict[str, Any]]:
        """
        Generate alerts from prediction results.
        
        Args:
            congestion_results: Congestion predictions
            uptime_results: Uptime predictions
            
        Returns:
            List of generated alerts
        """
        new_alerts = []
        
        try:
            # Filter CRITICAL and HIGH alerts
            critical_stations = [
                r for r in congestion_results 
                if r.get('risk_level') in ['CRITICAL', 'HIGH']
            ]
            critical_devices = [
                r for r in uptime_results 
                if r.get('risk_level') in ['CRITICAL', 'HIGH']
            ]
            
            # Create station alerts
            for station in critical_stations:
                alert = {
                    'alert_id': f"CONG_{station['station_id']}_{datetime.utcnow().isoformat()}",
                    'station_id': station['station_id'],
                    'type': 'CONGESTION',
                    'risk_level': station['risk_level'],
                    'predicted_congestion': station.get('predicted_congestion'),
                    'message': f"{station['risk_level']} congestion predicted at {station['station_id']}",
                    'created_at': datetime.utcnow().isoformat(),
                    'recommended_action': self._get_congestion_action(station['risk_level'])
                }
                new_alerts.append(alert)
                self.alerts.append(alert)
            
            # Create uptime alerts
            for device in critical_devices:
                alert = {
                    'alert_id': f"UPTIME_{device['device_id']}_{datetime.utcnow().isoformat()}",
                    'device_id': device['device_id'],
                    'type': 'UPTIME',
                    'risk_level': device['risk_level'],
                    'current_soc': device.get('current_soc'),
                    'message': f"{device['risk_level']} battery issue at {device['device_id']}",
                    'created_at': datetime.utcnow().isoformat(),
                    'recommended_action': self._get_uptime_action(
                        device['risk_level'],
                        device.get('current_soc', 0)
                    )
                }
                new_alerts.append(alert)
                self.alerts.append(alert)
            
            logger.info(f"📢 Generated {len(new_alerts)} alerts")
            return new_alerts
            
        except Exception as e:
            logger.error(f"❌ Alert generation error: {e}")
            return []
    
    def get_alerts(
        self,
        risk_level: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get alerts with optional filtering.
        
        Args:
            risk_level: Optional risk level filter
            limit: Maximum number of alerts to return
            
        Returns:
            List of alerts
        """
        alerts = self.alerts
        
        if risk_level:
            alerts = [a for a in alerts if a.get('risk_level') == risk_level]
        
        return alerts[-limit:]
    
    def _get_congestion_action(self, risk_level: str) -> str:
        """Get recommended action for congestion level"""
        actions = {
            'CRITICAL': 'Immediately reroute drivers to nearby stations',
            'HIGH': 'Suggest rerouting to reduce load',
            'MEDIUM': 'Monitor closely',
            'LOW': 'No action needed'
        }
        return actions.get(risk_level, 'Monitor')
    
    def _get_uptime_action(self, risk_level: str, soc: float) -> str:
        """Get recommended action for uptime issues"""
        if soc < 20:
            return 'CRITICAL: Charger offline - immediate maintenance required'
        elif soc < 40:
            return 'HIGH: Charger degraded - schedule maintenance within 2 hours'
        return 'Monitor'
    
    async def broadcast_alert(self, alert: Dict[str, Any]):
        """
        Broadcast alert to all connected WebSocket clients.
        
        Args:
            alert: Alert data to broadcast
        """
        disconnected = set()
        
        for connection in self.active_websocket_connections:
            try:
                await connection.send_json({
                    "type": "alert",
                    "data": alert,
                    "timestamp": datetime.utcnow().isoformat()
                })
            except Exception as e:
                logger.error(f"⚠️ Failed to send alert: {e}")
                disconnected.add(connection)
        
        # Clean up disconnected clients
        for connection in disconnected:
            self.active_websocket_connections.discard(connection)
    
    def register_websocket(self, websocket):
        """Register a WebSocket connection for alerts"""
        self.active_websocket_connections.add(websocket)
    
    def unregister_websocket(self, websocket):
        """Unregister a WebSocket connection"""
        self.active_websocket_connections.discard(websocket)
