# Critical Analysis: What Was Wrong and How It's Fixed

## THE PROBLEM

You were correct to call me out. The system had **fundamental architectural flaws**:

### 1. **Using Heuristics Instead of Trained Models**
- ❌ **OLD**: `congestion = (vehicle_count / available_inventory) * swap_rate_factor * soc_factor`
  - This is a hand-coded guess, not what the model learned
  - Ignores time-of-day patterns (hour_sin/cos)
  - Ignores day-of-week patterns (dow_sin/cos)
  - Misses 5-step temporal dependencies

- ✅ **NEW**: Uses trained LSTM from `best_model.pt`
  - Model learned from real historical data
  - Captures 50-minute trends (5 × 10-min readings)
  - Encodes station and location embeddings
  - Predicts actual next congestion label: `{low, mid, high}`

---

### 2. **Wrong Data Windows**

#### **For Congestion/Demand:**
- ❌ **OLD**: Analyzed just last 1 reading
- ✅ **NEW**: Uses last 5 readings (50 minutes of history)
  - Why? LSTM model trained with `SEQ_LEN = 5`
  - Input: readings at [t-40, t-30, t-20, t-10, t+0] minutes
  - Output: prediction for t+10 minutes

#### **For Battery Health:**
- ❌ **OLD**: Aggregated 100+ SOC samples, calculated "uptime percentage"
  - This was measuring historical health, not predicting failure
- ✅ **NEW**: Uses last 1-2 readings
  - Why? LSTM model trained with `SEQ_LEN = 1`
  - Input: current reading + features (time, charging status)
  - Output: predicted SOC at next measurement cycle

---

### 3. **Wrong Alert Logic**

#### **Congestion Alerts:**
- ❌ **OLD**: Sent alerts based on **current** congestion score
  - "Congestion is high RIGHT NOW" (too late to prevent)
- ✅ **NEW**: Sends alerts for **predicted next period** congestion
  - "Congestion WILL BE high in 10 minutes" (time to prepare)
  - Ops team gets ~10 minutes notice to: reroute, add capacity, manage queue

#### **Battery Health Alerts:**
- ❌ **OLD**: "80% of batteries are usable (SOC > 20%)" (meaningless stat)
- ✅ **NEW**: "This specific battery will drop below 20% in next 10 mins"
  - Actionable: Schedule maintenance for that specific charger
  - Triggers when **predicted SOC < 20%**, not current

---

### 4. **Missing Features**

#### **What the notebooks show you MUST include:**

**Congestion Model Needs:**
```python
continuous_features = [
    'avg_soc',              # Battery health at station
    'swap_rate',            # Capacity (swaps/hour)
    'vehicle_count',        # Demand
    'available_inventory'   # Supply
]

time_features = [
    'hour_sin', 'hour_cos',      # 24-hour pattern (rush hours)
    'dow_sin', 'dow_cos',        # Weekly pattern (weekday vs weekend)
    'is_weekend'                  # Binary weekend indicator
]

# Normalized together via StandardScaler
```

**SOC Model Needs:**
```python
features = [
    'soc_norm',          # Current battery level (0-1)
    'delta_t',           # Minutes since last reading
    'is_charging',       # 0 or 1 (affects SOC trajectory)
    'hour_sin', 'hour_cos'  # Time-of-day (peak charging hours)
]

# Normalized together via StandardScaler
```

---

## THE SOLUTION

### **New File: `ops_copilot/agents/lstm_agents.py`**

Implements two proper LSTM-based agents:

#### **1. SimpleCongestionAgent**
```python
# Input: Last 5 station readings (50 minutes history)
# Features: avg_soc, swap_rate, vehicle_count, available_inventory
#          + hour_sin/cos, dow_sin/cos, is_weekend
# Preprocessing: StandardScaler normalization
# Model: LSTMWithStationLocationEmbedding (from best_model.pt)
# Output: Predicted congestion label {low, mid, high} → Risk level {LOW, MEDIUM, CRITICAL}
# Alert: Send Claude explanation only if HIGH or CRITICAL predicted
```

#### **2. SimpleUptimeAgent**
```python
# Input: Last 1-2 device readings (current + previous for delta_t)
# Features: soc_norm, delta_t, is_charging, hour_sin/cos
# Preprocessing: StandardScaler normalization
# Model: SOC_LSTM (from best_soc_model.pt)
# Output: Predicted SOC (0-100%) → Risk level based on thresholds
# Alert: Send Claude explanation if predicted SOC < 40% (HIGH) or < 20% (CRITICAL)
```

---

### **Updated Test Script: `test_supabase_claude.py`**

Now imports from `lstm_agents.py` instead of `simple_agents.py`:
```python
from ops_copilot.agents.lstm_agents import SimpleCongestionAgent, SimpleUptimeAgent
```

---

## ALERT THRESHOLDS (From Notebooks)

### **Congestion Model Output**
The model predicts one of 3 classes trained from `output (4).csv`:
- `"low"` → Risk = LOW (no alert)
- `"mid"` → Risk = MEDIUM (monitor, no alert)
- `"high"` → Risk = CRITICAL (send alert + Claude explanation)

### **SOC Model Output**
The model predicts next SOC (0-100). Alert based on prediction:
- `predicted_soc < 20%` → CRITICAL (battery will be unusable)
- `20% ≤ predicted_soc < 40%` → HIGH (battery degrading fast)
- `40% ≤ predicted_soc < 60%` → MEDIUM (healthy warning zone)
- `predicted_soc ≥ 60%` → LOW (healthy)

---

## CLAUDE ALERTS - WHEN TO SEND

**Send Claude explanations ONLY when:**
1. ✅ Congestion predicted = `"high"` (model output, not current)
2. ✅ Battery predicted SOC < 40% (will fail soon)
3. ✅ Both conditions → URGENT (can't fulfill swaps with low inventory)

**Don't send Claude for:**
- ❌ MEDIUM congestion predictions
- ❌ Battery SOC between 40-60%
- ❌ More than once per hour (avoid spam)

---

## WHAT TO DO NEXT

### 1. **Verify Model Files Exist**
```bash
ls -la *.pt
# Should show:
# -rw-r--r--  best_model.pt        (congestion predictor)
# -rw-r--r--  best_soc_model.pt    (battery health predictor)
```

### 2. **Test New Pipeline**
```bash
python test_supabase_claude.py
```

Expected output:
```
[OK] Supabase connected
[OK] Analyzed 50 stations
   - X CRITICAL congestion alerts predicted
   - Y HIGH congestion alerts predicted

[OK] Analyzed 500 devices
   - A CRITICAL battery alerts predicted
   - B HIGH battery alerts predicted

[CONGESTION ANALYSIS]:
Claude explanation of why congestion will be high...

[UPTIME ANALYSIS]:
Claude explanation of which batteries will fail soon...

[OPERATIONS REPORT]:
Executive summary + top 3 actions + 2-hour risk forecast
```

### 3. **Schedule Continuously**
Set up cron job or Lambda to run every 10 minutes (aligned with data updates):
```bash
*/10 * * * * python /path/to/test_supabase_claude.py
```

### 4. **Track Predictions vs Actuals**
For model retraining:
- Log every prediction with timestamp
- Later: compare to actual congestion/SOC from next cycle
- Retrain monthly with new data

---

## KEY DIFFERENCES - BEFORE vs AFTER

| Aspect | Before (Heuristic) | After (LSTM) |
|--------|-------------------|--------------|
| **Data Window** | 1 reading | 5 readings (50 min history) |
| **Congestion Input** | Current metrics only | 50-min temporal sequence + time patterns |
| **Battery Input** | 100+ samples | 1-2 latest readings + trajectory |
| **Prediction Type** | Heuristic score | Learned model output |
| **Alert Trigger** | Current state | **Predicted next state** |
| **Time to Prepare** | 0 minutes (reactive) | ~10 minutes (proactive) |
| **Features Used** | 3 (vehicle_count, inventory, swap_rate) | 9 (+ time-of-day, day-of-week, charging status) |
| **Model Training** | N/A (hand-coded) | LSTM on 89,952 congestion samples + 12,579 SOC samples |

---

## FILES CHANGED

1. ✅ **Created** `ops_copilot/agents/lstm_agents.py` (300 lines)
   - SimpleCongestionAgent with 5-sequence LSTM
   - SimpleUptimeAgent with 1-sequence LSTM

2. ✅ **Updated** `test_supabase_claude.py`
   - Now imports from `lstm_agents.py`

3. ✅ **Created** `DATA_PIPELINE_AND_ALERTS.md`
   - Complete documentation of data requirements

4. ⚠️ **Still exists** `ops_copilot/agents/simple_agents.py`
   - Old heuristic implementation (can be deleted)

---

## NEXT IMMEDIATE TEST

Run the test to see if models load correctly:

```bash
cd d:\code\personal_projects\backend
python test_supabase_claude.py
```

If model loading fails, check:
- Do `best_model.pt` and `best_soc_model.pt` exist in workspace root?
- Are they the right model format? (PyTorch state_dicts)
- Do we need to adjust model hyperparameters?

The agent will fall back to heuristics if models can't load, but real predictions need the trained models.
