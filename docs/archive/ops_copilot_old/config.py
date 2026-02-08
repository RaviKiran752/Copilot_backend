"""
Configuration for Agentic AI Operations Copilot
"""

import os
from dataclasses import dataclass
from typing import Optional

# ============================================================================
# DATABASE CONFIGURATION
# ============================================================================
# Supabase PostgreSQL connection URL
# Format: postgresql://user:password@host:port/database
# Set via DATABASE_URL env var or fallback to localhost

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:password@localhost:5432/postgres"
)

# ============================================================================
# AWS / BEDROCK CONFIGURATION
# ============================================================================

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
AWS_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")

# Bedrock Claude model ID
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-sonnet-20240229-v1:0")

# ============================================================================
# MODEL PATHS (Local PyTorch models)
# ============================================================================

MODEL_DIR = os.getenv("MODEL_DIR", "models/")
CONGESTION_MODEL_PATH = os.path.join(MODEL_DIR, "best_model.pt")
SOC_UPTIME_MODEL_PATH = os.path.join(MODEL_DIR, "best_soc_model.pt")

# ============================================================================
# ALERT THRESHOLDS & RULES
# ============================================================================

@dataclass
class AlertThresholds:
    """Alert thresholds for operational metrics"""
    
    # Congestion thresholds
    HIGH_CONGESTION_THRESHOLD: float = 0.75
    CRITICAL_CONGESTION_THRESHOLD: float = 0.95
    
    # SOC / Uptime thresholds
    LOW_UPTIME_THRESHOLD: float = 0.70
    CRITICAL_UPTIME_THRESHOLD: float = 0.50
    
    # Inventory imbalance
    HIGH_IMBALANCE_THRESHOLD: float = 0.60
    CRITICAL_IMBALANCE_THRESHOLD: float = 0.85
    
    # Cooldown (seconds) to avoid alert fatigue
    ALERT_COOLDOWN_SECONDS: int = 300  # 5 minutes
    
    # Escalation: trigger escalation if metric stays high for this many checks
    ESCALATION_CHECK_COUNT: int = 3

ALERT_THRESHOLDS = AlertThresholds()

# ============================================================================
# SCHEDULER CONFIGURATION
# ============================================================================

# Cron expressions for scheduled tasks
INVENTORY_REBALANCE_CRON = os.getenv("INVENTORY_CRON", "0 2 * * *")  # 2 AM daily

# Check frequency for agent predictions (in seconds)
AGENT_CHECK_INTERVAL = int(os.getenv("AGENT_CHECK_INTERVAL", 300))  # 5 minutes

# ============================================================================
# LOGGING & DEBUG
# ============================================================================

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
DEBUG_MODE = os.getenv("DEBUG_MODE", "False").lower() == "true"

# ============================================================================
# FEATURE ENGINEERING CONSTANTS
# ============================================================================

SEQ_LEN_CONGESTION = 5  # Sequence length for congestion prediction
SEQ_LEN_SOC = 1         # Sequence length for SOC uptime (sparse data)

# Features used by congestion model
CONGESTION_FEATURES = [
    'avg_soc', 'swap_rate', 'vehicle_count', 'available_inventory',
    'hour_sin', 'hour_cos', 'dow_sin', 'dow_cos', 'is_weekend'
]

# Features used by SOC model
SOC_FEATURES = [
    'soc_norm', 'delta_t', 'is_charging', 'hour_sin', 'hour_cos'
]

# ============================================================================
# RECOMMENDATION THRESHOLDS
# ============================================================================

REROUTE_RECOMMENDATION_THRESHOLD = 0.80  # Recommend rerouting when congestion > 80%
ESCALATION_RECOMMENDATION_THRESHOLD = 0.50  # Escalate when uptime < 50%
REBALANCE_RECOMMENDATION_THRESHOLD = 0.65  # Recommend inventory rebalancing > 65% imbalance
