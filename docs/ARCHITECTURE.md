# Backend Architecture Guide

## Overview

The Operations Copilot backend follows a **layered architecture** with clear separation of concerns, making it easy to understand, maintain, and scale.

---

## Architecture Layers

```
┌─────────────────────────────────────────────────────────────┐
│                    CLIENT LAYER                              │
│  Web UI | Python CLI | REST API Clients                     │
└─────────────────────────────────────────────────────────────┘
                             ↓
┌─────────────────────────────────────────────────────────────┐
│                    API LAYER (app/api/)                      │
│  • HTTP Routes (FastAPI)                                     │
│  • WebSocket Handlers                                        │
│  • Request/Response Validation (Pydantic)                    │
└─────────────────────────────────────────────────────────────┘
                             ↓
┌─────────────────────────────────────────────────────────────┐
│                SERVICE LAYER (app/services/)                 │
│  • Business Logic Orchestration                              │
│  • Service Coordination                                      │
│  • Transaction Management                                    │
└─────────────────────────────────────────────────────────────┘
                             ↓
┌─────────────────────────────────────────────────────────────┐
│                 CORE LAYER (app/core/)                       │
│  • ML Agents (LSTM predictions)                              │
│  • Alert Rules Engine                                        │
│  • LLM Integration (Claude)                                  │
│  • Background Scheduler                                      │
└─────────────────────────────────────────────────────────────┘
                             ↓
┌─────────────────────────────────────────────────────────────┐
│                 DATA LAYER (app/db/)                         │
│  • Database Session Management                               │
│  • ORM Models                                                │
│  • Repositories (Data Access)                                │
└─────────────────────────────────────────────────────────────┘
```

---

## Directory Structure

```
app/
├── main.py                    # FastAPI application factory
├── config.py                  # Centralized configuration
├── dependencies.py            # Dependency injection container
│
├── api/                       # API Layer
│   ├── v1/
│   │   ├── routes/
│   │   │   ├── health.py      # Health check endpoints
│   │   │   ├── predictions.py # Prediction endpoints
│   │   │   ├── alerts.py      # Alert endpoints
│   │   │   ├── stations.py    # Station endpoints
│   │   │   └── ingestion.py   # Data ingestion
│   │   └── websocket/
│   │       └── chat.py        # WebSocket chat handler
│   └── middleware/            # Custom middleware
│
├── services/                  # Service Layer
│   ├── prediction_service.py # Prediction orchestration
│   ├── alert_service.py       # Alert management
│   ├── chat_service.py        # AI chat service
│   └── station_service.py     # Station operations
│
├── core/                      # Core Domain Logic
│   ├── agents/                # ML prediction agents
│   ├── alerts/                # Alert rule engine
│   ├── reasoning/             # LLM integration
│   └── scheduler/             # Background jobs
│
└── db/                        # Data Layer
    ├── session.py             # DB session management
    ├── models/                # ORM models
    └── repositories/          # Data access layer
```

---

## Design Patterns

### 1. **Dependency Injection**
Services and dependencies are injected via FastAPI's `Depends()`:

```python
@router.get("/predictions")
async def get_predictions(
    service: PredictionService = Depends(get_prediction_service)
):
    return await service.get_congestion_predictions()
```

**Benefits:**
- Easy testing (mock dependencies)
- Loose coupling
- Clear dependencies

### 2. **Service Layer Pattern**
Business logic is encapsulated in service classes:

```python
class PredictionService:
    async def run_prediction_cycle(self):
        # Orchestrate agents
        congestion = await self.congestion_agent.run()
        uptime = await self.uptime_agent.run()
        # Generate alerts
        alerts = await self.alert_service.process(...)
        return results
```

**Benefits:**
- Reusable business logic
- Testable in isolation
- Clear responsibilities

### 3. **Repository Pattern** (Future)
Data access abstracted in repositories:

```python
class PredictionRepository:
    async def get_latest(self, limit: int):
        return self.session.query(...).limit(limit).all()
```

**Benefits:**
- Database-agnostic
- Easy to swap implementations
- Centralized queries

### 4. **Factory Pattern**
Application created via factory function:

```python
def create_app() -> FastAPI:
    app = FastAPI(...)
    app.include_router(api_router)
    return app
```

**Benefits:**
- Testable configuration
- Multiple app instances
- Clear initialization

---

## Request Flow

### REST API Request:
```
1. Client → HTTP Request
2. FastAPI Route Handler (app/api/v1/routes/)
3. Dependency Injection (app/dependencies.py)
4. Service Layer (app/services/)
5. Core Logic (app/core/ or ops_copilot/)
6. Database (app/db/)
7. Response ← Service ← Route ← Client
```

### WebSocket Request:
```
1. Client → WebSocket Connection
2. WebSocket Handler (app/api/v1/websocket/chat.py)
3. Chat Service (app/services/chat_service.py)
4. Claude AI (AWS Bedrock)
5. Context Data (Predictions, Alerts)
6. Response → Client
```

### Background Job:
```
1. Scheduler Trigger (every 10 minutes)
2. Prediction Service
3. ML Agents (Congestion, Uptime)
4. Alert Service
5. WebSocket Broadcast → All Clients
```

---

## Scalability Patterns

### 1. **Horizontal Scaling**
- Services are stateless
- Can run multiple instances behind load balancer
- WebSocket connections can use Redis pub/sub

### 2. **Caching** (Future)
```python
# Add Redis caching
@lru_cache()
async def get_predictions():
    cached = redis.get("predictions:latest")
    if cached:
        return cached
    # ... fetch and cache
```

### 3. **Message Queue** (Future)
```python
# Use Celery for async tasks
@celery.task
def process_alert(alert_data):
    # Process in background worker
```

### 4. **Database Connection Pooling**
Already implemented in `app/db/session.py`:
```python
engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20
)
```

---

## Configuration Management

All configuration in `app/config.py` using Pydantic Settings:

```python
class Settings(BaseSettings):
    database_url: str
    aws_region: str = "us-west-2"
    # ... all settings
    
    class Config:
        env_file = ".env"
```

**Benefits:**
- Type-safe configuration
- Environment variable validation
- Default values
- Auto-completion in IDE

---

## Testing Strategy

### Unit Tests
Test services in isolation:
```python
def test_prediction_service():
    service = PredictionService()
    result = await service.get_predictions()
    assert result["status"] == "success"
```

### Integration Tests
Test API endpoints:
```python
def test_predictions_endpoint(client):
    response = client.get("/api/v1/predictions")
    assert response.status_code == 200
```

### End-to-End Tests
Test full workflows:
```python
def test_prediction_cycle():
    # Trigger predictions
    # Verify alerts generated
    # Check WebSocket broadcast
```

---

## Adding New Features

### 1. Add New Endpoint
```
1. Create route in app/api/v1/routes/new_feature.py
2. Add business logic in app/services/new_service.py
3. Register route in app/api/v1/__init__.py
4. Add tests in tests/
```

### 2. Add New Service
```
1. Create service class in app/services/
2. Add to dependencies.py
3. Inject via Depends() in routes
```

### 3. Add New Background Job
```
1. Add job function in app/main.py lifespan
2. Configure schedule in app/config.py
3. Add to scheduler.add_job()
```

---

## Migration from Old Structure

The old `backend_server.py` (893 lines) has been split into:

| Old | New | Lines |
|-----|-----|-------|
| All routes | app/api/v1/routes/*.py | ~200 |
| Business logic | app/services/*.py | ~400 |
| Configuration | app/config.py | ~80 |
| Dependencies | app/dependencies.py | ~100 |
| Main app | app/main.py | ~150 |

**Total:** More lines, but **much clearer** organization.

---

## Key Principles

1. **Single Responsibility:** Each module has one clear purpose
2. **Dependency Injection:** Services don't create dependencies
3. **Layered Architecture:** Clear separation of concerns
4. **Configuration as Code:** All settings in one place
5. **Testability:** Each layer can be tested independently

---

## Further Reading

- [Development Guide](DEVELOPMENT.md) - How to add features
- [API Reference](API.md) - Endpoint documentation
- [Deployment Guide](DEPLOYMENT.md) - Production setup
