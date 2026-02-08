"""
Alert Rules Engine
Deterministic, rule-based alerting system
Evaluates predictions against thresholds and triggers alerts
"""

from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

from ops_copilot.config import ALERT_THRESHOLDS
from ops_copilot.db.engine import db_engine
from ops_copilot.db.models import AlertSeverity
from ops_copilot.db.queries import AlertQueries, CongestionQueries, UptimeQueries
from ops_copilot.agents.congestion_agent import CongestionPredictionResult
from ops_copilot.agents.soc_uptime_agent import UptimePredictionResult
from ops_copilot.agents.inventory_agent import InventoryForecastResult

logger = logging.getLogger(__name__)


class AlertRule(Enum):
    """Alert rule types"""
    CONGESTION_HIGH = "CONGESTION_HIGH"
    CONGESTION_CRITICAL = "CONGESTION_CRITICAL"
    UPTIME_LOW = "UPTIME_LOW"
    UPTIME_CRITICAL = "UPTIME_CRITICAL"
    INVENTORY_IMBALANCE_HIGH = "INVENTORY_IMBALANCE_HIGH"
    INVENTORY_IMBALANCE_CRITICAL = "INVENTORY_IMBALANCE_CRITICAL"


@dataclass
class AlertRuleConfig:
    """Configuration for a single rule"""
    rule_type: AlertRule
    threshold: float
    severity: AlertSeverity
    message_template: str
    cooldown_seconds: int = ALERT_THRESHOLDS.ALERT_COOLDOWN_SECONDS


class AlertRuleEngine:
    """Deterministic rule-based alert system"""
    
    def __init__(self):
        self.rules = self._initialize_rules()
        self.escalation_state = {}  # Track consecutive violations
    
    def _initialize_rules(self) -> Dict[AlertRule, AlertRuleConfig]:
        """Initialize alert rules with thresholds and severities"""
        return {
            AlertRule.CONGESTION_HIGH: AlertRuleConfig(
                rule_type=AlertRule.CONGESTION_HIGH,
                threshold=ALERT_THRESHOLDS.HIGH_CONGESTION_THRESHOLD,
                severity=AlertSeverity.WARNING,
                message_template="Station {station_id}: High congestion predicted ({value:.0%})"
            ),
            AlertRule.CONGESTION_CRITICAL: AlertRuleConfig(
                rule_type=AlertRule.CONGESTION_CRITICAL,
                threshold=ALERT_THRESHOLDS.CRITICAL_CONGESTION_THRESHOLD,
                severity=AlertSeverity.CRITICAL,
                message_template="Station {station_id}: CRITICAL congestion predicted ({value:.0%})"
            ),
            AlertRule.UPTIME_LOW: AlertRuleConfig(
                rule_type=AlertRule.UPTIME_LOW,
                threshold=ALERT_THRESHOLDS.LOW_UPTIME_THRESHOLD,
                severity=AlertSeverity.WARNING,
                message_template="Device {device_id}: Low uptime forecast ({value:.0%})"
            ),
            AlertRule.UPTIME_CRITICAL: AlertRuleConfig(
                rule_type=AlertRule.UPTIME_CRITICAL,
                threshold=ALERT_THRESHOLDS.CRITICAL_UPTIME_THRESHOLD,
                severity=AlertSeverity.CRITICAL,
                message_template="Device {device_id}: CRITICAL uptime degradation ({value:.0%})"
            ),
            AlertRule.INVENTORY_IMBALANCE_HIGH: AlertRuleConfig(
                rule_type=AlertRule.INVENTORY_IMBALANCE_HIGH,
                threshold=ALERT_THRESHOLDS.HIGH_IMBALANCE_THRESHOLD,
                severity=AlertSeverity.WARNING,
                message_template="Station {station_id}: High inventory imbalance ({value:.0%})"
            ),
            AlertRule.INVENTORY_IMBALANCE_CRITICAL: AlertRuleConfig(
                rule_type=AlertRule.INVENTORY_IMBALANCE_CRITICAL,
                threshold=ALERT_THRESHOLDS.CRITICAL_IMBALANCE_THRESHOLD,
                severity=AlertSeverity.CRITICAL,
                message_template="Station {station_id}: CRITICAL inventory imbalance ({value:.0%})"
            ),
        }
    
    def _check_cooldown(self, session, station_id: str, alert_type: str) -> bool:
        """Check if alert type has cooldown active"""
        return AlertQueries.check_alert_cooldown(
            session=session,
            station_id=station_id,
            alert_type=alert_type,
            cooldown_seconds=self.rules[AlertRule.CONGESTION_HIGH].cooldown_seconds
        )
    
    def _should_escalate(self, session, station_id: str, alert_type: str) -> bool:
        """Check if alert should escalate (multiple consecutive violations)"""
        alerts = AlertQueries.get_alerts_by_type(session, alert_type, hours=1)
        recent_for_station = [a for a in alerts if a.station_id == station_id]
        
        return len(recent_for_station) >= ALERT_THRESHOLDS.ESCALATION_CHECK_COUNT
    
    def evaluate_congestion(self, session, prediction: CongestionPredictionResult) -> Optional[Tuple[AlertRule, AlertRuleConfig]]:
        """
        Evaluate congestion prediction against rules
        
        Returns: (AlertRule, config) if alert should trigger, else None
        """
        # Critical first
        critical_rule = AlertRule.CONGESTION_CRITICAL
        if prediction.predicted_congestion >= self.rules[critical_rule].threshold:
            if not self._check_cooldown(session, prediction.station_id, critical_rule.value):
                return (critical_rule, self.rules[critical_rule])
        
        # High
        high_rule = AlertRule.CONGESTION_HIGH
        if prediction.predicted_congestion >= self.rules[high_rule].threshold:
            if not self._check_cooldown(session, prediction.station_id, high_rule.value):
                return (high_rule, self.rules[high_rule])
        
        return None
    
    def evaluate_uptime(self, session, prediction: UptimePredictionResult) -> Optional[Tuple[AlertRule, AlertRuleConfig]]:
        """Evaluate uptime prediction against rules"""
        # Critical first
        critical_rule = AlertRule.UPTIME_CRITICAL
        if prediction.predicted_uptime <= self.rules[critical_rule].threshold:
            if not self._check_cooldown(session, prediction.device_id, critical_rule.value):
                return (critical_rule, self.rules[critical_rule])
        
        # High
        high_rule = AlertRule.UPTIME_LOW
        if prediction.predicted_uptime <= self.rules[high_rule].threshold:
            if not self._check_cooldown(session, prediction.device_id, high_rule.value):
                return (high_rule, self.rules[high_rule])
        
        return None
    
    def evaluate_inventory(self, session, forecast: InventoryForecastResult) -> Optional[Tuple[AlertRule, AlertRuleConfig]]:
        """Evaluate inventory forecast against rules"""
        # Critical first
        critical_rule = AlertRule.INVENTORY_IMBALANCE_CRITICAL
        if forecast.forecast_imbalance >= self.rules[critical_rule].threshold:
            if not self._check_cooldown(session, forecast.station_id, critical_rule.value):
                return (critical_rule, self.rules[critical_rule])
        
        # High
        high_rule = AlertRule.INVENTORY_IMBALANCE_HIGH
        if forecast.forecast_imbalance >= self.rules[high_rule].threshold:
            if not self._check_cooldown(session, forecast.station_id, high_rule.value):
                return (high_rule, self.rules[high_rule])
        
        return None
    
    def process_predictions(self, congestion: List[CongestionPredictionResult],
                          uptime: List[UptimePredictionResult],
                          inventory: List[InventoryForecastResult]) -> Dict[str, any]:
        """
        Process all predictions and generate alerts
        
        Returns:
            Dict with triggered alerts and statistics
        """
        alerts_triggered = []
        stats = {
            'congestion_checked': len(congestion),
            'uptime_checked': len(uptime),
            'inventory_checked': len(inventory),
            'alerts_created': 0,
            'cooldown_skipped': 0
        }
        
        try:
            with db_engine.session_generator() as session:
                # Evaluate congestion predictions
                for pred in congestion:
                    result = self.evaluate_congestion(session, pred)
                    if result:
                        alert_rule, config = result
                        message = config.message_template.format(
                            station_id=pred.station_id,
                            value=pred.predicted_congestion
                        )
                        
                        alert = AlertQueries.save_alert(
                            session=session,
                            station_id=pred.station_id,
                            alert_type=alert_rule.value,
                            severity=config.severity,
                            message=message,
                            metric_value=pred.predicted_congestion,
                            threshold=config.threshold
                        )
                        alerts_triggered.append(alert)
                        stats['alerts_created'] += 1
                        logger.info(f"Alert created: {alert_rule.value} for {pred.station_id}")
                
                # Evaluate uptime predictions
                for pred in uptime:
                    result = self.evaluate_uptime(session, pred)
                    if result:
                        alert_rule, config = result
                        message = config.message_template.format(
                            device_id=pred.device_id,
                            value=pred.predicted_uptime
                        )
                        
                        alert = AlertQueries.save_alert(
                            session=session,
                            station_id="unknown",  # Would need to lookup from device
                            alert_type=alert_rule.value,
                            severity=config.severity,
                            message=message,
                            metric_value=pred.predicted_uptime,
                            threshold=config.threshold
                        )
                        alerts_triggered.append(alert)
                        stats['alerts_created'] += 1
                        logger.info(f"Alert created: {alert_rule.value} for {pred.device_id}")
                
                # Evaluate inventory forecasts
                for forecast in inventory:
                    result = self.evaluate_inventory(session, forecast)
                    if result:
                        alert_rule, config = result
                        message = config.message_template.format(
                            station_id=forecast.station_id,
                            value=forecast.forecast_imbalance
                        )
                        
                        alert = AlertQueries.save_alert(
                            session=session,
                            station_id=forecast.station_id,
                            alert_type=alert_rule.value,
                            severity=config.severity,
                            message=message,
                            metric_value=forecast.forecast_imbalance,
                            threshold=config.threshold
                        )
                        alerts_triggered.append(alert)
                        stats['alerts_created'] += 1
                        logger.info(f"Alert created: {alert_rule.value} for {forecast.station_id}")
        
        except Exception as e:
            logger.error(f"Rule engine error: {e}", exc_info=True)
        
        return {
            'alerts': alerts_triggered,
            'stats': stats
        }
