# QUICK START GUIDE

Get the Ops Copilot system running in 10 minutes.

---

## Step 1: Install Dependencies

```bash
cd /path/to/backend
pip install -r requirements.txt
```

---

## Step 2: Set Environment Variables

```bash
# Database (local development)
export DB_HOST=localhost
export DB_PORT=5432
export DB_USER=postgres
export DB_PASSWORD=postgres
export DB_NAME=ops_copilot

# AWS (for Bedrock)
export AWS_REGION=us-east-1
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0

# Model paths
export MODEL_DIR=./models/
```

---

## Step 3: Initialize Database

```python
from ops_copilot.db.engine import db_engine
from ops_copilot.db.models import Base

# Create all tables
engine = db_engine.get_engine()
Base.metadata.create_all(engine)
print("✓ Database initialized")
```

---

## Step 4: Check System Health

```python
from ops_copilot.main import health_check

health = health_check()
print(health)
# {
#   'database': True,
#   'models': True,
#   'bedrock': True,
#   'healthy': True
# }
```

---

## Step 5: Run Full Prediction Cycle

```python
import numpy as np
from ops_copilot.main import run_full_cycle

# Generate sample data
station_data = {
    'station_001': np.random.randn(5, 9).astype(np.float32),
    'station_002': np.random.randn(5, 9).astype(np.float32),
}

device_data = {
    'charger_001': np.random.randn(1, 5).astype(np.float32),
    'charger_002': np.random.randn(1, 5).astype(np.float32),
}

# Run predictions
results = run_full_cycle(station_data, device_data)

print(f"Alerts created: {results['alerts']['created']}")
print(f"Recommendations: {results['recommendations']['count']}")
```

---

## Step 6: Query Results

```python
from ops_copilot.main import orchestrator

# Get active alerts
alerts = orchestrator.alert_manager.get_active_alerts()
for alert in alerts[:3]:
    print(f"{alert.alert_type}: {alert.message}")

# Get alert summary
summary = orchestrator.alert_manager.get_alert_summary()
print(f"Active: {summary['active_count']}, Critical: {summary['critical_count']}")
```

---

## Step 7: Run Scheduler (Optional)

```python
from ops_copilot.scheduler.inventory_cron import run_inventory_rebalancing

result = run_inventory_rebalancing()
print(f"Recommendations created: {result['recommendations']}")
```

---

## Step 8: Use Examples

```bash
# Run all 7 examples
python ops_copilot/examples.py
```

---

## FastAPI Integration (Optional)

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

# Run with:
# uvicorn main:app --reload
```

---

## Common Tasks

### Get Active Alerts
```python
from ops_copilot.db.engine import db_engine
from ops_copilot.db.queries import AlertQueries

with db_engine.session_generator() as session:
    alerts = AlertQueries.get_active_alerts(session)
    for alert in alerts:
        print(f"{alert.alert_type}: {alert.message}")
```

### Acknowledge an Alert
```python
orchestrator.alert_manager.acknowledge_alert(
    alert_id='alert-id-here',
    acknowledged_by='ops_team@company.com'
)
```

### Get Recommendations
```python
from ops_copilot.db.queries import RecommendationQueries

with db_engine.session_generator() as session:
    recs = RecommendationQueries.get_active_recommendations(session)
    for rec in recs:
        print(f"{rec.recommendation_type}: {rec.action}")
```

### Check Execution Logs
```python
from ops_copilot.db.queries import ExecutionLogQueries

with db_engine.session_generator() as session:
    logs = ExecutionLogQueries.get_execution_history(
        session,
        task_name='full_prediction_cycle',
        hours=24
    )
    for log in logs:
        print(f"{log.task_name}: {log.status} ({log.duration_ms}ms)")
```

---

## Troubleshooting

### Database Connection Error
```python
from ops_copilot.db.engine import db_engine

# Test connection
healthy = db_engine.health_check()
print(f"Database healthy: {healthy}")
```

### Model Loading Error
- Ensure `best_model.pt` and `best_soc_model.pt` exist in `MODEL_DIR`
- Check file paths in `config.py`

### Bedrock Connection Error
- Verify AWS credentials
- Check AWS_REGION is correct
- Ensure Bedrock is available in your region

### No Predictions Generated
- Check data shape: station_data needs (5, 9), device_data needs (1, 5)
- Run `health_check()` to verify models loaded

---

## Next Steps

1. **Read** `README.md` for full documentation
2. **Explore** `examples.py` for more advanced usage
3. **Configure** `config.py` for your thresholds
4. **Deploy** with FastAPI + gunicorn
5. **Monitor** with ExecutionLogs queries

---

## Key Files

- `config.py` — Configuration
- `main.py` — Orchestrator
- `examples.py` — 7 runnable examples
- `README.md` — Full documentation
- `DELIVERABLES.md` — Project summary

---

**That's it! You're ready to go.** 🚀
