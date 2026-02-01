"""
Centralized configuration management using Pydantic Settings.
All environment variables and configuration are defined here.
"""
import os
from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Database Configuration
    database_url: str

    
    # AWS Bedrock Configuration
    aws_region: str = "us-west-2"
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    bedrock_model_id: str = "anthropic.claude-3-sonnet-20240229-v1:0"
    
    # ML Model Paths
    congestion_model_path: str = "models/best_model.pt"
    soc_model_path: str = "models/best_soc_model.pt"
    
    # Alert Thresholds
    high_congestion_threshold: float = 0.75
    critical_congestion_threshold: float = 0.95
    low_uptime_threshold: float = 0.70
    critical_uptime_threshold: float = 0.50
    high_imbalance_threshold: float = 0.60
    critical_imbalance_threshold: float = 0.85
    alert_cooldown_seconds: int = 300  # 5 minutes
    
    # Server Configuration
    port: int = 8000
    host: str = "0.0.0.0"
    log_level: str = "INFO"
    environment: str = "development"
    
    # Scheduler Configuration
    prediction_interval_minutes: int = 10
    inventory_rebalance_cron: str = "0 2 * * *"  # 2 AM daily
    
    # CORS Configuration (comma-separated string, e.g., "http://localhost:3000,https://app.com" or "*")
    cors_origins: str = "*"
    
    @property
    def cors_origins_list(self) -> list[str]:
        """Convert CORS origins string to list"""
        if self.cors_origins == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment"""
        return self.environment.lower() == "production"
    
    @property
    def model_dir(self) -> str:
        """Get the models directory path"""
        return os.path.dirname(self.congestion_model_path)


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.
    This ensures we only load environment variables once.
    """
    return Settings()


# Convenience export
settings = get_settings()
