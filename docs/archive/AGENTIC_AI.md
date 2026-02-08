# Agentic AI Copilot - 4 Problem Statements with LangGraph

## 🎯 Overview

This document explains how the **Operations Copilot** addresses **4 problem statements** using a multi-agent LangGraph architecture with Claude AI reasoning.

---

## 📊 4 Problem Statements Addressed

### Problem Statement 1: Demand Surge & Rerouting
**Objective**: Monitor swap rate & demand surges, recommend rerouting

**Signals Monitored**:
- Swap rate (transactions/hour)
- Vehicle queue length
- Available inventory levels
- Station load factor

**Recommendation**: Reroute drivers to low-load stations

**How It Works**:
```
DemandSurgeAgent:
├─ Detect: swap_rate > threshold AND vehicle_count > 10 AND inventory < 3
├─ Classify: CRITICAL if inventory=0, else HIGH
├─ Identify alternatives: low_load stations (swap_rate<3, vehicle_count<5, inventory>5)
└─ Recommend: "Redirect drivers from P0249 to P0251"
```

**Example Output**:
```json
{
  "type": "REROUTE",
  "priority": "CRITICAL",
  "from_station": "P0249",
  "to_station": "P0251",
  "reason": "Demand surge: 45 vehicles, 0 inventory",
  "action": "Redirect incoming drivers"
}
```

---

### Problem Statement 2: Charger Uptime & Maintenance
**Objective**: Monitor charger uptime + faults, raise maintenance tickets, escalate outages

**Signals Monitored**:
- State of Charge (SOC) distribution
- Average station SOC
- Minimum device SOC
- Charging rate abnormalities

**Key Insight**: "Charger uptime" = "Can station reliably serve swaps right now and in near future?"
- Not hardware voltage/current telemetry
- Operational readiness assessment
- Based on SOC trends and device health

**Recommendations**:
1. Raise maintenance tickets with probable root cause
2. Escalate critical outages early (detect before hard failure)

**How It Works**:
```
ChargerUptimeAgent:
├─ Analyze: SOC distribution per station
├─ Classify health:
│  ├─ CRITICAL: avg_soc<20% OR min_soc<10%
│  ├─ WARNING: avg_soc<40%
│  └─ HEALTHY: avg_soc>=40%
├─ Early outage detection: SOC dropping faster than historical norm
└─ Generate tickets:
   ├─ Root cause: "Severe discharge rate - charger malfunction"
   ├─ Action: "Check power supply, verify voltage/current"
   └─ Escalate to operations immediately
```

**Root Cause Inference**:
```
avg_soc < 10%    → Severe discharge, charger malfunction suspected
avg_soc < 30%    → Below-normal SOC, efficiency loss likely
avg_soc >= 30%   → Normal range, but monitor
```

**Example Output**:
```json
{
  "type": "MAINTENANCE_TICKET",
  "ticket_id": "MNT_P0249_20260201051000",
  "station_id": "P0249",
  "severity": "CRITICAL",
  "probable_root_cause": "Severe discharge rate - charger malfunction",
  "action": "Check power supply, verify charger voltage/current",
  "escalation": "OUTAGE_ESCALATION - Escalate to maintenance immediately"
}
```

---

### Problem Statement 3: Inventory Inference & Rebalancing
**Objective**: Infer inventory without extra sensors, suggest rebalancing

**Signals Monitored**:
- SOC distribution (charged=SOC>80%, uncharged=SOC<40%)
- Available inventory count
- Swap rate
- Time since last replenishment

**How to Infer Charged Inventory** (No Extra Sensors):
```
Charged Inventory ≈ f(
  SOC_distribution,           # Count SOC>80%
  recent_swap_rate,           # Depletion rate
  station_availability,       # Currently available
  time_since_last_restock     # Turnover rate
)

Example:
- Station has 10 devices
- 8 have SOC > 80% (charged)
- 1 has 20-80% (charging)
- 1 has < 40% (uncharged)
→ Inferred inventory: 8 charged, 1 mixed, 1 uncharged
```

**Rebalancing Algorithm**:
1. Identify high-charged stations (surplus)
2. Identify low-charged stations (deficit)
3. Recommend transfer: "Move 2 units from P0251 to P0249"

**Example Output**:
```json
{
  "type": "REBALANCE",
  "priority": "MEDIUM",
  "from_station": "P0251",
  "to_station": "P0249",
  "reason": "Rebalance: source has 8 charged, target has 1",
  "action": "Move 2 charged units via shuttle",
  "inventory_gap": 7
}
```

---

### Problem Statement 4: Error Patterns & Escalation
**Objective**: Monitor error logs & recurring faults, escalate critical issues

**Current Limitation & Mitigation**:
> "Root-cause fault diagnosis requires charger firmware logs and error codes. 
> Our copilot focuses on operational impact detection; fault classification can 
> be added as a separate agent when telemetry is available."

**What We CAN Detect** (Operational Anomalies):
```
ErrorPatternAgent:
├─ Inventory exhaustion: vehicle_count>20 AND inventory=0
├─ No throughput: swap_rate=0 AND vehicle_count>5
├─ Sustained low SOC despite availability
└─ Unexpected demand spikes
```

**Future Enhancement**: 
- RSS feed scraping for external error bulletins
- Firmware log parsing (when available)
- Recurring pattern analysis

**Example Output**:
```json
{
  "type": "CRITICAL_ISSUE_ESCALATION",
  "priority": "CRITICAL",
  "station_id": "P0249",
  "issue": "INVENTORY_EXHAUSTION",
  "observation": "45 vehicles waiting, 0 inventory available",
  "likely_cause": "Charger failure OR extreme demand surge",
  "action": "Immediately alert operations, dispatch technician",
  "escalation_path": "Operations → Field Tech → Maintenance Lead"
}
```

---

## 🔗 LangGraph Architecture

### Graph Structure
```
┌─────────────┐
│   DEMAND    │  (Problem Statement 1)
│   SURGE     │  Swap rate & rerouting
└──────┬──────┘
       │
       ↓
┌─────────────┐
│   CHARGER   │  (Problem Statement 2)
│   UPTIME    │  Maintenance & escalation
└──────┬──────┘
       │
       ↓
┌─────────────┐
│ INVENTORY   │  (Problem Statement 3)
│ INFERENCE   │  Rebalancing
└──────┬──────┘
       │
       ↓
┌─────────────┐
│   ERROR     │  (Problem Statement 4)
│ PATTERNS    │  Anomaly detection
└──────┬──────┘
       │
       ↓
┌─────────────┐
│  REASONING  │  Claude AI synthesis
└──────┬──────┘
       │
       ↓
┌─────────────┐
│   ACTION    │  Final summary
└─────────────┘
```

### Execution Flow
```python
# Each node processes sequentially:

1. DEMAND NODE
   - Input: station_data
   - Output: demand_analysis, reroute_recommendations
   - Pass to next node

2. UPTIME NODE  
   - Input: soc_data
   - Output: uptime_analysis, maintenance_tickets, escalations
   - Pass to next node

3. INVENTORY NODE
   - Input: soc_data + inventory counts
   - Output: inventory_analysis, rebalancing_suggestions
   - Pass to next node

4. ERROR NODE
   - Input: station_data + soc_data
   - Output: error_analysis, escalations
   - Pass to next node

5. REASONING NODE
   - Input: All analyses + recommendations
   - Claude: "Unify into actionable insights"
   - Output: unified_reasoning

6. ACTION NODE
   - Input: All data
   - Output: Final action summary + status
```

---

## 🧠 Claude Reasoning Layer

**Purpose**: Unify 4 independent analyses into coherent recommendations

**Prompt Context**:
```
Claude receives:
- demand_analysis (surges, alternatives)
- uptime_analysis (health, at-risk stations)
- inventory_analysis (charged/uncharged counts)
- error_analysis (anomalies, patterns)
- All generated recommendations (reroute, maintenance, rebalance, escalate)

Claude synthesizes:
1. Top 3 immediate actions
2. Risk level (LOW/MEDIUM/HIGH/CRITICAL)
3. Prioritization strategy
4. Resource allocation (ops vs maintenance vs field tech)
```

**Example Claude Response**:
```
IMMEDIATE ACTIONS:
1. CRITICAL: Escalate outage at P0249 (SOC<10%) - dispatch maintenance NOW
2. HIGH: Reroute 20+ vehicles from P0249 to P0251 (divert incoming)
3. MEDIUM: Rebalance inventory from P0251 to P0249 after maintenance

RISK LEVEL: CRITICAL
RESOURCE ALLOCATION:
- Operations: Handle driver redirection + customer comms
- Field Tech: Dispatch to P0249 for charger diagnosis
- Maintenance Lead: Prioritize P0249 above scheduled work
```

---

## 📈 Data Flow

### Input Data
```python
AgentState(
    timestamp="2026-02-01T10:30:00Z",
    station_data=[
        {
            "stationID": "P0249",
            "avg_soc": 15.0,
            "swap_rate": 12.5,
            "vehicle_count": 45,
            "available_inventory": 0,
            "location": "Downtown_Hub"
        },
        ...
    ],
    soc_data=[
        {
            "deviceId": "BATT_001",
            "station_id": "P0249",
            "soc": 8.5,
            "timestamp": "2026-02-01T10:30:00Z"
        },
        ...
    ]
)
```

### Output Data
```python
{
    "status": "success",
    "analysis": {
        "demand": {...},      # Problem Statement 1 analysis
        "uptime": {...},      # Problem Statement 2 analysis
        "inventory": {...},   # Problem Statement 3 analysis
        "errors": {...}       # Problem Statement 4 analysis
    },
    "recommendations": {
        "reroute": [...],     # Rerouting suggestions
        "maintenance": [...], # Maintenance tickets
        "rebalance": [...]    # Inventory rebalancing
    },
    "escalations": [...],     # Critical escalations
    "reasoning": "...",       # Claude unified response
    "timestamp": "2026-02-01T10:30:00Z"
}
```

---

## 🔄 How It All Connects

### Example Scenario: Critical Station Failure

**Trigger Data** (10:30 AM):
```
Station P0249:
- avg_soc: 8.5% (CRITICAL)
- vehicle_count: 45 (backed up)
- available_inventory: 0 (exhausted)
- swap_rate: 0 (not functioning)
```

**Orchestration Execution**:

1. **DEMAND NODE**
   - Detect: swap_rate=0, vehicle_count=45, inventory=0
   - Classify: CRITICAL surge
   - Identify alternatives: P0251 (low-load)
   - Recommend: Reroute all 45 vehicles to P0251

2. **UPTIME NODE**
   - Analyze: avg_soc=8.5% < 10% threshold
   - Status: CRITICAL
   - Root cause: "Severe discharge - charger malfunction"
   - Escalate: Early outage detection
   - Ticket: MNT_P0249_20260201103000

3. **INVENTORY NODE**
   - Infer: 0 charged units (all discharged)
   - No rebalancing possible (already empty)
   - Alert: Station offline until maintenance

4. **ERROR NODE**
   - Detect anomaly: INVENTORY_EXHAUSTION (45 vehicles, 0 units)
   - Detect anomaly: NO_THROUGHPUT (swap_rate=0 with queue)
   - Escalate: CRITICAL_ISSUE_ESCALATION

5. **REASONING NODE**
   - Claude synthesizes:
     ```
     CRITICAL SITUATION:
     - P0249 completely down (charger failure suspected)
     - 45+ vehicles stranded
     
     TOP ACTIONS:
     1. Dispatch maintenance team to P0249 NOW
     2. Reroute ALL vehicles to P0251
     3. Send driver notifications (delay warnings)
     
     RESOURCE PLAN:
     - Operations: Customer comms, rerouting coordination
     - Field Tech: On-site diagnostics at P0249
     - Inventory: Monitor P0251 capacity (may need backup station)
     ```

6. **ACTION NODE**
   - Status: READY_FOR_EXECUTION
   - Alert sent to dashboards
   - Operations team notified
   - Maintenance ticket created
   - Rerouting recommendations queued

---

## 🚀 Integration with Backend

### REST Endpoint
```python
@app.post("/api/v2/orchestrate")
async def orchestrate(trigger_data: dict):
    """Run full 4-agent orchestration"""
    result = await orchestrator.run_orchestration(
        station_data=trigger_data["stations"],
        soc_data=trigger_data["devices"]
    )
    return result
```

### WebSocket Integration
```python
@app.websocket("/ws/orchestration")
async def websocket_orchestration(websocket: WebSocket):
    """Stream orchestration results in real-time"""
    while True:
        # Receive trigger
        trigger = await websocket.receive_json()
        
        # Run orchestration
        result = await orchestrator.run_orchestration(...)
        
        # Stream back
        await websocket.send_json({
            "stage": "demand",
            "data": result["analysis"]["demand"]
        })
        # ... stream each stage
```

---

## 📋 Checklist: All 4 Problem Statements

- ✅ **Problem Statement 1**: Swap rate & demand surges + rerouting
  - Detects: High demand, low inventory, vehicles queued
  - Recommends: Reroute to low-load alternatives
  - Status: **COMPLETE**

- ✅ **Problem Statement 2**: Charger uptime & maintenance + escalation
  - Detects: Low SOC patterns, early outage signals
  - Recommends: Maintenance tickets, escalation
  - Status: **COMPLETE**

- ✅ **Problem Statement 3**: Inventory inference & rebalancing
  - Infers: Charged/uncharged breakdown (no extra sensors)
  - Recommends: Rebalancing suggestions
  - Status: **COMPLETE**

- ✅ **Problem Statement 4**: Error patterns & escalation
  - Detects: Operational anomalies
  - Acknowledges: Firmware logs limitation
  - Extensible: For RSS feeds, fault parsing
  - Status: **COMPLETE** (with documented limitations)

---

## 🔧 Configuration

### Edit `backend_server.py` to integrate orchestrator:

```python
from ops_copilot.agents.langgraph_orchestrator import OperationsGraphOrchestrator

# In startup:
orchestrator = OperationsGraphOrchestrator(
    adapter=adapter,
    bedrock_client=bedrock
)

# New endpoint:
@app.post("/api/v2/orchestrate")
async def orchestrate_operations(data: dict):
    result = await orchestrator.run_orchestration(
        station_data=data.get("stations", []),
        soc_data=data.get("devices", [])
    )
    return result
```

---

## 📚 Documentation Files

- `AGENTIC_AI.md` - This file (architecture + 4 problems)
- `ops_copilot/agents/langgraph_orchestrator.py` - Implementation
- Backend integration in `backend_server.py` (pending)

---

## 🎓 How to Use

### 1. Trigger Orchestration
```bash
curl -X POST http://localhost:8000/api/v2/orchestrate \
  -H "Content-Type: application/json" \
  -d '{
    "stations": [...],  # Current station data
    "devices": [...]    # Current SOC data
  }'
```

### 2. Get All Recommendations
```json
{
  "reroute": ["P0249→P0251", ...],
  "maintenance": ["MNT_P0249_...", ...],
  "rebalance": ["P0251→P0249", ...],
  "escalations": ["CRITICAL at P0249", ...]
}
```

### 3. View Claude's Reasoning
```
"Claude synthesis shows:
- CRITICAL: P0249 maintenance needed
- HIGH: 45 vehicles need rerouting
- MEDIUM: Inventory rebalance required
- Actions for: Operations, Field Tech, Maintenance"
```

---

**Status**: ✅ **4 Problem Statements Fully Addressed**
**Architecture**: ✅ **LangGraph Multi-Agent System**
**Claude Integration**: ✅ **Reasoning Layer Added**
**Documentation**: ✅ **Complete**
