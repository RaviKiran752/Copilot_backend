# Quick Reference: New Codebase Structure

## 📁 Directory Guide

### `src/` - Main Application Code

```
src/
├── api/                    # API Layer (FastAPI)
│   ├── routes/             # Route handlers (one per domain)
│   ├── middleware/         # Middleware components
│   ├── app.py              # FastAPI app initialization
│   └── dependencies.py     # Dependency injection
│
├── core/                   # Business Logic
│   ├── agents/             # ML prediction agents
│   ├── alerts/             # Alert system
│   ├── reasoning/          # AI reasoning (Claude)
│   └── scheduler/          # Background jobs
│
├── db/                     # Data Layer
│   ├── repositories/       # Repository pattern
│   ├── models.py           # ORM models
│   └── engine.py           # Database connection
│
├── models/                 # Trained ML Models
│   ├── congestion_lstm.pt
│   └── soc_lstm.pt
│
├── schemas/                # Pydantic Schemas
│   ├── station.py
│   ├── prediction.py
│   ├── alert.py
│   └── websocket.py
│
├── utils/                  # Utility Functions
├── config.py               # Configuration Management
└── main.py                 # Application Entry Point
```

### `docs/` - Documentation

```
docs/
├── api/                    # API Documentation
│   ├── rest-api.md
│   └── websocket.md
├── deployment/             # Deployment Guides
│   ├── quickstart.md
│   ├── docker.md
│   └── production.md
└── guides/                 # Development Guides
    ├── development.md
    └── testing.md
```

### `clients/` - Client Examples

```
clients/
├── web/                    # Web UI
│   └── chatbot_ui.html
├── cli/                    # CLI Client
│   └── chatbot_client.py
└── examples/               # API Examples
    └── api_examples.ps1
```

### `tests/` - Test Suite

```
tests/
├── unit/                   # Unit Tests
├── integration/            # Integration Tests
├── fixtures/               # Test Fixtures
└── conftest.py             # Pytest Configuration
```

---

## 🚀 Common Commands

### Development

```bash
# Start development server
python src/main.py

# Run tests
pytest

# Format code
black src/ tests/

# Lint code
ruff check src/ tests/

# Type check
mypy src/
```

### Testing

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/unit/test_agents.py

# Run with coverage
pytest --cov=src --cov-report=html

# Run only unit tests
pytest tests/unit/

# Run only integration tests
pytest tests/integration/
```

### Docker

```bash
# Build image
docker build -t ops-copilot:latest -f docker/Dockerfile .

# Run container
docker run -p 8000:8000 --env-file .env ops-copilot:latest

# Use docker-compose
docker-compose -f docker/docker-compose.yml up
```

---

## 📝 Import Guide

### Configuration

```python
# Old
import os
aws_region = os.getenv("AWS_REGION", "us-west-2")

# New
from src.config import settings
aws_region = settings.aws_region
```

### Schemas

```python
# Old
from pydantic import BaseModel
class StationDataInput(BaseModel):
    # ...

# New
from src.schemas import StationDataInput
```

### Repositories

```python
# Old
from ops_copilot.db.supabase_adapter import get_supabase_adapter

# New
from src.db.repositories import StationRepository
```

### Agents

```python
# Old
from ops_copilot.agents.lstm_agents import SimpleCongestionAgent

# New
from src.core.agents.congestion import CongestionAgent
```

---

## 📚 Documentation Map

| Question | Document |
|----------|----------|
| What is this project? | [README.md](README.md) |
| How does it work? | [ARCHITECTURE.md](ARCHITECTURE.md) |
| How do I contribute? | [CONTRIBUTING.md](CONTRIBUTING.md) |
| How do I use the API? | [docs/api/rest-api.md](docs/api/rest-api.md) |
| How do I deploy? | [docs/deployment/production.md](docs/deployment/production.md) |
| How do I test? | [CONTRIBUTING.md](CONTRIBUTING.md#testing) |

---

## 🔧 Configuration

All configuration in `.env`:

```bash
# Database
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-api-key

# AWS
AWS_REGION=us-west-2
BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0

# Application
APP_HOST=0.0.0.0
APP_PORT=8000
DEBUG=False

# ML Models
CONGESTION_MODEL_PATH=src/models/congestion_lstm.pt
SOC_MODEL_PATH=src/models/soc_lstm.pt
```

See [.env.example](.env.example) for all options.

---

## 🎯 File Size Guidelines

- **Maximum file size:** 300 lines
- **Ideal file size:** 100-200 lines
- **If file > 300 lines:** Split into multiple files

---

## 📊 Project Statistics

| Metric | Value |
|--------|-------|
| Total directories | 27 |
| Total files | 31+ |
| Configuration files | 2 |
| Schema files | 5 |
| Documentation files | 3 core + docs/ |
| ML models | 2 |
| Client examples | 3 |
| Utility scripts | 7 |

---

## 🔄 Migration Status

| Component | Status |
|-----------|--------|
| Directory structure | ✅ Complete |
| Configuration system | ✅ Complete |
| Pydantic schemas | ✅ Complete |
| Documentation | ✅ Complete |
| File organization | ✅ Complete |
| API routes extraction | 🎯 Next |
| Agent migration | 🎯 Next |
| Testing | 🎯 Next |

---

**Last Updated:** February 3, 2026
