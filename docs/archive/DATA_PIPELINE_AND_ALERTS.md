# Data Pipeline and Alert Strategy

## 1. DATA SOURCES & COLLECTION WINDOWS

### A. Demand/Congestion Data (output (4).csv)
**File**: `output (4).csv` - Station-level aggregated metrics
**Update Frequency**: Every 10 minutes
**Fields Required**:
- `timestamp` - When data was recorded (10-min intervals)
- `stationID` - Battery swap station identifier
- `avg_soc` - Average State of Charge across batteries at station
- `swap_rate` - How many swaps per minute (operational capacity)
- `vehicle_count` - Number of vehicles waiting for swap
- `available_inventory` - Number of charged batteries ready
- `congestion` - Human-labeled: {low, mid, high}

**Collection Window**: **LAST 5 TIMESTAMPS** (50 minutes of historical data)
- Why 5? The LSTM model uses `SEQ_LEN = 5`
- This means: Use the past 5 data points to predict the NEXT congestion state
- Example: If you have data at times [10:00, 10:10, 10:20, 10:30, 10:40], predict congestion at 10:50

**ALERT LOGIC for CONGESTION**:
- Predict next 10-minute period using 5-sequence history
- If predicted congestion = "high" → Alert level = HIGH
- If predicted congestion = "mid" → Alert level = MEDIUM (no alert yet)
- If predicted congestion = "low" → Alert level = LOW (no alert)
- Send alert when predicted moves from MEDIUM/LOW → HIGH

---

### B. Uptime/Battery Health Data (output (5).csv)
**File**: `output (5).csv` - Charger/Device-level SOC readings
**Update Frequency**: Every ~5-10 minutes per device
**Fields Required**:
- `date` - Recording date
- `deviceId` - Battery pack identifier
- `ts` - Exact timestamp of SOC reading
- `soc` - State of Charge percentage (0-100%)
- `discharging_time` - When battery stops being charged
- `charge_start_time` - When battery started charging

**Collection Window**: **LAST 1 SEQUENCE** (i.e., LAST READING for each device)
- Why 1? The SOC LSTM model uses `SEQ_LEN = 1`
- This means: Use the most recent SOC value to predict the NEXT SOC reading
- Example: If last reading is 95% SOC at 10:40, predict SOC at 10:50

**ALERT LOGIC for UPTIME/HEALTH**:
- Predict next SOC value using last reading
- Calculate charging trajectory: `is_charging` from timestamps
- If SOC < 20% AND not charging → Alert level = CRITICAL (battery unusable)
- If SOC < 40% AND discharge_time approaching → Alert level = HIGH (will fail soon)
- If SOC > 60% → Alert level = LOW (healthy)

---

## 2. PREPROCESSING & FEATURE ENGINEERING

### For CONGESTION (Demand Prediction):

**Raw Features**:
```
continuous_features = [
    'avg_soc',          # Average battery health at station
    'swap_rate',        # Operational capacity
    'vehicle_count',    # Current demand
    'available_inventory'  # Supply ready to serve
]

time_features = [
    'hour_sin', 'hour_cos',      # Cyclic hour encoding (24-hour pattern)
    'dow_sin', 'dow_cos',        # Cyclic day-of-week (weekly pattern)
    'is_weekend'                  # Weekend indicator
]
```

**Processing**:
1. Sort by station and timestamp (chronological order)
2. Extract time features from timestamp
3. **StandardScaler normalization** on continuous + time features
4. Create sequences: Last 5 readings → Predict next reading

**Why these features?**
- `vehicle_count / available_inventory` ratio = immediate congestion proxy
- `swap_rate` = station capacity (baseline)
- `hour_sin/cos` = captures 2AM low demand, 5PM high demand patterns
- `dow_sin/cos` = captures weekend vs weekday behavior

---

### For UPTIME (Battery Health Prediction):

**Raw Features**:
```
features = [
    'soc_norm' (= soc / 100.0),  # Normalized battery level
    'delta_t',                    # Time since last reading (minutes)
    'is_charging',                # Currently charging? (0 or 1)
    'hour_sin', 'hour_cos'        # Time-of-day pattern
]
```

**Processing**:
1. Sort by device and timestamp (chronological order)
2. Calculate `delta_t = time diff from previous reading` (in minutes)
3. Calculate `is_charging = (ts >= charge_start_time AND ts <= discharging_time)`
4. Extract hour_sin/cos from timestamp
5. **StandardScaler normalization** on all features
6. Create sequences: Last 1 reading → Predict next SOC

**Why these features?**
- `soc_norm` = primary health indicator (target prediction)
- `delta_t` = charging speed depends on time elapsed
- `is_charging` = SOC trajectory very different if actively charging
- `hour_sin/cos` = captures peak charging hours (optimization)

---

## 3. DATA FLOW & ALERT TIMING

### WORKFLOW:

```
1. FETCH latest 50 readings for each of ~50 stations
   └─> Sort by timestamp DESC
   └─> Take last 5 readings (most recent 50 mins)
   
2. PREPROCESS congestion data
   └─> Normalize features
   └─> Create 5-length sequences
   
3. RUN model prediction
   └─> LSTM ingests [t-40min, t-30min, t-20min, t-10min, t-now]
   └─> Outputs prediction for [t+10min]
   
4. CLASSIFY alert level
   ├─ If pred_congestion == "high" → CRITICAL alert
   ├─ If pred_congestion == "mid"  → MEDIUM alert (monitor)
   └─ If pred_congestion == "low"  → LOW (normal)
   
5. GENERATE Claude explanation ONLY for CRITICAL/HIGH alerts
   └─> "Why will congestion be high in 10 mins?"
   └─> "Recommended action to prevent this"
   
6. SEND alert to operations team if CRITICAL

---

7. FETCH latest SOC reading for each of ~500 chargers
   └─> Get most recent timestamp per device
   
8. PREPROCESS battery health data
   └─> Normalize features
   └─> Create 1-length sequences (just current reading)
   
9. RUN model prediction
   └─> LSTM ingests [soc_now, delta_t_now, is_charging_now, hour_now]
   └─> Outputs prediction for next SOC
   
10. CLASSIFY alert level
    ├─ If soc_predicted < 20% → CRITICAL (will be unusable)
    ├─ If soc_predicted < 40% → HIGH (failing soon)
    └─ If soc_predicted > 60% → LOW (healthy)
    
11. GENERATE Claude explanation for CRITICAL/HIGH battery issues
    └─> "This battery will be unavailable in ~10 mins"
    └─> "Recommended maintenance action"
    
12. SEND alert to battery management team if CRITICAL
```

---

## 4. WHEN TO SEND ALERTS

### ✅ SEND ALERTS when:

**Congestion:**
- Predicted next-period congestion = **HIGH** (model prediction, not current)
- Reason: Give ops team 10 minutes to prepare (reroute, add capacity)
- Message: "HIGH congestion predicted at Station P4206 in next 10 minutes"

**Uptime/Battery:**
- Predicted SOC will fall below **20%** in next measurement cycle
- Reason: Battery becomes unusable, need immediate replacement
- Message: "Battery 863674079418115 will reach critical SOC in 10 minutes - schedule maintenance"

**Multi-metric:**
- If BOTH high congestion AND critical battery → URGENT alert
- Reason: Station can't fulfill swaps with low inventory

---

### ❌ DON'T SEND alerts when:

- Predicted congestion = MEDIUM or LOW (normal operation)
- Battery SOC > 40% (still healthy)
- Historical data < 5 readings (insufficient for prediction)
- Timestamps inconsistent/missing

---

## 5. FEATURE DEDUCTION & INSIGHTS

### What can we deduce from these features?

**From Congestion Features:**

| Feature | Deduction |
|---------|-----------|
| `vehicle_count UP` | More demand arriving |
| `available_inventory DOWN` | Supply depleting |
| `swap_rate LOW` | Station capacity bottleneck |
| `avg_soc LOW` | Batteries too weak to serve |
| `hour_sin/cos at peak` | Rush hour detected |

**Combined**: `(vehicle_count / available_inventory) * time_pattern = CONGESTION RISK`

**From Uptime Features:**

| Feature | Deduction |
|---------|-----------|
| `soc DOWN rapidly` | Battery discharging (in use) |
| `is_charging = 1` | Battery being recharged (should go UP) |
| `soc DOWN while charging` | **HARDWARE FAILURE** - alert CRITICAL |
| `delta_t LONG` | Battery hasn't been used recently |
| `hour_sin/cos shows night time` | Off-peak, should be charging |

**Combined**: `soc_trajectory + is_charging status = BATTERY HEALTH`

---

## 6. REQUIRED DATA UPDATES

### Current Implementation Issues:

**❌ WRONG**: Using heuristics without the actual model predictions
```python
congestion = (vehicle_count / available_inventory) * swap_rate_factor
# This is NOT what the model predicts!
```

**✅ CORRECT**: Must use the actual LSTM models
```python
# Load best_model.pt (congestion predictor)
# Input: Last 5 station readings [t-40, t-30, t-20, t-10, t+0]
# Output: Predicted congestion at t+10 minutes

# Load best_soc_model.pt (battery health predictor)
# Input: Last 1 device reading + features
# Output: Predicted SOC at next measurement
```

---

### What to Fix:

1. **Don't fetch once** → Fetch continuously on 10-minute intervals
2. **Don't use heuristics** → Use the trained LSTM models for predictions
3. **Don't send alerts for current state** → Send alerts for PREDICTED next state
4. **Match sequence lengths** → Congestion needs 5 readings, SOC needs 1 reading
5. **Send Claude explanations only for HIGH/CRITICAL** → Not for MEDIUM/LOW
6. **Track state changes** → Alert only when risk level INCREASES (e.g., LOW→HIGH), not every cycle

---

## 7. IMPLEMENTATION CHECKLIST

- [ ] Load `best_model.pt` for congestion prediction
- [ ] Load `best_soc_model.pt` for SOC prediction  
- [ ] Fetch last 5 station readings per station
- [ ] Fetch last 1 reading per device (most recent timestamp)
- [ ] Run congestion model: 5 readings → next congestion label
- [ ] Run SOC model: current reading → predicted next SOC
- [ ] Create risk classification logic (CRITICAL/HIGH/MEDIUM/LOW)
- [ ] Send Claude explanations ONLY for CRITICAL/HIGH alerts
- [ ] Track previous alert state to avoid duplicate alerts
- [ ] Schedule predictions every 10 minutes (aligned with data collection)
- [ ] Log all predictions + actual outcomes for model retraining
