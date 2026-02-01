"""
Dependency injection container.
Provides singleton instances of services, agents, and other dependencies.
"""
from functools import lru_cache
from typing import Generator
from sqlalchemy.orm import Session

from app.config import get_settings, Settings
from app.db.session import SessionLocal


# ============================================================================
# Configuration
# ============================================================================

def get_settings_dependency() -> Settings:
    """Get application settings"""
    return get_settings()


# ============================================================================
# Database
# ============================================================================

def get_db() -> Generator[Session, None, None]:
    """
    Get database session.
    Automatically closes session after request.
    
    Usage in routes:
        @router.get("/endpoint")
        def endpoint(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ============================================================================
# Services (Lazy Loading)
# ============================================================================

@lru_cache()
def get_prediction_service():
    """Get prediction service singleton"""
    from app.services.prediction_service import PredictionService
    return PredictionService()


@lru_cache()
def get_alert_service():
    """Get alert service singleton"""
    from app.services.alert_service import AlertService
    return AlertService()


@lru_cache()
def get_chat_service():
    """Get chat service singleton"""
    from app.services.chat_service import ChatService
    return ChatService()


@lru_cache()
def get_station_service():
    """Get station service singleton"""
    from app.services.station_service import StationService
    return StationService()


# ============================================================================
# ML Agents (Lazy Loading)
# ============================================================================

@lru_cache()
def get_congestion_agent():
    """Get congestion prediction agent singleton"""
    from ops_copilot.agents.lstm_agents import SimpleCongestionAgent
    return SimpleCongestionAgent()


@lru_cache()
def get_uptime_agent():
    """Get uptime prediction agent singleton"""
    from ops_copilot.agents.lstm_agents import SimpleUptimeAgent
    return SimpleUptimeAgent()


# ============================================================================
# External Services
# ============================================================================

@lru_cache()
def get_bedrock_client():
    """Get AWS Bedrock client for Claude"""
    import boto3
    from app.config import settings
    
    return boto3.client(
        service_name="bedrock-runtime",
        region_name=settings.aws_region
    )


@lru_cache()
def get_supabase_adapter():
    """Get Supabase adapter"""
    from ops_copilot.db.supabase_adapter import get_supabase_adapter
    return get_supabase_adapter()
