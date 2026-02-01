# Development Guide

## Getting Started

This guide will help you understand how to develop new features for the Operations Copilot backend.

---

## Development Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
# Edit .env with your credentials
```

### 3. Run in Development Mode
```bash
python scripts/run_server.py
```

The server will auto-reload on code changes.

---

## Project Structure

```
app/
├── api/              # API routes (thin layer)
├── services/         # Business logic (thick layer)
├── core/             # Domain logic (ML, alerts, reasoning)
├── db/               # Data access
└── config.py         # Configuration
```

**Rule of Thumb:**
- Routes: Just validate input and call services
- Services: Orchestrate business logic
- Core: Domain-specific logic (ML, alerts)
- DB: Data access only

---

## Adding a New Feature

### Example: Add Battery Health Endpoint

#### Step 1: Create Service
```python
# app/services/battery_service.py
class BatteryService:
    async def get_battery_health(self, device_id: str):
        # Business logic here
        return {"device_id": device_id, "health": 95}
```

#### Step 2: Add to Dependencies
```python
# app/dependencies.py
@lru_cache()
def get_battery_service():
    from app.services.battery_service import BatteryService
    return BatteryService()
```

#### Step 3: Create Route
```python
# app/api/v1/routes/battery.py
from fastapi import APIRouter, Depends
from app.dependencies import get_battery_service

router = APIRouter(prefix="/battery", tags=["Battery"])

@router.get("/health/{device_id}")
async def get_health(
    device_id: str,
    service = Depends(get_battery_service)
):
    return await service.get_battery_health(device_id)
```

#### Step 4: Register Route
```python
# app/api/v1/__init__.py
from app.api.v1.routes import battery

api_router.include_router(battery.router)
```

#### Step 5: Test
```bash
curl http://localhost:8000/api/v1/battery/health/device_001
```

---

## Code Style

### Follow These Patterns

#### ✅ Good: Dependency Injection
```python
@router.get("/data")
async def get_data(service = Depends(get_service)):
    return await service.get_data()
```

#### ❌ Bad: Direct Instantiation
```python
@router.get("/data")
async def get_data():
    service = Service()  # Don't do this
    return await service.get_data()
```

#### ✅ Good: Service Layer
```python
class PredictionService:
    async def get_predictions(self):
        # Orchestrate multiple operations
        data = await self.agent.run()
        alerts = await self.alert_service.process(data)
        return {"data": data, "alerts": alerts}
```

#### ❌ Bad: Fat Routes
```python
@router.get("/predictions")
async def get_predictions():
    # Don't put business logic in routes
    agent = Agent()
    data = agent.run()
    # ... 50 lines of logic
```

---

## Testing

### Unit Tests
Test services in isolation:

```python
# tests/unit/test_prediction_service.py
import pytest
from app.services.prediction_service import PredictionService

@pytest.mark.asyncio
async def test_get_predictions():
    service = PredictionService()
    result = await service.get_congestion_predictions(limit=5)
    assert len(result) <= 5
```

### Integration Tests
Test API endpoints:

```python
# tests/integration/test_api.py
from fastapi.testclient import TestClient
from app.main import create_app

client = TestClient(create_app())

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
```

### Run Tests
```bash
pytest tests/ -v
pytest tests/ -v --cov=app  # With coverage
```

---

## Common Tasks

### Add New Configuration
```python
# app/config.py
class Settings(BaseSettings):
    new_setting: str = "default_value"
```

### Add Background Job
```python
# app/main.py in lifespan()
scheduler.add_job(
    my_function,
    trigger=IntervalTrigger(minutes=30),
    id='my_job'
)
```

### Add Middleware
```python
# app/api/middleware/custom.py
from fastapi import Request

async def custom_middleware(request: Request, call_next):
    # Do something before
    response = await call_next(request)
    # Do something after
    return response

# app/main.py
app.middleware("http")(custom_middleware)
```

---

## Debugging

### Enable Debug Logging
```bash
# .env
LOG_LEVEL=DEBUG
```

### Use FastAPI Interactive Docs
```
http://localhost:8000/docs
```

### Check Logs
All services log to console with structured format:
```
2026-02-01 06:30:00 - app.services.prediction_service - INFO - ✅ Predictions complete
```

---

## Database Operations

### Add New Model
```python
# app/db/models/new_model.py
from sqlalchemy import Column, String, Integer
from app.db.session import Base

class NewModel(Base):
    __tablename__ = "new_table"
    id = Column(Integer, primary_key=True)
    name = Column(String)
```

### Create Migration
```bash
python scripts/run_migrations.py
```

---

## Best Practices

1. **Keep routes thin** - Just validation and service calls
2. **Use dependency injection** - Makes testing easier
3. **Type hints everywhere** - Helps with IDE autocomplete
4. **Async by default** - Use `async def` for all handlers
5. **Log important events** - Use structured logging
6. **Handle errors gracefully** - Use try/except and HTTPException
7. **Document with docstrings** - Explain what, not how

---

## Code Review Checklist

Before submitting code:

- [ ] Added type hints
- [ ] Added docstrings
- [ ] Wrote tests
- [ ] Updated documentation
- [ ] Ran `black app/` for formatting
- [ ] Ran `flake8 app/` for linting
- [ ] Tested locally
- [ ] No hardcoded values (use config)

---

## Useful Commands

```bash
# Format code
black app/

# Lint code
flake8 app/

# Run tests
pytest tests/ -v

# Run server
python scripts/run_server.py

# Check dependencies
pip list

# Update requirements
pip freeze > requirements.txt
```

---

## Getting Help

1. Check [Architecture Guide](ARCHITECTURE.md) for design patterns
2. Review existing code in `app/services/` for examples
3. Check FastAPI docs: https://fastapi.tiangolo.com
4. Check Pydantic docs: https://docs.pydantic.dev

---

## Next Steps

- Read [Architecture Guide](ARCHITECTURE.md)
- Review [API Reference](API.md)
- Check [Deployment Guide](DEPLOYMENT.md)
