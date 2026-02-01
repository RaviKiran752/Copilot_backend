# Copilot Backend - Quick Start Guide

Get the Operations Copilot backend running in **5 minutes**.

---

## Prerequisites

- Python 3.9+
- pip
- AWS credentials (for Claude AI)
- Supabase account (or PostgreSQL database)

---

## Installation

### 1. Clone and Navigate
```bash
cd /home/strider/projects/hackSmart/Copilot_backend
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment
```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your credentials
nano .env
```

Required environment variables:
```env
# Database
DATABASE_URL=postgresql://user:password@host:5432/dbname
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-supabase-key

# AWS Bedrock (for Claude AI)
AWS_REGION=us-west-2
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0

# Server
PORT=8000
```

### 4. Start the Server
```bash
python scripts/run_server.py
```

Expected output:
```
✅ Configuration loaded
✅ Database connected
✅ ML models loaded (596 stations, 10,668 devices)
✅ AWS Bedrock initialized
✅ Background scheduler started
🚀 Server running on http://0.0.0.0:8000
```

---

## Verify Installation

### Test 1: Health Check
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": "2026-02-01T01:04:00Z",
  "service": "Operations Copilot Backend",
  "scheduler": "running"
}
```

### Test 2: Web UI
Open in browser:
```
http://localhost:8000/
```

You should see the chatbot interface.

### Test 3: WebSocket Chat
```bash
python client/cli/chatbot_client.py
```

Type: `What's the status?`

---

## Project Structure

```
app/
├── api/              # API routes and WebSocket handlers
├── services/         # Business logic layer
├── core/             # ML agents, alerts, reasoning
├── db/               # Database models and repositories
└── schemas/          # Pydantic request/response models

scripts/              # Operational scripts
client/               # Client interfaces (web, CLI)
docs/                 # Documentation
```

---

## Common Commands

```bash
# Start server
python scripts/run_server.py

# Run tests
pytest tests/ -v

# Run migrations
python scripts/run_migrations.py

# Seed sample data
python scripts/seed_data.py
```

---

## Next Steps

1. ✅ Server running
2. 📖 Read [Architecture Guide](docs/ARCHITECTURE.md)
3. 🔧 Read [Development Guide](docs/DEVELOPMENT.md)
4. 📡 Review [API Reference](docs/API.md)
5. 🚀 Start building!

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` |
| `Database connection failed` | Check `DATABASE_URL` in `.env` |
| `Bedrock access denied` | Verify AWS credentials in `.env` |
| `Model files not found` | Ensure `models/best_model.pt` exists |
| `Port 8000 in use` | Change `PORT` in `.env` or kill process |

---

## Support

- 📖 Documentation: `docs/` directory
- 🐛 Issues: Check logs in console
- 💬 Questions: Review `README.md`

---

**Ready to code!** 🚀
