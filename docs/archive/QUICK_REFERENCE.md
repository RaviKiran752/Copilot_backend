# Quick Reference Card

## 🚀 Start Backend (Always First)
```bash
python run_backend.py
```
Expected output:
```
✅ Supabase connection successful
✅ Model loaded with 596 stations, 554 locations
✅ SOC model loaded with 10668 devices
✅ Bedrock client initialized
✅ Scheduler started - predictions every 10 minutes
Uvicorn running on http://0.0.0.0:8000
```

---

## 🎯 Three Ways to Use

### Option 1️⃣: Web UI (Best for Users)
```
1. Open: http://localhost:8000/chatbot_ui.html
   OR: Open chatbot_ui.html directly in browser
2. Type questions
3. Click buttons: 📊 Predictions | 🔋 Uptime | 🚨 Alerts | ⚡ Trigger
```
**Example chat:**
```
You: What's the congestion at station P0249?
AI: Station P0249 shows MEDIUM congestion (65%)
    - 12 vehicles queued
    - 8 inventory available
    - Status: Normal operations
📊 Used context: predictions
```

### Option 2️⃣: Python CLI (Best for Testing)
```bash
python chatbot_client.py
```
**Example commands:**
```
👤 You: Check the battery status
🤖 Assistant: Based on current monitoring...

👤 You: /predictions
📈 PREDICTIONS: 596 items

👤 You: /exit
Goodbye!
```

### Option 3️⃣: REST API (Best for Integration)
```powershell
# See: COMPLETE_API_COMMANDS.ps1 for full examples
$BASE_URL = "http://localhost:8000"
$HEADERS = @{"Content-Type" = "application/json"}

# Get predictions
Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions" -Method Get

# Get alerts
Invoke-WebRequest -Uri "$BASE_URL/api/v1/alerts?risk_level=CRITICAL" -Method Get

# Send chat via WebSocket (see chatbot_ui.html for example)
```

---

## 📊 What You Can Do

### Ask Questions
```
"What's the current congestion?"
"Check battery status"
"Any critical issues?"
"Which stations are busiest?"
```

### Run Commands
```
/predictions   - Get all station forecasts
/uptime        - Get battery status
/alerts        - View recent alerts
/trigger       - Run predictions now
```

### Get Data
```
- 596 station congestion predictions
- 10,668 device battery statuses
- Real-time alerts (CRITICAL/HIGH)
- Claude AI explanations
- Recommendations for actions
```

---

## 📈 Key Endpoints

### WebSocket (Real-time)
```
ws://localhost:8000/ws/chat
```

### REST API (HTTP)
```
GET  /health                              # Health check
POST /api/v1/station-data                 # Ingest station data
POST /api/v1/soc-data                     # Ingest battery data
POST /api/v1/predictions/trigger          # Trigger predictions
GET  /api/v1/predictions                  # Get predictions
GET  /api/v1/uptime                       # Get uptime status
GET  /api/v1/alerts                       # Get alerts
GET  /api/v1/explanation/congestion       # AI explanation
GET  /api/v1/recommendation/reroute       # AI recommendation
```

---

## 💬 Message Format

### Send Chat
```json
{
  "type": "message",
  "message": "What's the status?",
  "timestamp": "2026-02-01T10:30:00Z"
}
```

### Receive Response
```json
{
  "type": "message",
  "sender": "assistant",
  "message": "Based on current data...",
  "context_used": ["predictions", "alerts"],
  "timestamp": "2026-02-01T10:30:05Z"
}
```

### Send Command
```json
{
  "type": "command",
  "command": "get_predictions",
  "timestamp": "2026-02-01T10:30:00Z"
}
```

### Receive Data
```json
{
  "type": "data",
  "data_type": "predictions",
  "count": 596,
  "preview": [{...}],
  "timestamp": "2026-02-01T10:30:05Z"
}
```

### Real-time Alert
```json
{
  "type": "alert",
  "data": {
    "alert_id": "CONG_P0249_...",
    "station_id": "P0249",
    "type": "CONGESTION",
    "risk_level": "CRITICAL",
    "message": "CRITICAL congestion predicted at P0249"
  },
  "timestamp": "2026-02-01T10:30:05Z"
}
```

---

## 🧪 Quick Tests

### Test 1: Server Health
```bash
curl http://localhost:8000/health
```

### Test 2: Web UI
```
Open: http://localhost:8000/chatbot_ui.html
Click: 📊 Predictions
```

### Test 3: CLI Chat
```bash
python chatbot_client.py
Type: hello
```

### Test 4: REST API
```powershell
Invoke-WebRequest -Uri "http://localhost:8000/api/v1/predictions" -Method Get
```

---

## 🔧 Configuration

Edit `.env`:
```env
AWS_REGION=us-west-2
BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-api-key
PORT=8000
```

---

## 📱 Integration Examples

### JavaScript (Frontend)
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/chat');

ws.onopen = () => {
  ws.send(JSON.stringify({
    type: 'message',
    message: 'What is the status?'
  }));
};

ws.onmessage = (e) => {
  const msg = JSON.parse(e.data);
  console.log(msg.message);
};
```

### Python (Automation)
```python
import websockets
import json

async def chat():
    uri = "ws://localhost:8000/ws/chat"
    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps({
            "type": "message",
            "message": "Status check"
        }))
        response = await ws.recv()
        print(json.loads(response)['message'])
```

### PowerShell (Scripts)
```powershell
$data = @{stationID="P0249"; avg_soc=65.5} | ConvertTo-Json
Invoke-WebRequest -Uri "http://localhost:8000/api/v1/station-data" `
  -Method Post -Body $data -ContentType "application/json"
```

---

## ⚙️ What Runs Automatically

**Every 10 minutes:**
1. ✅ Congestion predictions (596 stations)
2. ✅ Uptime predictions (10,668 devices)
3. ✅ Alert generation (CRITICAL/HIGH)
4. ✅ Broadcast to all connected clients

---

## 📚 Documentation Files

| File | Purpose |
|------|---------|
| **INDEX.md** | Complete file reference |
| **README.md** | Project overview |
| **WEBSOCKET_CHATBOT.md** | How to use chatbot |
| **WEBSOCKET_IMPLEMENTATION.md** | Technical details |
| **BACKEND_API.md** | REST API reference |
| **COMPLETE_API_COMMANDS.ps1** | PowerShell examples |

---

## ⚠️ Troubleshooting

| Problem | Solution |
|---------|----------|
| "Connection refused" | Run: `python run_backend.py` |
| "No response" | Check logs from `python run_backend.py` |
| Slow first response | Claude warmup (2-3s first time, 200-500ms after) |
| WebSocket error | Use `ws://` not `http://` |
| No alerts | Check scheduler running in logs |

---

## 🎯 Common Tasks

### Task: Monitor a specific station
```javascript
// Web UI
Ask: "What's the status at P0249?"
// Gets latest prediction with recommendations

// CLI
python chatbot_client.py
> What's at P0249?

// REST
GET http://localhost:8000/api/v1/predictions?station_id=P0249
```

### Task: Check battery levels
```
Web UI: Click 🔋 Uptime
CLI: /uptime
REST: GET /api/v1/uptime
```

### Task: Get critical alerts
```
Web UI: Click 🚨 Alerts
CLI: /alerts
REST: GET /api/v1/alerts?risk_level=CRITICAL
```

### Task: Force predictions
```
Web UI: Click ⚡ Trigger
CLI: /trigger
REST: POST /api/v1/predictions/trigger
```

---

## 📊 Performance

| Operation | Time |
|-----------|------|
| Connect | <100ms |
| Chat | 200-500ms |
| Command | 500ms-2s |
| Alert | <50ms |

---

## 🎓 Learn More

1. **Start**: Open README.md
2. **Use**: Open chatbot_ui.html
3. **Understand**: Read WEBSOCKET_CHATBOT.md
4. **Integrate**: Use JavaScript example above
5. **Deploy**: Check DEPLOYMENT.md

---

## ✨ What's New

✅ **WebSocket Chatbot** - Real-time AI assistant
✅ **Web UI** - Beautiful responsive interface
✅ **Python CLI** - Command-line client
✅ **Auto-reconnect** - Handles disconnections
✅ **Alert Broadcasting** - All clients notified
✅ **Context-Aware** - Smart keyword detection
✅ **Claude Integration** - AWS Bedrock AI

---

## 🚀 Next Steps

1. **Start**: `python run_backend.py`
2. **Chat**: Open `chatbot_ui.html`
3. **Test**: Try all commands
4. **Integrate**: Connect your frontend
5. **Deploy**: Follow DEPLOYMENT.md

---

**Last Updated**: February 1, 2026
**Status**: ✅ Production Ready
**Version**: 1.0.0
