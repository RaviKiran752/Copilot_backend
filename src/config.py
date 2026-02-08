"""
Configuration management for the Operations Copilot backend.
Uses pydantic-settings for type-safe environment variable loading.
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # ============================================================================
    # DATABASE CONFIGURATION
    # ============================================================================
    supabase_url: str = Field(
        default="",
        description="Supabase project URL"
    )
    supabase_key: str = Field(
        default="",
        description="Supabase API key"
    )
    database_url: Optional[str] = Field(
        default=None,
        description="PostgreSQL connection string"
    )

    # ============================================================================
    # AWS CONFIGURATION
    # ============================================================================
    aws_region: str = Field(
        default="us-west-2",
        description="AWS region for Bedrock"
    )
    aws_access_key_id: Optional[str] = Field(
        default=None,
        description="AWS access key ID"
    )
    aws_secret_access_key: Optional[str] = Field(
        default=None,
        description="AWS secret access key"
    )
    aws_session_token: Optional[str] = Field(
        default=None,
        description="AWS session token (for temporary credentials)"
    )
    bedrock_model_id: str = Field(
        default="anthropic.claude-3-sonnet-20240229-v1:0",
        description="AWS Bedrock model ID for Claude"
    )
    bedrock_api_key: Optional[str] = Field(
        default=None,
        description="Bedrock API key (if applicable)"
    )

    # ============================================================================
    # APPLICATION CONFIGURATION
    # ============================================================================
    app_host: str = Field(
        default="0.0.0.0",
        description="Host to bind the application to"
    )
    app_port: int = Field(
        default=8000,
        description="Port to run the application on"
    )
    debug: bool = Field(
        default=False,
        description="Enable debug mode"
    )
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)"
    )

    # ============================================================================
    # ML MODEL CONFIGURATION
    # ============================================================================
    congestion_model_path: str = Field(
        default="best_model.pt",
        description="Path to congestion prediction LSTM model"
    )
    soc_model_path: str = Field(
        default="best_soc_model.pt",
        description="Path to SOC/uptime prediction LSTM model"
    )

    # ============================================================================
    # SCHEDULER CONFIGURATION
    # ============================================================================
    prediction_interval_minutes: int = Field(
        default=10,
        description="Interval in minutes for running predictions"
    )
    enable_scheduler: bool = Field(
        default=True,
        description="Enable background scheduler for predictions"
    )

    # ============================================================================
    # ALERT CONFIGURATION
    # ============================================================================
    alert_cooldown_minutes: int = Field(
        default=5,
        description="Cooldown period for duplicate alerts"
    )
    high_congestion_threshold: float = Field(
        default=0.75,
        description="Threshold for high congestion alerts (0-1)"
    )
    critical_congestion_threshold: float = Field(
        default=0.95,
        description="Threshold for critical congestion alerts (0-1)"
    )
    low_uptime_threshold: float = Field(
        default=0.70,
        description="Threshold for low uptime alerts (0-1)"
    )
    critical_uptime_threshold: float = Field(
        default=0.50,
        description="Threshold for critical uptime alerts (0-1)"
    )

    # ============================================================================
    # EMAIL CONFIGURATION (for alerts)
    # ============================================================================
    smtp_server: Optional[str] = Field(
        default=None,
        description="SMTP server for email alerts"
    )
    smtp_port: int = Field(
        default=587,
        description="SMTP port"
    )
    smtp_user: Optional[str] = Field(
        default=None,
        description="SMTP username"
    )
    smtp_password: Optional[str] = Field(
        default=None,
        description="SMTP password"
    )

    # ============================================================================
    # CORS CONFIGURATION
    # ============================================================================
    cors_origins: list[str] = Field(
        default=["*"],
        description="Allowed CORS origins"
    )

    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields in .env

    def get_database_url(self) -> str:
        """Get the database URL, preferring DATABASE_URL over Supabase URL."""
        if self.database_url:
            return self.database_url
        if self.supabase_url:
            # Extract database URL from Supabase (if needed)
            return self.supabase_url
        raise ValueError("No database URL configured")


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get the global settings instance."""
    return settings
