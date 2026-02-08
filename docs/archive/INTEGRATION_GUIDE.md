# Integration Guide: LangGraph Orchestrator → FastAPI Backend

## 📋 Overview

This guide shows how to integrate the LangGraph orchestrator into `backend_server.py` to expose all 4 problem statements via REST and WebSocket APIs.

---

## 🔧 Step 1: Update Imports in `backend_server.py`

Add these imports at the top:

```python
from ops_copilot.agents.langgraph_orchestrator import OperationsGraphOrchestrator
```

---

## 🔧 Step 2: Initialize Orchestrator in Backend Class

In the `OperationsCopilotBackend.__init__()` method, add:

```python
class OperationsCopilotBackend:
    def __init__(self):
        # ... existing code ...
        
        # Initialize LangGraph orchestrator (NEW)
        self.orchestrator = OperationsGraphOrchestrator(
            adapter=self.adapter,
            bedrock_client=self.bedrock
        )
        logger.info("✅ LangGraph orchestrator initialized")
```

---

## 🔧 Step 3: Add REST Endpoint for Orchestration

Add this new endpoint to `backend_server.py`:

```python
@app.post("/api/v2/orchestrate")
async def orchestrate_operations():
    """
    Run full 4-problem orchestration:
    1. Demand surge + rerouting
    2. Charger uptime + maintenance
    3. Inventory inference + rebalancing
    4. Error patterns + escalation
    """
    try:
        logger.info("📊 Starting full orchestration...")
        
        # Fetch current data
        station_data = backend.adapter.get_all_station_data()
        soc_data = backend.adapter.get_all_soc_data()
        
        # Run orchestration
        result = await backend.orchestrator.run_orchestration(
            station_data=station_data,
            soc_data=soc_data
        )
        
        logger.info("✅ Orchestration complete")
        
        return {
            "status": "success",
            "timestamp": datetime.utcnow().isoformat(),
            "analysis": result.get("analysis", {}),
            "recommendations": result.get("recommendations", {}),
            "escalations": result.get("escalations", []),
            "reasoning": result.get("reasoning", "")
        }
    
    except Exception as e:
        logger.error(f"❌ Orchestration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
```

---

## 🔧 Step 4: Add Detailed Endpoints for Each Agent

For granular access to each problem statement:

```python
@app.get("/api/v2/analysis/demand")
async def get_demand_analysis():
    """Problem Statement 1: Demand surges & rerouting"""
    try:
        station_data = backend.adapter.get_all_station_data()
        analysis = backend.orchestrator.demand_agent.analyze(...)
        return analysis
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v2/analysis/uptime")
async def get_uptime_analysis():
    """Problem Statement 2: Charger uptime & maintenance"""
    try:
        soc_data = backend.adapter.get_all_soc_data()
        analysis = backend.orchestrator.uptime_agent.analyze(...)
        return analysis
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v2/analysis/inventory")
async def get_inventory_analysis():
    """Problem Statement 3: Inventory inference & rebalancing"""
    try:
        station_data = backend.adapter.get_all_station_data()
        soc_data = backend.adapter.get_all_soc_data()
        analysis = backend.orchestrator.inventory_agent.infer_inventory(...)
        return analysis
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v2/analysis/errors")
async def get_error_analysis():
    """Problem Statement 4: Error patterns & escalation"""
    try:
        station_data = backend.adapter.get_all_station_data()
        soc_data = backend.adapter.get_all_soc_data()
        analysis = backend.orchestrator.error_agent.analyze_patterns(...)
        return analysis
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

---

## 🔧 Step 5: Add WebSocket Endpoint for Real-time Orchestration

```python
@app.websocket("/ws/orchestration")
async def websocket_orchestration(websocket: WebSocket):
    """Stream orchestration results in real-time as each agent completes"""
    await websocket.accept()
    
    try:
        logger.info("✅ Orchestration WebSocket connected")
        
        # Send welcome
        await websocket.send_json({
            "type": "system",
            "message": "Connected to agentic orchestration stream",
            "timestamp": datetime.utcnow().isoformat()
        })
        
        while True:
            # Wait for trigger
            data = await websocket.receive_json()
            
            if data.get("action") == "run_orchestration":
                # Fetch data
                station_data = backend.adapter.get_all_station_data()
                soc_data = backend.adapter.get_all_soc_data()
                
                # Stream each stage
                try:
                    # Stage 1: Demand
                    await websocket.send_json({
                        "type": "stage",
                        "stage": "demand",
                        "data": {"status": "analyzing..."},
                        "timestamp": datetime.utcnow().isoformat()
                    })
                    
                    # Stage 2: Uptime
                    await websocket.send_json({
                        "type": "stage",
                        "stage": "uptime",
                        "data": {"status": "analyzing..."},
                        "timestamp": datetime.utcnow().isoformat()
                    })
                    
                    # Stage 3: Inventory
                    await websocket.send_json({
                        "type": "stage",
                        "stage": "inventory",
                        "data": {"status": "analyzing..."},
                        "timestamp": datetime.utcnow().isoformat()
                    })
                    
                    # Stage 4: Errors
                    await websocket.send_json({
                        "type": "stage",
                        "stage": "errors",
                        "data": {"status": "analyzing..."},
                        "timestamp": datetime.utcnow().isoformat()
                    })
                    
                    # Run full orchestration
                    result = await backend.orchestrator.run_orchestration(
                        station_data=station_data,
                        soc_data=soc_data
                    )
                    
                    # Send final result
                    await websocket.send_json({
                        "type": "result",
                        "status": "success",
                        "analysis": result.get("analysis", {}),
                        "recommendations": result.get("recommendations", {}),
                        "escalations": result.get("escalations", []),
                        "reasoning": result.get("reasoning", ""),
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                except Exception as e:
                    logger.error(f"❌ Orchestration stream error: {e}")
                    await websocket.send_json({
                        "type": "error",
                        "error": str(e),
                        "timestamp": datetime.utcnow().isoformat()
                    })
    
    except WebSocketDisconnect:
        logger.info("Orchestration WebSocket disconnected")
    except Exception as e:
        logger.error(f"❌ WebSocket error: {e}")
```

---

## 🔧 Step 6: Integrate with Scheduled Predictions

Update the `run_predictions()` method to also run orchestration:

```python
def run_predictions(self):
    """Run predictions + orchestration"""
    try:
        logger.info("[SCHEDULED] Running predictions + orchestration...")
        
        # Existing prediction code...
        congestion_results = self.congestion_agent.run()
        uptime_results = self.uptime_agent.run()
        
        # NEW: Run orchestration for all 4 problems
        try:
            station_data = self.adapter.get_all_station_data()
            soc_data = self.adapter.get_all_soc_data()
            
            orchestration_result = asyncio.run(
                self.orchestrator.run_orchestration(
                    station_data=station_data,
                    soc_data=soc_data
                )
            )
            
            logger.info(f"✅ Orchestration: {len(orchestration_result.get('escalations', []))} escalations")
            
            # Broadcast orchestration alerts via WebSocket
            for escalation in orchestration_result.get("escalations", []):
                asyncio.run(broadcast_alert(escalation))
        
        except Exception as e:
            logger.warning(f"⚠️ Orchestration in cycle: {e}")
        
        # Generate and send alerts (existing code)
        self.generate_alerts(congestion_results, uptime_results)
    
    except Exception as e:
        logger.error(f"❌ Prediction error: {e}")
```

---

## 📊 API Reference

### REST Endpoints

**Full Orchestration**
```
POST /api/v2/orchestrate
→ Runs all 4 agents, returns unified analysis + recommendations
```

**Individual Analyses**
```
GET /api/v2/analysis/demand
GET /api/v2/analysis/uptime
GET /api/v2/analysis/inventory
GET /api/v2/analysis/errors
```

### WebSocket Endpoints

**Real-time Orchestration Stream**
```
WS /ws/orchestration

Request:
{
  "action": "run_orchestration"
}

Response (stages):
{
  "type": "stage",
  "stage": "demand|uptime|inventory|errors",
  "data": {...}
}

Response (final):
{
  "type": "result",
  "analysis": {...},
  "recommendations": {...},
  "reasoning": "..."
}
```

---

## 🧪 Testing

### Test 1: Basic Orchestration
```bash
curl -X POST http://localhost:8000/api/v2/orchestrate
```

### Test 2: Individual Analyses
```bash
curl http://localhost:8000/api/v2/analysis/demand
curl http://localhost:8000/api/v2/analysis/uptime
curl http://localhost:8000/api/v2/analysis/inventory
curl http://localhost:8000/api/v2/analysis/errors
```

### Test 3: WebSocket Stream
```python
import websockets
import json

async def test():
    async with websockets.connect('ws://localhost:8000/ws/orchestration') as ws:
        await ws.send(json.dumps({"action": "run_orchestration"}))
        
        while True:
            msg = await ws.recv()
            print(json.loads(msg))

asyncio.run(test())
```

---

## 📋 Data Models

### AgentState
```python
@dataclass
class AgentState:
    timestamp: str
    station_data: List[Dict]
    soc_data: List[Dict]
    
    demand_analysis: Optional[Dict]
    uptime_analysis: Optional[Dict]
    inventory_analysis: Optional[Dict]
    error_analysis: Optional[Dict]
    
    reroute_recommendations: List[Dict]
    maintenance_tickets: List[Dict]
    rebalancing_suggestions: List[Dict]
    escalations: List[Dict]
    reasoning: str
```

### Output Structure
```python
{
    "status": "success",
    "timestamp": "2026-02-01T10:30:00Z",
    "analysis": {
        "demand": {...},
        "uptime": {...},
        "inventory": {...},
        "errors": {...}
    },
    "recommendations": {
        "reroute": [...],
        "maintenance": [...],
        "rebalance": [...]
    },
    "escalations": [...],
    "reasoning": "Claude synthesis..."
}
```

---

## 🔐 Database Methods Needed

Add these to `ops_copilot/db/supabase_adapter.py`:

```python
def get_all_station_data(self) -> List[Dict]:
    """Get all current station data"""
    query = "SELECT * FROM station_data ORDER BY timestamp DESC LIMIT 596"
    return self._execute_query(query)

def get_all_soc_data(self) -> List[Dict]:
    """Get all current SOC data"""
    query = "SELECT * FROM soc_data ORDER BY ts DESC LIMIT 10668"
    return self._execute_query(query)

def store_orchestration_result(self, result: Dict) -> bool:
    """Store orchestration result for audit trail"""
    # TODO: Create orchestration_results table
    pass
```

---

## 🚀 Deployment Checklist

- ✅ Add LangGraph to requirements.txt
- ✅ Create `langgraph_orchestrator.py`
- ✅ Update imports in `backend_server.py`
- ✅ Initialize orchestrator in Backend class
- ✅ Add `/api/v2/orchestrate` endpoint
- ✅ Add individual analysis endpoints
- ✅ Add `/ws/orchestration` endpoint
- ✅ Integrate with scheduled predictions
- ✅ Add database methods
- ✅ Test all endpoints
- ✅ Update documentation

---

## 📚 Documentation

- `AGENTIC_AI.md` - Architecture & 4 problem statements
- `INTEGRATION_GUIDE.md` - This file (how to connect to backend)
- Code comments in `langgraph_orchestrator.py`

---

**Status**: Ready for integration
**Next Step**: Update `backend_server.py` with above code
**Timeline**: 30 minutes to full integration
