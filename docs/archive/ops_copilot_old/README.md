# Agentic AI Operations Copilot

**An intelligent operations system for battery swap stations** that predicts operational risks, recommends proactive actions, and explains decisions using AI.

---

## 📊 Problem Statement

Battery swap station operations suffer from:
- **Unpredictable congestion** → long driver wait times
- **Hidden uptime degradation** → avoidable outages
- **Delayed inventory actions** → inefficient rerouting
- **Reactive dashboards** → decisions made after problems occur

Most systems show **what already happened**. This system recommends **what to do next**.

---

## 🎯 Solution: What We Built

An **Agentic AI Operations Copilot** that:

1. **Predicts** operational risks using ML models
2. **Detects** actionable issues using rule-based alerts
3. **Recommends** specific operator actions
4. **Explains** decisions using Claude LLM
5. **Logs** everything for auditability

### Key Features

✅ **ML Agents** predict:
- Station congestion (LSTM model)
- Charger uptime/SOC (LSTM model)
- Inventory imbalance (forecasting)

✅ **Rule-Based Alerts** evaluate predictions against thresholds

✅ **Claude Integration** explains *why* each recommendation matters

✅ **AWS Aurora/RDS** stores all predictions and decisions

✅ **Scheduled Tasks** trigger inventory rebalancing daily

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                  OPERATIONAL DATA (Aurora/RDS)               │
│  Stations | Chargers | Historical Swaps | Inventory         │
└─────────────────────────────────────────────────────────────┘
                            ▲
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
   ┌─────────────┐  ┌──────────────┐  ┌────────────────┐
   │ Congestion  │  │ SOC/Uptime   │  │ Inventory      │
   │ Agent       │  │ Agent        │  │ Agent          │
   │ (LSTM)      │  │ (LSTM)       │  │ (Forecasting)  │
   └─────────────┘  └──────────────┘  └────────────────┘
        │                   │                   │
        └───────────────────┼───────────────────┘
                            ▼
        ┌──────────────────────────────────────┐
        │  ALERT RULE ENGINE                   │
        │  (Deterministic rule evaluation)     │
        └──────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
   ┌─────────────┐  ┌──────────────┐  ┌────────────────┐
   │ Alerts      │  │ Claude       │  │ Recommendations│
   │ (Database)  │  │ (Bedrock)    │  │ (Database)     │
   └─────────────┘  └──────────────┘  └────────────────┘
        │                   │                   │
        └───────────────────┼───────────────────┘
                            ▼
        ┌──────────────────────────────────────┐
        │  OPS DASHBOARD / API                 │
        │  (Alerts, Recommendations, Insights) │
        └──────────────────────────────────────┘
```

---

## 📁 Project Structure

```
ops_copilot/
├── db/                          # Database layer
│   ├── engine.py               # SQLAlchemy engine & connection management
│   ├── models.py               # ORM models (Station, Alert, Recommendation, etc.)
│   └── queries.py              # CRUD operations (CongestionQueries, AlertQueries, etc.)
│
├── agents/                      # ML prediction agents
│   ├── congestion_agent.py     # Predicts station congestion (LSTM)
│   ├── soc_uptime_agent.py     # Predicts charger uptime/SOC (LSTM)
│   └── inventory_agent.py      # Forecasts inventory imbalance
│
├── alerts/                      # Alert system
│   ├── alert_rules.py          # Deterministic rule engine
│   └── alert_manager.py        # Alert lifecycle management
│
├── reasoning/                   # LLM integration
│   └── bedrock_claude.py       # AWS Bedrock Claude for explanations
│
├── scheduler/                   # Scheduled tasks
│   └── inventory_cron.py       # Daily inventory rebalancing
│
├── config.py                   # Configuration (thresholds, model paths, AWS settings)
├── main.py                     # Main orchestrator
└── __init__.py
```

---

## 🚀 Getting Started

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
export DB_HOST=your-aurora-host
export DB_USER=postgres
export DB_PASSWORD=your-password
export DB_NAME=ops_copilot
export AWS_REGION=us-east-1
export BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0
```

### Database Setup

```python
from ops_copilot.db.engine import db_engine
from ops_copilot.db.models import Base

# Create all tables
engine = db_engine.get_engine()
Base.metadata.create_all(engine)
```

### Running the System

```python
from ops_copilot.main import run_full_cycle

# Prepare your data
station_data = {
    'station_001': np.array(...),  # (seq_len, num_features)
    'station_002': np.array(...),
}

device_data = {
    'charger_001': np.array(...),
    'charger_002': np.array(...),
}

# Run full prediction cycle
results = run_full_cycle(station_data, device_data)

# Results contain predictions, alerts, and recommendations
print(results['alerts'])
print(results['recommendations'])
```

---

## 📊 Agent Predictions

### 1. **Congestion Agent** (LSTM)
Predicts station congestion 1 hour in advance.

**Input:** Time series (5-step LSTM sequence)
- `avg_soc`, `swap_rate`, `vehicle_count`, `available_inventory`
- Temporal features: `hour_sin`, `hour_cos`, `dow_sin`, `dow_cos`, `is_weekend`

**Output:**
- `predicted_congestion`: 0.0–1.0
- `risk_level`: LOW | MEDIUM | HIGH | CRITICAL
- `confidence`: 0.0–1.0

**Example:**
```
Station 001: 85% congestion (CRITICAL) | confidence 92%
→ Alert: Reroute drivers to nearby stations
```

### 2. **SOC/Uptime Agent** (LSTM)
Predicts effective charger availability based on State of Charge.

**Input:** Single timestep (sparse device data)
- `soc_norm`, `delta_t`, `is_charging`, `hour_sin`, `hour_cos`

**Output:**
- `predicted_soc`: 0.0–1.0 (battery charge level)
- `predicted_uptime`: Derived from SOC (0.0–1.0)
- `risk_level`: LOW | MEDIUM | HIGH | CRITICAL

**SOC → Uptime Mapping:**
| SOC | Uptime | Risk |
|-----|--------|------|
| ≥80% | 95% | LOW |
| 60–80% | 75% | MEDIUM |
| 40–60% | 50% | HIGH |
| <40% | 20% | CRITICAL |

**Example:**
```
Device 001: SOC 35% → Uptime 20% (CRITICAL)
→ Alert: Escalate to maintenance
```

### 3. **Inventory Agent** (Forecasting)
Forecasts inventory imbalance for next 6 hours.

**Input:**
- Current available inventory
- Station capacity
- Historical swap counts (demand)

**Output:**
- `forecast_imbalance`: 0.0–1.0 (0=perfect balance, 1=critically low)
- `available_inventory`: Projected count
- `needed_inventory`: Target for optimal ops

**Example:**
```
Station 001: Imbalance 72% (HIGH)
→ Recommendation: Transfer 5 units from nearby stations
```

---

## 🔔 Alert Rules

**Deterministic rule engine** with NO magic—all thresholds are explicit:

```python
# From config.py
ALERT_THRESHOLDS = {
    'HIGH_CONGESTION': 0.75,           # 75%
    'CRITICAL_CONGESTION': 0.95,       # 95%
    'LOW_UPTIME': 0.70,                # 70%
    'CRITICAL_UPTIME': 0.50,           # 50%
    'HIGH_IMBALANCE': 0.60,            # 60%
    'CRITICAL_IMBALANCE': 0.85,        # 85%
    'ALERT_COOLDOWN': 300,             # 5 minutes
}
```

**Alert Types:**
| Alert | Trigger | Severity | Action |
|-------|---------|----------|--------|
| CONGESTION_CRITICAL | Congestion ≥95% | CRITICAL | Immediate rerouting |
| CONGESTION_HIGH | Congestion ≥75% | WARNING | Monitor/prepare reroute |
| UPTIME_CRITICAL | Uptime <50% | CRITICAL | Escalate to maintenance |
| UPTIME_LOW | Uptime <70% | WARNING | Schedule inspection |
| INVENTORY_IMBALANCE_CRITICAL | Imbalance ≥85% | CRITICAL | Emergency transfer |
| INVENTORY_IMBALANCE_HIGH | Imbalance ≥60% | WARNING | Schedule rebalancing |

**Cooldown & Escalation:**
- **Cooldown:** Prevent duplicate alerts within 5 minutes
- **Escalation:** After 3 consecutive violations → escalate severity

---

## 🤖 Claude Integration (Bedrock)

Claude is used **only for explainability**, not decision-making:

### 1. Explain Congestion Alerts
```python
bedrock.explain_congestion_alert(
    station_id='station_001',
    predicted_congestion=0.85,
    confidence=0.92
)
# Returns:
{
    'reasoning': '85% congestion means drivers will wait 15-20 minutes',
    'impact': 'Customer satisfaction drops, potential missed swaps',
    'recommendation': 'Reroute 30% of incoming drivers to Station 003'
}
```

### 2. Explain Uptime Alerts
```python
bedrock.explain_uptime_alert(
    device_id='charger_001',
    predicted_uptime=0.35,
    predicted_soc=0.35,
    confidence=0.88
)
# Returns:
{
    'reasoning': 'Device SOC trending down; battery degradation suspected',
    'risk_level': 'HIGH',
    'recommended_action': 'Schedule immediate maintenance inspection'
}
```

### 3. Inventory Rebalancing Rationale
```python
bedrock.explain_inventory_recommendation(
    station_id='station_001',
    forecast_imbalance=0.72,
    available=2,
    needed=6
)
# Returns:
{
    'rationale': 'Only 2 batteries left; forecast 8 swaps in 6 hours',
    'expected_benefit': 'Restore to 60% utilization, prevent outages',
    'priority': 'HIGH'
}
```

### 4. Generate Ops Report
```python
bedrock.generate_ops_report({
    'active_alerts': 3,
    'critical_alerts': 1,
    'high_congestion_stations': 2,
    'low_uptime_devices': 1,
    'inventory_issues': 1
})
# Returns: Human-readable summary with top 2 actions
```

---

## 📅 Scheduled Tasks

### Inventory Rebalancing (Daily)
**Cron:** `0 2 * * *` (2 AM UTC)

```python
from ops_copilot.scheduler.inventory_cron import run_inventory_rebalancing

result = run_inventory_rebalancing()
# Returns:
{
    'status': 'success',
    'stations_checked': 50,
    'forecasts': 50,
    'recommendations': 12
}
```

**Process:**
1. Run inventory agent for all stations
2. For stations with imbalance ≥65%:
   - Get Claude explanation
   - Find nearby stations with surplus
   - Create `REBALANCE` recommendation
3. Store in database (expires after 24 hours)

---

## 🗄️ Database Schema

### Key Tables

**Stations**
```
station_id (PK) | location | capacity | latitude | longitude
```

**Chargers**
```
device_id (PK) | station_id | device_type | is_active
```

**CongestionPredictions**
```
id (PK) | station_id (FK) | predicted_congestion | risk_level | 
confidence | prediction_timestamp | created_at
```

**UptimePredictions**
```
id (PK) | device_id (FK) | predicted_uptime | predicted_soc | 
risk_level | confidence | prediction_timestamp | created_at
```

**InventoryForecasts**
```
id (PK) | station_id (FK) | forecast_imbalance | available_inventory | 
needed_inventory | confidence | forecast_timestamp | created_at
```

**Alerts**
```
id (PK) | station_id (FK) | alert_type | severity | message | 
metric_value | threshold | is_acknowledged | created_at | resolved_at
```

**Recommendations**
```
id (PK) | station_id (FK) | recommendation_type | action | rationale | 
expected_impact | confidence | priority | is_implemented | expires_at
```

**ExecutionLogs**
```
id (PK) | task_name | status | message | input_data | output_data | 
duration_ms | started_at | completed_at
```

---

## 🔄 Full Prediction Cycle

```python
from ops_copilot.main import run_full_cycle

results = run_full_cycle(
    station_data={
        'station_001': np.array(...),  # (5, 9) for LSTM
        'station_002': np.array(...),
    },
    device_data={
        'charger_001': np.array(...),  # (1, 5) for sparse data
        'charger_002': np.array(...),
    }
)

# Step-by-step:
# 1. CongestionAgent.run() → 50 predictions
# 2. SOCUptimeAgent.run() → 200 predictions
# 3. InventoryAgent.run() → 50 forecasts
# 4. AlertRuleEngine.process() → 15 alerts created
# 5. _generate_recommendations() → 12 recommendations
# 6. BedrockClaude.generate_ops_report() → Summary

print(results)
# {
#   'timestamp': '2024-02-01T12:30:45Z',
#   'cycle_status': 'success',
#   'predictions': {
#     'congestion': {'count': 50, 'results': [...]},
#     'uptime': {'count': 200, 'results': [...]},
#     'inventory': {'count': 50, 'results': [...]}
#   },
#   'alerts': {
#     'created': 15,
#     'active': 42,
#     'critical': 3,
#     'by_type': {...}
#   },
#   'recommendations': {
#     'count': 12,
#     'by_type': {'REROUTE': 6, 'ESCALATE': 4, 'REBALANCE': 2}
#   },
#   'report': {
#     'summary': 'Current ops status...',
#     'generated_at': '2024-02-01T12:30:47Z'
#   },
#   'cycle_duration_seconds': 3.2
# }
```

---

## 🛠️ API Integration (FastAPI Example)

```python
from fastapi import FastAPI
from ops_copilot.main import orchestrator, health_check

app = FastAPI()

@app.get("/health")
def get_health():
    return health_check()

@app.get("/alerts")
def get_alerts():
    return orchestrator.alert_manager.get_alert_summary()

@app.get("/recommendations")
def get_recommendations():
    from ops_copilot.db.engine import db_engine
    from ops_copilot.db.queries import RecommendationQueries
    with db_engine.session_generator() as session:
        return RecommendationQueries.get_active_recommendations(session)

@app.post("/run-cycle")
def run_cycle(station_data: dict, device_data: dict):
    return orchestrator.run_full_prediction_cycle(station_data, device_data)

@app.post("/acknowledge-alert/{alert_id}")
def acknowledge_alert(alert_id: str, acknowledged_by: str):
    return orchestrator.alert_manager.acknowledge_alert(alert_id, acknowledged_by)
```

---

## ⚙️ Configuration

All settings in `config.py`:

```python
# Database
DATABASE_URL = "postgresql://user:pass@host:5432/ops_copilot"

# AWS Bedrock
AWS_REGION = "us-east-1"
BEDROCK_MODEL_ID = "anthropic.claude-3-sonnet-20240229-v1:0"

# Model paths
CONGESTION_MODEL_PATH = "models/best_model.pt"
SOC_UPTIME_MODEL_PATH = "models/best_soc_model.pt"

# Alert thresholds
ALERT_THRESHOLDS = {
    'HIGH_CONGESTION_THRESHOLD': 0.75,
    'CRITICAL_CONGESTION_THRESHOLD': 0.95,
    # ... more thresholds
}

# Scheduler
INVENTORY_REBALANCE_CRON = "0 2 * * *"  # 2 AM daily
AGENT_CHECK_INTERVAL = 300  # 5 minutes
```

---

## 📈 Monitoring & Logs

All executions logged to `ExecutionLogs` table:

```python
from ops_copilot.db.queries import ExecutionLogQueries

# Get execution history
logs = ExecutionLogQueries.get_execution_history(
    session=session,
    task_name="full_prediction_cycle",
    hours=24
)

# Example log entry:
{
    'id': 'uuid-xxx',
    'task_name': 'full_prediction_cycle',
    'status': 'SUCCESS',
    'duration_ms': 3200,
    'created_at': '2024-02-01T12:30:45Z',
    'output_data': {...}  # Full cycle results as JSON
}
```

---

## 🔐 Security Notes

- **Database:** Use Aurora IAM auth in production
- **AWS Credentials:** Use IAM roles, not hardcoded keys
- **Model Files:** Store in S3 with restricted access
- **API:** Add authentication (OAuth2/JWT)
- **Logging:** Redact sensitive data (station locations for privacy)

---

## 🧪 Testing

```bash
# Run tests
pytest tests/ -v --cov=ops_copilot

# Check code quality
black ops_copilot/
flake8 ops_copilot/
```

---

## 📝 License

Proprietary. Internal use only.

---

## 🤝 Support

For issues or questions:
1. Check logs in `ExecutionLogs` table
2. Run `health_check()` to verify system components
3. Verify database connectivity and Bedrock access
4. Review config thresholds if too many false positives

---

## 🎯 Future Enhancements

- [ ] Multi-step LSTM for longer-horizon predictions
- [ ] Anomaly detection for unexpected patterns
- [ ] Real-time streaming predictions (Kafka)
- [ ] Driver preference modeling for rerouting
- [ ] A/B testing framework for recommendations
- [ ] Mobile app for ops team notifications
- [ ] Advanced analytics dashboard
- [ ] Predictive maintenance scoring

---

**Built with:** PyTorch • SQLAlchemy • AWS Bedrock • FastAPI

**Status:** Production Ready ✅
