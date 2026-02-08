# WebSocket Chatbot - Quick Start Guide

## Overview
The Operations Copilot now includes real-time WebSocket communication for an AI chatbot assistant. The chatbot provides intelligent responses about station congestion, battery uptime, alerts, and predictions.

## Architecture

### Three Ways to Connect:

1. **Web UI (Easiest)**
   - Open `chatbot_ui.html` in browser
   - Full-featured interactive interface
   - Real-time alerts pushed from server

2. **Python CLI Client**
   - Run `python chatbot_client.py`
   - Interactive command-line interface
   - Good for testing and automation

3. **Custom WebSocket Client**
   - Connect to `ws://localhost:8000/ws/chat`
   - Send JSON messages
   - Receive real-time responses

## Getting Started

### 1. Start the Backend Server
```powershell
python run_backend.py
```

Output should show:
```
✅ Supabase connection successful
✅ Models loaded
✅ Bedrock client initialized
✅ Scheduler started
Uvicorn running on http://0.0.0.0:8000
```

### 2. Option A: Web UI
- Open browser: `http://localhost:8000/chatbot_ui.html`
- Or serve locally: `python -m http.server 8000`
- Then visit: `http://localhost:8000/chatbot_ui.html`

### 3. Option B: Python CLI
```bash
pip install websockets
python chatbot_client.py
```

Then interact:
```
👤 You: What is the current congestion status?
🤖 Assistant: Based on the latest predictions...

👤 You: /get_predictions
📈 PREDICTIONS: 596 items
   Preview: {...}

👤 You: /exit
```

### 4. Option C: PowerShell WebSocket
```powershell
$ws = New-Object System.Net.WebSockets.ClientWebSocket
$cts = New-Object System.Threading.CancellationTokenSource
$uri = New-Object System.Uri("ws://localhost:8000/ws/chat")
$ws.ConnectAsync($uri, $cts.Token).GetAwaiter().GetResult()

# Send message
$json = @{type="message"; message="What's the current status?"} | ConvertTo-Json
$bytes = [System.Text.Encoding]::UTF8.GetBytes($json)
$ws.SendAsync([System.ArraySegment[byte]]$bytes, "Text", $true, $cts.Token).GetAwaiter().GetResult()

# Receive response
$buffer = New-Object byte[] 1024
$result = $ws.ReceiveAsync([System.ArraySegment[byte]]$buffer, $cts.Token).GetAwaiter().GetResult()
$response = [System.Text.Encoding]::UTF8.GetString($buffer, 0, $result.Count)
$response | ConvertFrom-Json
```

## Message Types

### 1. Chat Message
Send a question to the AI assistant:
```json
{
  "type": "message",
  "message": "What is the congestion at station P0249?",
  "timestamp": "2026-02-01T10:30:00Z"
}
```

Response:
```json
{
  "type": "message",
  "sender": "assistant",
  "message": "Based on current data...",
  "context_used": ["predictions", "alerts"],
  "timestamp": "2026-02-01T10:30:05Z"
}
```

### 2. Commands
Get real-time data:
```json
{
  "type": "command",
  "command": "get_predictions",
  "timestamp": "2026-02-01T10:30:00Z"
}
```

Available commands:
- `get_predictions` - Latest congestion predictions
- `get_uptime` - Battery uptime status
- `get_alerts` - Current critical alerts
- `trigger_predictions` - Manually trigger predictions

Response:
```json
{
  "type": "data",
  "data_type": "predictions",
  "count": 596,
  "preview": [{ ... }],
  "timestamp": "2026-02-01T10:30:05Z"
}
```

### 3. Real-time Alerts
Server broadcasts alerts to all connected clients:
```json
{
  "type": "alert",
  "data": {
    "alert_id": "CONG_P0249_...",
    "station_id": "P0249",
    "type": "CONGESTION",
    "risk_level": "CRITICAL",
    "message": "CRITICAL congestion predicted at P0249",
    "predicted_congestion": 0.95,
    "recommended_action": "Redirect drivers to alternative stations"
  },
  "timestamp": "2026-02-01T10:30:05Z"
}
```

## Features

### Context-Aware Responses
The AI assistant automatically includes relevant data when answering:

```
👤 You: What about battery 5?
🤖 Assistant: Based on the latest monitoring data...
   📊 Used context: uptime
```

### Quick Command Buttons (Web UI)
- 📊 **Predictions** - Get latest congestion forecasts
- 🔋 **Uptime** - Check battery status
- 🚨 **Alerts** - View critical alerts
- ⚡ **Trigger** - Force predictions to run now

### Real-time Updates
- Alerts broadcast to all connected clients
- Predictions refresh every 10 minutes automatically
- Battery status updates in real-time

## Example Conversations

### Example 1: Station Congestion
```
👤 You: Is station Downtown_Hub_A congested?
🤖 Assistant: Station Downtown_Hub_A currently shows moderate-to-high congestion with 
predicted swap_rate of 8.5/hour and 12 vehicles queued. Recommend redirecting incoming 
traffic to nearby stations. Current available inventory is 8 units.
📊 Used context: predictions
```

### Example 2: Battery Status
```
👤 You: What's the battery situation?
🤖 Assistant: Currently monitoring 10,668 devices. 3 devices are at critical SOC levels 
(<20%):
- BATT_002: 15.3% (CRITICAL)
- BATT_007: 18.5% (HIGH)
- BATT_014: 22.1% (HIGH)

Recommend immediate charging or swap for these devices.
📊 Used context: uptime
```

### Example 3: Getting Data
```
👤 You: /predictions
📈 PREDICTIONS: 596 items
   Preview: {
     "station_id": "P0249",
     "predicted_congestion": 0.72,
     "risk_level": "HIGH",
     "recommended_action": "..."
   }
```

## Performance Tips

1. **Batch Messages**: Send commands for data instead of asking multiple times
2. **Use Commands**: Use `/get_*` commands for raw data, natural language for analysis
3. **Web UI**: Best performance on desktop; mobile works but with reduced UI
4. **Python Client**: Good for automation; use in scripts

## Troubleshooting

### Connection Refused
```
❌ Connection failed: [Errno 111] Connection refused
```
Solution: Ensure backend is running: `python run_backend.py`

### No Responses
Check if server is processing:
```powershell
# Check server logs for errors
# Verify Bedrock credentials are configured
```

### Slow Responses
- First request is slower (model warmup)
- Subsequent requests should be <1s
- Check server CPU/memory usage

## Advanced Usage

### Running Multiple Clients
```bash
# Terminal 1
python chatbot_client.py

# Terminal 2
python chatbot_client.py

# Both receive real-time alerts simultaneously
```

### Integrating with Frontend
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/chat');

ws.onopen = () => {
  ws.send(JSON.stringify({
    type: 'message',
    message: 'Hello!'
  }));
};

ws.onmessage = (event) => {
  const msg = JSON.parse(event.data);
  if (msg.type === 'alert') {
    // Handle alert
  }
};
```

### Custom Commands
Modify `backend_server.py` to add custom commands:
```python
elif command == "custom_command":
    # Your logic here
    await websocket.send_json({
        "type": "data",
        "custom_field": value
    })
```

## API Reference

### WebSocket Endpoint
- **URL**: `ws://localhost:8000/ws/chat`
- **Protocol**: JSON over WebSocket
- **Connection**: Auto-reconnect on disconnect
- **Max Connections**: Unlimited

### Server Events
- `system` - Server system messages
- `message` - AI assistant responses
- `typing` - Typing indicator
- `data` - Query results
- `alert` - Real-time alerts

### Broadcast Alerts
All connected clients receive alerts automatically when:
- CRITICAL congestion predicted
- Battery uptime drops below threshold
- System issues detected

## Next Steps

1. ✅ Start the backend server
2. ✅ Open chatbot UI or run Python client
3. ✅ Ask questions about your operations
4. ✅ Monitor real-time alerts
5. ✅ Integrate with your frontend/mobile app

For detailed API documentation, see `BACKEND_API.md`
For PowerShell commands, see `COMPLETE_API_COMMANDS.ps1`
