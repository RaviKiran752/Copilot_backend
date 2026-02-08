# Operations Copilot Backend

> **AI-powered battery swap station operations management system**

[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## 🎯 Overview

Operations Copilot is an intelligent backend system that predicts operational risks at battery swap stations, provides real-time recommendations, and explains decisions using AI. The system combines LSTM-based ML models for predictions with AWS Bedrock Claude for natural language explanations.

**Key Features:**
- 🔮 **Real-time Predictions** - LSTM models predict congestion and battery uptime
- 🚨 **Intelligent Alerts** - Rule-based alert system with cooldown and escalation
- 🤖 **AI Chatbot** - WebSocket-powered conversational interface with Claude
- 📊 **REST API** - Comprehensive API for frontend integration
- ⏰ **Scheduled Jobs** - Automatic predictions every 10 minutes
- 📡 **Multi-client Support** - Broadcast alerts to all connected clients

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL (Supabase)
- AWS Account (for Bedrock Claude)

### Installation

```bash
# 1. Clone the repository
git clone <repository-url>
cd backend

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your credentials

# 5. Run the server
python src/main.py
```

The server will start at `http://localhost:8000`

### Quick Test

```bash
# Check server health
curl http://localhost:8000/health

# Open WebSocket chatbot
open http://localhost:8000/chatbot_ui.html
```

## 📁 Project Structure

```
backend/
├── src/                        # Main application code
│   ├── api/                    # API layer (FastAPI routes)
│   │   ├── routes/             # Route handlers
│   │   └── middleware/         # Middleware components
│   ├── core/                   # Business logic
│   │   ├── agents/             # ML prediction agents
│   │   ├── alerts/             # Alert system
│   │   ├── reasoning/          # AI reasoning (Claude)
│   │   └── scheduler/          # Background jobs
│   ├── db/                     # Database layer
│   │   └── repositories/       # Repository pattern
│   ├── models/                 # Trained ML models
│   ├── schemas/                # Pydantic schemas
│   ├── utils/                  # Utility functions
│   ├── config.py               # Configuration management
│   └── main.py                 # Application entry point
│
├── docs/                       # Documentation
│   ├── api/                    # API documentation
│   ├── deployment/             # Deployment guides
│   └── guides/                 # Development guides
│
├── tests/                      # Test suite
│   ├── unit/                   # Unit tests
│   ├── integration/            # Integration tests
│   └── fixtures/               # Test fixtures
│
├── clients/                    # Client examples
│   ├── web/                    # Web UI
│   ├── cli/                    # CLI client
│   └── examples/               # API examples
│
├── scripts/                    # Utility scripts
├── docker/                     # Docker configuration
├── .env.example                # Environment template
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Application                       │
│  REST API + WebSocket + Scheduled Jobs                       │
└─────────────────────────────────────────────────────────────┘
                            ↕
┌─────────────────────────────────────────────────────────────┐
│                    Business Logic Layer                      │
│  • ML Agents (Congestion, Uptime, Inventory)                │
│  • Alert System (Rules + Manager)                           │
│  • AI Reasoning (Claude via Bedrock)                        │
└─────────────────────────────────────────────────────────────┘
                            ↕
┌─────────────────────────────────────────────────────────────┐
│                    Data Layer                                │
│  • Repository Pattern                                        │
│  • Supabase/PostgreSQL                                      │
└─────────────────────────────────────────────────────────────┘
```

## 🔧 Configuration

All configuration is managed through environment variables. Copy `.env.example` to `.env` and configure:

```bash
# Database
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-api-key

# AWS Bedrock
AWS_REGION=us-west-2
BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0

# Application
APP_HOST=0.0.0.0
APP_PORT=8000
DEBUG=False

# ML Models
CONGESTION_MODEL_PATH=best_model.pt
SOC_MODEL_PATH=best_soc_model.pt

# Scheduler
PREDICTION_INTERVAL_MINUTES=10
ENABLE_SCHEDULER=True
```

See [.env.example](.env.example) for all available options.

## 📚 Documentation

- **[ARCHITECTURE.md](ARCHITECTURE.md)** - System architecture and design decisions
- **[CONTRIBUTING.md](CONTRIBUTING.md)** - Developer guide and code standards
- **[docs/api/rest-api.md](docs/api/rest-api.md)** - REST API reference
- **[docs/api/websocket.md](docs/api/websocket.md)** - WebSocket documentation
- **[docs/deployment/quickstart.md](docs/deployment/quickstart.md)** - 5-minute setup guide
- **[docs/deployment/production.md](docs/deployment/production.md)** - Production deployment

## 🌐 API Endpoints

### REST API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/api/v1/station-data` | Ingest station data |
| POST | `/api/v1/soc-data` | Ingest battery data |
| GET | `/api/v1/predictions` | Get predictions |
| GET | `/api/v1/uptime` | Get uptime status |
| GET | `/api/v1/alerts` | Get alerts |
| POST | `/api/v1/predictions/trigger` | Trigger predictions |
| GET | `/api/v1/explanation/congestion` | Get Claude explanation |
| GET | `/api/v1/recommendation/reroute` | Get reroute recommendation |

### WebSocket

- **Endpoint:** `ws://localhost:8000/ws/chat`
- **Purpose:** Real-time chatbot communication
- **Features:** Context-aware responses, command support, alert broadcasting

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src tests/

# Run specific test file
pytest tests/unit/test_agents.py

# Run integration tests
pytest tests/integration/
```

## 🐳 Docker Deployment

```bash
# Build image
docker build -t ops-copilot:latest -f docker/Dockerfile .

# Run container
docker run -p 8000:8000 --env-file .env ops-copilot:latest

# Or use docker-compose
docker-compose -f docker/docker-compose.yml up
```

## 🤝 Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for:
- Development setup
- Code style guide
- Git workflow
- Pull request process

## 📊 Performance

| Metric | Value |
|--------|-------|
| Predictions per cycle | 11,264 (596 stations + 10,668 devices) |
| Cycle time | ~3 seconds |
| WebSocket latency | <100ms |
| Alert broadcast | <50ms |
| Scheduler interval | 10 minutes |

## 🔐 Security

- ✅ Environment-based configuration
- ✅ AWS IAM credentials support
- ✅ Input validation with Pydantic
- ✅ CORS middleware
- ✅ Audit logging

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **FastAPI** - Modern web framework
- **PyTorch** - ML model training
- **AWS Bedrock** - Claude AI integration
- **Supabase** - Database and real-time features

## 📞 Support

- **Documentation:** See [docs/](docs/) directory
- **Issues:** Open an issue on GitHub
- **Email:** support@example.com

---

**Status:** ✅ Production Ready  
**Version:** 2.0.0  
**Last Updated:** February 3, 2026
