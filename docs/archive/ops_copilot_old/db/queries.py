"""
Database query helpers for common operations
CRUD operations for predictions, alerts, recommendations
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_, or_

from ops_copilot.db.models import (
    Station, Charger, CongestionPrediction, UptimePrediction,
    InventoryForecast, Alert, AlertSeverity, Recommendation, ExecutionLog
)


class StationQueries:
    """Queries for station operations"""
    
    @staticmethod
    def get_all_active_stations(session: Session) -> List[Station]:
        """Get all active stations"""
        return session.query(Station).all()
    
    @staticmethod
    def get_station(session: Session, station_id: str) -> Optional[Station]:
        """Get station by ID"""
        return session.query(Station).filter(Station.station_id == station_id).first()
    
    @staticmethod
    def get_stations_for_location(session: Session, location: str) -> List[Station]:
        """Get all stations in a location"""
        return session.query(Station).filter(Station.location == location).all()
    
    @staticmethod
    def get_nearby_stations(session: Session, lat: float, lon: float, radius_km: float = 5.0) -> List[Station]:
        """Get stations within radius (simplified distance calculation)"""
        # In production, use PostGIS for true geographic queries
        stations = session.query(Station).all()
        nearby = []
        
        for station in stations:
            # Haversine-like approximation (simplified)
            lat_diff = abs(station.latitude - lat)
            lon_diff = abs(station.longitude - lon)
            distance = ((lat_diff ** 2) + (lon_diff ** 2)) ** 0.5
            
            if distance <= radius_km / 111:  # Rough conversion
                nearby.append(station)
        
        return nearby


class CongestionQueries:
    """Queries for congestion predictions"""
    
    @staticmethod
    def get_latest_prediction(session: Session, station_id: str) -> Optional[CongestionPrediction]:
        """Get latest congestion prediction for a station"""
        return session.query(CongestionPrediction) \
            .filter(CongestionPrediction.station_id == station_id) \
            .order_by(desc(CongestionPrediction.prediction_timestamp)) \
            .first()
    
    @staticmethod
    def get_predictions_since(session: Session, station_id: str, hours: int = 24) -> List[CongestionPrediction]:
        """Get predictions for past N hours"""
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        return session.query(CongestionPrediction) \
            .filter(
                and_(
                    CongestionPrediction.station_id == station_id,
                    CongestionPrediction.prediction_timestamp >= cutoff
                )
            ) \
            .order_by(desc(CongestionPrediction.prediction_timestamp)) \
            .all()
    
    @staticmethod
    def get_high_risk_predictions(session: Session) -> List[CongestionPrediction]:
        """Get all HIGH/CRITICAL congestion predictions"""
        return session.query(CongestionPrediction) \
            .filter(CongestionPrediction.risk_level.in_(["HIGH", "CRITICAL"])) \
            .order_by(desc(CongestionPrediction.created_at)) \
            .all()
    
    @staticmethod
    def save_prediction(session: Session, station_id: str, predicted_congestion: float,
                       confidence: float, risk_level: str, prediction_timestamp: datetime) -> CongestionPrediction:
        """Save a new congestion prediction"""
        prediction = CongestionPrediction(
            station_id=station_id,
            predicted_congestion=predicted_congestion,
            confidence=confidence,
            risk_level=risk_level,
            prediction_timestamp=prediction_timestamp
        )
        session.add(prediction)
        session.commit()
        return prediction


class UptimeQueries:
    """Queries for charger uptime predictions"""
    
    @staticmethod
    def get_latest_prediction(session: Session, device_id: str) -> Optional[UptimePrediction]:
        """Get latest uptime prediction for a device"""
        return session.query(UptimePrediction) \
            .filter(UptimePrediction.device_id == device_id) \
            .order_by(desc(UptimePrediction.prediction_timestamp)) \
            .first()
    
    @staticmethod
    def get_low_uptime_devices(session: Session, threshold: float = 0.7) -> List[UptimePrediction]:
        """Get devices with uptime below threshold"""
        return session.query(UptimePrediction) \
            .filter(UptimePrediction.predicted_uptime < threshold) \
            .order_by(UptimePrediction.predicted_uptime) \
            .all()
    
    @staticmethod
    def save_prediction(session: Session, device_id: str, predicted_uptime: float,
                       predicted_soc: float, confidence: float, risk_level: str,
                       prediction_timestamp: datetime) -> UptimePrediction:
        """Save a new uptime prediction"""
        prediction = UptimePrediction(
            device_id=device_id,
            predicted_uptime=predicted_uptime,
            predicted_soc=predicted_soc,
            confidence=confidence,
            risk_level=risk_level,
            prediction_timestamp=prediction_timestamp
        )
        session.add(prediction)
        session.commit()
        return prediction


class AlertQueries:
    """Queries for alerts"""
    
    @staticmethod
    def get_active_alerts(session: Session, station_id: Optional[str] = None) -> List[Alert]:
        """Get unacknowledged alerts"""
        query = session.query(Alert).filter(Alert.is_acknowledged == False)
        if station_id:
            query = query.filter(Alert.station_id == station_id)
        return query.order_by(desc(Alert.created_at)).all()
    
    @staticmethod
    def get_critical_alerts(session: Session) -> List[Alert]:
        """Get all CRITICAL alerts"""
        return session.query(Alert) \
            .filter(Alert.severity == AlertSeverity.CRITICAL) \
            .order_by(desc(Alert.created_at)) \
            .all()
    
    @staticmethod
    def get_alerts_by_type(session: Session, alert_type: str, hours: int = 24) -> List[Alert]:
        """Get alerts of a specific type in past N hours"""
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        return session.query(Alert) \
            .filter(
                and_(
                    Alert.alert_type == alert_type,
                    Alert.created_at >= cutoff
                )
            ) \
            .order_by(desc(Alert.created_at)) \
            .all()
    
    @staticmethod
    def check_alert_cooldown(session: Session, station_id: str, alert_type: str,
                            cooldown_seconds: int = 300) -> bool:
        """Check if alert type was raised recently (within cooldown)"""
        cutoff = datetime.utcnow() - timedelta(seconds=cooldown_seconds)
        recent_alert = session.query(Alert) \
            .filter(
                and_(
                    Alert.station_id == station_id,
                    Alert.alert_type == alert_type,
                    Alert.created_at >= cutoff
                )
            ) \
            .first()
        return recent_alert is not None
    
    @staticmethod
    def save_alert(session: Session, station_id: str, alert_type: str,
                   severity: AlertSeverity, message: str, metric_value: float,
                   threshold: float) -> Alert:
        """Save a new alert"""
        alert = Alert(
            station_id=station_id,
            alert_type=alert_type,
            severity=severity,
            message=message,
            metric_value=metric_value,
            threshold=threshold
        )
        session.add(alert)
        session.commit()
        return alert
    
    @staticmethod
    def acknowledge_alert(session: Session, alert_id: str, acknowledged_by: str) -> Optional[Alert]:
        """Mark alert as acknowledged"""
        alert = session.query(Alert).filter(Alert.id == alert_id).first()
        if alert:
            alert.is_acknowledged = True
            alert.acknowledged_at = datetime.utcnow()
            alert.acknowledged_by = acknowledged_by
            session.commit()
        return alert


class RecommendationQueries:
    """Queries for recommendations"""
    
    @staticmethod
    def get_active_recommendations(session: Session, station_id: Optional[str] = None) -> List[Recommendation]:
        """Get unimplemented recommendations"""
        cutoff = datetime.utcnow()
        query = session.query(Recommendation).filter(
            and_(
                Recommendation.is_implemented == False,
                or_(
                    Recommendation.expires_at.is_(None),
                    Recommendation.expires_at > cutoff
                )
            )
        )
        if station_id:
            query = query.filter(Recommendation.station_id == station_id)
        return query.order_by(desc(Recommendation.created_at)).all()
    
    @staticmethod
    def get_critical_recommendations(session: Session) -> List[Recommendation]:
        """Get all CRITICAL priority recommendations"""
        return session.query(Recommendation) \
            .filter(
                and_(
                    Recommendation.priority == "CRITICAL",
                    Recommendation.is_implemented == False
                )
            ) \
            .order_by(desc(Recommendation.created_at)) \
            .all()
    
    @staticmethod
    def save_recommendation(session: Session, station_id: str, rec_type: str,
                           action: str, rationale: str, expected_impact: str,
                           confidence: float, priority: str, expires_at: Optional[datetime] = None) -> Recommendation:
        """Save a new recommendation"""
        recommendation = Recommendation(
            station_id=station_id,
            recommendation_type=rec_type,
            action=action,
            rationale=rationale,
            expected_impact=expected_impact,
            confidence=confidence,
            priority=priority,
            expires_at=expires_at
        )
        session.add(recommendation)
        session.commit()
        return recommendation
    
    @staticmethod
    def mark_implemented(session: Session, recommendation_id: str) -> Optional[Recommendation]:
        """Mark recommendation as implemented"""
        rec = session.query(Recommendation).filter(Recommendation.id == recommendation_id).first()
        if rec:
            rec.is_implemented = True
            rec.implemented_at = datetime.utcnow()
            session.commit()
        return rec


class ExecutionLogQueries:
    """Queries for execution logs"""
    
    @staticmethod
    def save_execution(session: Session, task_name: str, status: str, message: Optional[str] = None,
                      input_data: Optional[str] = None, output_data: Optional[str] = None,
                      duration_ms: Optional[int] = None, started_at: Optional[datetime] = None,
                      completed_at: Optional[datetime] = None) -> ExecutionLog:
        """Save execution log entry"""
        if started_at is None:
            started_at = datetime.utcnow()
        if completed_at is None:
            completed_at = datetime.utcnow()
        
        log = ExecutionLog(
            task_name=task_name,
            status=status,
            message=message,
            input_data=input_data,
            output_data=output_data,
            duration_ms=duration_ms,
            started_at=started_at,
            completed_at=completed_at
        )
        session.add(log)
        session.commit()
        return log
    
    @staticmethod
    def get_execution_history(session: Session, task_name: str, hours: int = 24) -> List[ExecutionLog]:
        """Get execution history for a task"""
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        return session.query(ExecutionLog) \
            .filter(
                and_(
                    ExecutionLog.task_name == task_name,
                    ExecutionLog.created_at >= cutoff
                )
            ) \
            .order_by(desc(ExecutionLog.created_at)) \
            .all()
