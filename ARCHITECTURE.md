# System Architecture

> **Comprehensive technical architecture documentation for Operations Copilot**

## Table of Contents

- [Overview](#overview)
- [System Components](#system-components)
- [Data Flow](#data-flow)
- [Technology Stack](#technology-stack)
- [Design Decisions](#design-decisions)
- [Scalability](#scalability)
- [Security](#security)

---

## Overview

Operations Copilot is a **three-layer architecture** designed for real-time operational intelligence:

1. **API Layer** - FastAPI application handling HTTP and WebSocket requests
2. **Business Logic Layer** - ML agents, alert system, and AI reasoning
3. **Data Layer** - PostgreSQL database with repository pattern

### High-Level Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        CLIENTS                                │
│  Web UI  │  Mobile App  │  CLI  │  External Systems          │
└──────────────────────────────────────────────────────────────┘
                            ↕ HTTP/WebSocket
┌──────────────────────────────────────────────────────────────┐
│                      API LAYER (FastAPI)                      │
│  ┌────────────┐  ┌────────────┐  ┌──────────────┐           │
│  │ REST API   │  │ WebSocket  │  │  Middleware  │           │
│  │ Routes     │  │ Handlers   │  │  (CORS, etc) │           │
│  └────────────┘  └────────────┘  └──────────────┘           │
└──────────────────────────────────────────────────────────────┘
                            ↕
┌──────────────────────────────────────────────────────────────┐
│                  BUSINESS LOGIC LAYER                         │
│  ┌─────────────────────────────────────────────────────┐     │
│  │  ML AGENTS                                          │     │
│  │  • Congestion Agent (LSTM)                          │     │
│  │  • Uptime Agent (LSTM)                              │     │
│  │  • Inventory Agent (Forecasting)                    │     │
│  └─────────────────────────────────────────────────────┘     │
│                            ↓                                  │
│  ┌─────────────────────────────────────────────────────┐     │
│  │  ALERT SYSTEM                                       │     │
│  │  • Rule Engine (6 deterministic rules)              │     │
│  │  • Alert Manager (cooldown, escalation)             │     │
│  └─────────────────────────────────────────────────────┘     │
│                            ↓                                  │
│  ┌─────────────────────────────────────────────────────┐     │
│  │  AI REASONING (AWS Bedrock Claude)                  │     │
│  │  • Explain predictions                              │     │
│  │  • Generate recommendations                         │     │
│  │  • Create ops reports                               │     │
│  └─────────────────────────────────────────────────────┘     │
│                            ↓                                  │
│  ┌─────────────────────────────────────────────────────┐     │
│  │  SCHEDULER                                          │     │
│  │  • Background jobs (APScheduler)                    │     │
│  │  • 10-minute prediction cycles                      │     │
│  └─────────────────────────────────────────────────────┘     │
└──────────────────────────────────────────────────────────────┘
                            ↕
┌──────────────────────────────────────────────────────────────┐
│                      DATA LAYER                               │
│  ┌────────────┐  ┌────────────┐  ┌──────────────┐           │
│  │Repository  │  │ ORM Models │  │  Database    │           │
│  │Pattern     │  │(SQLAlchemy)│  │  Engine      │           │
│  └────────────┘  └────────────┘  └──────────────┘           │
└──────────────────────────────────────────────────────────────┘
                            ↕
┌──────────────────────────────────────────────────────────────┐
│                 DATABASE (Supabase/PostgreSQL)                │
│  Stations │ Devices │ Predictions │ Alerts │ Logs            │
└──────────────────────────────────────────────────────────────┘
```

---

## System Components

### 1. API Layer (`src/api/`)

**Purpose:** Handle all external communication

#### Components:

**a) FastAPI Application** (`app.py`)
- Application initialization
- Middleware configuration
- Lifespan management (startup/shutdown)
- CORS configuration

**b) Route Handlers** (`routes/`)
- `health.py` - Health check endpoints
- `stations.py` - Station data ingestion and queries
- `predictions.py` - Prediction endpoints
- `alerts.py` - Alert management
- `websocket.py` - WebSocket chatbot

**c) Middleware** (`middleware/`)
- CORS middleware
- Error handling
- Request logging
- Authentication (future)

**Design Pattern:** **Router Pattern**
- Each route file handles a specific domain
- Dependency injection for services
- Consistent error handling

---

### 2. Business Logic Layer (`src/core/`)

**Purpose:** Core business logic and ML operations

#### Components:

**a) ML Agents** (`agents/`)

**Congestion Agent** (`congestion.py`)
- **Model:** LSTM (5-step sequence)
- **Input:** Station time series data (avg_soc, swap_rate, vehicle_count, etc.)
- **Output:** Congestion prediction (0-1), risk level (LOW/MEDIUM/HIGH/CRITICAL)
- **Frequency:** Every 10 minutes
- **Coverage:** 596 stations

**Uptime Agent** (`uptime.py`)
- **Model:** LSTM (sparse data handling)
- **Input:** Device SOC data (single timestep)
- **Output:** Uptime prediction (0-1), SOC forecast
- **Frequency:** Every 10 minutes
- **Coverage:** 10,668 devices

**Inventory Agent** (`inventory.py`)
- **Model:** Forecasting algorithm
- **Input:** Current inventory, capacity, historical swaps
- **Output:** Imbalance forecast (0-1)
- **Frequency:** Daily (2 AM UTC)

**b) Alert System** (`alerts/`)

**Alert Rules** (`rules.py`)
- 6 deterministic rules:
  - `CONGESTION_HIGH` (≥75%)
  - `CONGESTION_CRITICAL` (≥95%)
  - `UPTIME_LOW` (<70%)
  - `UPTIME_CRITICAL` (<50%)
  - `INVENTORY_IMBALANCE_HIGH` (≥60%)
  - `INVENTORY_IMBALANCE_CRITICAL` (≥85%)

**Alert Manager** (`manager.py`)
- Cooldown logic (5 minutes)
- Escalation logic (3 consecutive violations)
- Alert lifecycle management
- Broadcast to WebSocket clients

**c) AI Reasoning** (`reasoning/`)

**Claude Integration** (`claude.py`)
- **Purpose:** Explain predictions and generate recommendations
- **Provider:** AWS Bedrock
- **Model:** Claude 3 Sonnet
- **Use Cases:**
  - Explain congestion alerts
  - Explain uptime issues
  - Generate reroute recommendations
  - Create ops reports

**d) Scheduler** (`scheduler/`)
- **Library:** APScheduler
- **Jobs:**
  - Prediction cycle (every 10 minutes)
  - Inventory rebalancing (daily at 2 AM)
- **Features:**
  - Background execution
  - Job persistence
  - Error handling

---

### 3. Data Layer (`src/db/`)

**Purpose:** Database abstraction and data access

#### Components:

**a) Database Engine** (`engine.py`)
- SQLAlchemy engine initialization
- Connection pooling (10-20 connections)
- Session management
- Transaction handling

**b) ORM Models** (`models.py`)
- `Station` - Station metadata
- `Device` - Battery device information
- `CongestionPrediction` - Congestion forecasts
- `UptimePrediction` - Uptime forecasts
- `InventoryForecast` - Inventory predictions
- `Alert` - Alert records
- `Recommendation` - Action recommendations
- `ExecutionLog` - Audit trail

**c) Repository Pattern** (`repositories/`)
- `StationRepository` - Station CRUD operations
- `AlertRepository` - Alert management
- `PredictionRepository` - Prediction storage
- **Benefits:**
  - Testable without database
  - Easy to swap database providers
  - Clear separation of concerns

---

## Data Flow

### Prediction Cycle (Every 10 Minutes)

```
1. SCHEDULER TRIGGER
   APScheduler → run_predictions()

2. DATA RETRIEVAL
   Repository → Fetch recent station data
   Repository → Fetch recent device data

3. ML PREDICTIONS
   CongestionAgent.run() → 596 predictions
   UptimeAgent.run() → 10,668 predictions
   InventoryAgent.run() → 50 forecasts

4. ALERT GENERATION
   AlertRuleEngine.evaluate() → Check thresholds
   AlertManager.create_alerts() → Generate alerts
   AlertManager.apply_cooldown() → Prevent spam

5. AI EXPLANATIONS
   Claude.explain_alert() → Generate reasoning
   Claude.generate_recommendation() → Suggest actions

6. STORAGE
   Repository.save_predictions()
   Repository.save_alerts()
   Repository.log_execution()

7. BROADCAST
   WebSocket → Broadcast to all clients
   Email/Slack → Notify operators (optional)
```

### WebSocket Chat Flow

```
1. CLIENT CONNECTION
   Client → ws://localhost:8000/ws/chat
   Server → Accept connection
   Server → Send welcome message

2. USER MESSAGE
   Client → Send message
   Server → Parse message
   Server → Detect keywords (congestion, uptime, alert)

3. CONTEXT GATHERING
   If "congestion" → Fetch recent predictions
   If "uptime" → Fetch device status
   If "alert" → Fetch active alerts

4. AI PROCESSING
   Build prompt with context
   Call Claude via Bedrock
   Generate response

5. RESPONSE
   Server → Send AI response
   Server → Include context_used metadata

6. COMMANDS
   Client → Send command (e.g., /predictions)
   Server → Execute command
   Server → Return data
```

---

## Technology Stack

### Backend Framework
- **FastAPI** - Modern, fast web framework
- **Uvicorn** - ASGI server
- **Pydantic** - Data validation

### Machine Learning
- **PyTorch** - LSTM model training and inference
- **NumPy** - Numerical computations
- **Scikit-learn** - Data preprocessing

### AI/LLM
- **AWS Bedrock** - Claude API access
- **Boto3** - AWS SDK

### Database
- **PostgreSQL** - Primary database
- **Supabase** - Managed PostgreSQL with real-time features
- **SQLAlchemy** - ORM

### Scheduling
- **APScheduler** - Background job scheduling

### Communication
- **WebSockets** - Real-time bidirectional communication
- **HTTP/REST** - Standard API endpoints

### Development
- **Pytest** - Testing framework
- **Black** - Code formatting
- **Ruff** - Linting

---

## Design Decisions

### 1. Why FastAPI?
- **Async support** - Native async/await for WebSockets
- **Auto documentation** - Swagger UI out of the box
- **Type safety** - Pydantic integration
- **Performance** - One of the fastest Python frameworks

### 2. Why Repository Pattern?
- **Testability** - Mock repositories in tests
- **Flexibility** - Easy to swap database providers
- **Separation** - Clear boundary between business logic and data access

### 3. Why Pydantic Schemas?
- **Validation** - Automatic request/response validation
- **Documentation** - Schema examples in API docs
- **Type safety** - IDE autocomplete and type checking

### 4. Why APScheduler?
- **Simplicity** - Easy to configure and use
- **Flexibility** - Supports cron, interval, and date triggers
- **Persistence** - Can persist jobs across restarts

### 5. Why Claude (not GPT)?
- **Context window** - 200K tokens for large context
- **Reasoning** - Better at explaining complex decisions
- **AWS integration** - Native Bedrock support

---

## Scalability

### Current Capacity
- **Stations:** 596
- **Devices:** 10,668
- **Predictions per cycle:** 11,264
- **Cycle time:** ~3 seconds
- **WebSocket connections:** Unlimited (memory-bound)

### Scaling Strategies

**Horizontal Scaling**
```
Load Balancer
     ↓
┌─────────┬─────────┬─────────┐
│ Server 1│ Server 2│ Server 3│
└─────────┴─────────┴─────────┘
     ↓         ↓         ↓
   Shared Database (PostgreSQL)
```

**Vertical Scaling**
- Increase server resources (CPU, RAM)
- Optimize ML model inference
- Database connection pooling

**Caching**
- Redis for prediction results
- In-memory cache for frequently accessed data

**Async Processing**
- Celery for background tasks
- Message queue (RabbitMQ/Redis)

---

## Security

### Current Measures
- ✅ Environment-based configuration (no hardcoded secrets)
- ✅ Input validation (Pydantic)
- ✅ CORS middleware
- ✅ Audit logging (ExecutionLogs table)

### Future Enhancements
- [ ] JWT authentication
- [ ] API rate limiting
- [ ] Role-based access control (RBAC)
- [ ] Encryption at rest
- [ ] SSL/TLS certificates

---

## Monitoring & Observability

### Logging
- **Level:** INFO (configurable)
- **Format:** Timestamp, level, message
- **Storage:** Console + file (future: CloudWatch)

### Metrics
- Prediction cycle duration
- Alert generation count
- WebSocket connection count
- API response times

### Health Checks
- `/health` endpoint
- Database connectivity
- Bedrock availability
- Scheduler status

---

## Future Improvements

1. **Microservices Architecture**
   - Separate prediction service
   - Separate alert service
   - API gateway

2. **Event-Driven Architecture**
   - Kafka/Redis Streams for events
   - Event sourcing for audit trail

3. **Advanced ML**
   - Multi-step LSTM for longer horizons
   - Anomaly detection
   - Reinforcement learning for recommendations

4. **Real-time Streaming**
   - Kafka for data ingestion
   - Stream processing (Flink/Spark)

5. **Mobile App**
   - Push notifications
   - Offline support
   - Real-time maps

---

**Last Updated:** February 3, 2026  
**Version:** 2.0.0
