"""
LSTM-based prediction agents using trained PyTorch models
- SimpleCongestionAgent: Predicts next-period congestion using best_model.pt
- SimpleUptimeAgent: Predicts next SOC using best_soc_model.pt
"""

import logging
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from typing import List, Dict, Any, Optional
from pathlib import Path
from sklearn.preprocessing import StandardScaler, LabelEncoder

logger = logging.getLogger(__name__)


# =============================================================================
# MODEL ARCHITECTURES (from notebooks)
# =============================================================================

class LSTMWithStationLocationEmbedding(nn.Module):
    """Congestion prediction LSTM from best_model.pt"""
    
    def __init__(self, input_size, hidden_size, num_layers, num_stations, 
                 num_locations, station_emb_dim, location_emb_dim, num_classes):
        super().__init__()
        
        self.station_emb = nn.Embedding(num_stations, station_emb_dim)
        self.location_emb = nn.Embedding(num_locations, location_emb_dim)
        
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=0.3
        )
        
        self.fc = nn.Linear(
            hidden_size + station_emb_dim + location_emb_dim,
            num_classes
        )
    
    def forward(self, x_seq, station_idx, location_idx):
        _, (hn, _) = self.lstm(x_seq)
        h_last = hn[-1]
        
        station_vec = self.station_emb(station_idx)
        location_vec = self.location_emb(location_idx)
        
        combined = torch.cat([h_last, station_vec, location_vec], dim=1)
        return self.fc(combined)


class SOC_LSTM(nn.Module):
    """Battery health prediction LSTM from best_soc_model.pt"""
    
    def __init__(self, input_size, hidden_size, num_layers, num_devices, emb_dim):
        super().__init__()
        
        self.device_emb = nn.Embedding(num_devices, emb_dim)
        
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=0.3
        )
        
        self.head = nn.Sequential(
            nn.Linear(hidden_size + emb_dim, 32),
            nn.LeakyReLU(0.1),
            nn.Linear(32, 1)
        )
    
    def forward(self, x, dev):
        _, (hn, _) = self.lstm(x)
        h_last = hn[-1]
        dev_emb = self.device_emb(dev)
        out = torch.cat([h_last, dev_emb], dim=1)
        return self.head(out).squeeze()


# =============================================================================
# CONGESTION AGENT (uses best_model.pt)
# =============================================================================

class SimpleCongestionAgent:
    """LSTM-based congestion prediction agent"""
    
    SEQ_LEN = 5  # Must match training
    
    def __init__(self, model_path: str = "best_model.pt"):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self.scaler = StandardScaler()
        self.station_encoder = LabelEncoder()
        self.location_encoder = LabelEncoder()
        self.congestion_encoder = LabelEncoder()
        
        self.continuous_features = [
            'avg_soc', 'swap_rate', 'vehicle_count', 'available_inventory'
        ]
        self.time_features = [
            'hour_sin', 'hour_cos', 'dow_sin', 'dow_cos', 'is_weekend'
        ]
        self.all_features = self.continuous_features + self.time_features
        
        # Try load model
        self.model_path = model_path
        if Path(model_path).exists():
            try:
                self._load_model()
                logger.info(f"✅ Congestion model loaded from {model_path}")
            except Exception as e:
                logger.warning(f"⚠️ Could not load model: {e}. Will run in fallback mode.")
    
    def _load_model(self):
        """Load trained model from disk"""
        state_dict = torch.load(self.model_path, map_location=self.device)
        
        # Extract actual dimensions from checkpoint
        station_emb_shape = state_dict['station_emb.weight'].shape
        location_emb_shape = state_dict['location_emb.weight'].shape
        
        num_stations = station_emb_shape[0]
        station_emb_dim = station_emb_shape[1]
        num_locations = location_emb_shape[0]
        location_emb_dim = location_emb_shape[1]
        
        # Create model with correct dimensions
        self.model = LSTMWithStationLocationEmbedding(
            input_size=len(self.all_features),
            hidden_size=64,
            num_layers=2,
            num_stations=num_stations,
            num_locations=num_locations,
            station_emb_dim=station_emb_dim,
            location_emb_dim=location_emb_dim,
            num_classes=3  # low, mid, high
        ).to(self.device)
        
        self.model.load_state_dict(state_dict)
        self.model.eval()
        logger.info(f"✅ Model loaded with {num_stations} stations, {num_locations} locations")
    
    def _extract_time_features(self, timestamp: pd.Timestamp) -> Dict[str, float]:
        """Extract cyclic time features"""
        if pd.isna(timestamp):
            return {f: 0.0 for f in self.time_features}
        
        hour = timestamp.hour
        dayofweek = timestamp.dayofweek
        is_weekend = 1 if dayofweek >= 5 else 0
        
        return {
            'hour_sin': np.sin(2 * np.pi * hour / 24),
            'hour_cos': np.cos(2 * np.pi * hour / 24),
            'dow_sin': np.sin(2 * np.pi * dayofweek / 7),
            'dow_cos': np.cos(2 * np.pi * dayofweek / 7),
            'is_weekend': float(is_weekend)
        }
    
    def _prepare_sequence(self, station_data: List[Dict]) -> Optional[np.ndarray]:
        """
        Prepare SEQ_LEN=5 length sequence from station history
        Returns: [SEQ_LEN, len(all_features)] array
        """
        if len(station_data) < self.SEQ_LEN:
            logger.debug(f"Insufficient data: {len(station_data)}, need {self.SEQ_LEN}")
            return None
        
        # Get last 5 readings
        recent = station_data[-self.SEQ_LEN:]
        
        # Extract features for each reading
        feature_list = []
        for row in recent:
            features = {}
            
            # Continuous features
            for f in self.continuous_features:
                features[f] = float(row.get(f, 0.0))
            
            # Time features
            ts = pd.to_datetime(row.get('timestamp')) if row.get('timestamp') else None
            time_feats = self._extract_time_features(ts)
            features.update(time_feats)
            
            feature_list.append([features[f] for f in self.all_features])
        
        return np.array(feature_list, dtype=np.float32)
    
    def run(self, limit: int = None) -> List[Dict[str, Any]]:
        """Run congestion analysis on all stations"""
        from ops_copilot.db.supabase_adapter import get_supabase_adapter
        
        adapter = get_supabase_adapter()
        station_ids = adapter.get_all_station_ids()
        
        if limit:
            station_ids = station_ids[:limit]
        
        results = []
        for station_id in station_ids:
            try:
                # Get only the last SEQ_LEN rows (5 readings for the sequence)
                data = adapter.get_station_data(station_id, limit=self.SEQ_LEN)
                if not data or len(data) < self.SEQ_LEN:
                    continue
                
                # Sort by timestamp ascending
                data = sorted(data, key=lambda x: x.get('timestamp', ''))
                
                # Prepare sequence from last SEQ_LEN readings
                sequence = self._prepare_sequence(data)
                
                if sequence is None:
                    continue
                
                # Predict congestion
                if self.model:
                    try:
                        X_seq = torch.tensor(sequence[np.newaxis, :, :]).to(self.device)
                        # TODO: Need station_idx, location_idx - hardcoded for now
                        station_idx = torch.tensor([0]).to(self.device)
                        location_idx = torch.tensor([0]).to(self.device)
                        
                        with torch.no_grad():
                            logits = self.model(X_seq, station_idx, location_idx)
                            pred_label_idx = torch.argmax(logits, dim=1).item()
                        
                        pred_congestion = ['low', 'mid', 'high'][pred_label_idx]
                    except Exception as e:
                        logger.warning(f"Model inference failed: {e}, using fallback")
                        pred_congestion = data[-1].get('congestion', 'mid')
                else:
                    # Fallback: use latest label
                    pred_congestion = data[-1].get('congestion', 'mid')
                
                # Risk level mapping
                risk_map = {'low': 'LOW', 'mid': 'MEDIUM', 'high': 'CRITICAL'}
                risk_level = risk_map.get(pred_congestion, 'MEDIUM')
                
                results.append({
                    'station_id': station_id,
                    'predicted_congestion': pred_congestion,
                    'risk_level': risk_level,
                    'vehicle_count': data[-1].get('vehicle_count', 0),
                    'available_inventory': data[-1].get('available_inventory', 0),
                    'timestamp': data[-1].get('timestamp')
                })
                
                if risk_level in ['CRITICAL', 'HIGH']:
                    logger.info(f"[ALERT] {risk_level} congestion predicted at {station_id}")
            
            except Exception as e:
                logger.warning(f"Error analyzing station {station_id}: {e}")
        
        logger.info(f"[OK] Analyzed {len(results)} stations")
        return results


# =============================================================================
# UPTIME AGENT (uses best_soc_model.pt)
# =============================================================================

class SimpleUptimeAgent:
    """LSTM-based battery health prediction agent"""
    
    SEQ_LEN = 1  # Single reading
    
    def __init__(self, model_path: str = "best_soc_model.pt"):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self.scaler = StandardScaler()
        self.device_encoder = LabelEncoder()
        
        self.features = [
            'soc_norm', 'delta_t', 'is_charging', 'hour_sin', 'hour_cos'
        ]
        
        # Try load model
        self.model_path = model_path
        if Path(model_path).exists():
            try:
                self._load_model()
                logger.info(f"✅ SOC model loaded from {model_path}")
            except Exception as e:
                logger.warning(f"⚠️ Could not load model: {e}. Will run in fallback mode.")
    
    def _load_model(self):
        """Load trained SOC model from disk"""
        state_dict = torch.load(self.model_path, map_location=self.device)
        
        # Extract actual dimensions from checkpoint
        device_emb_shape = state_dict['device_emb.weight'].shape
        num_devices = device_emb_shape[0]
        emb_dim = device_emb_shape[1]
        
        self.model = SOC_LSTM(
            input_size=len(self.features),
            hidden_size=64,
            num_layers=2,
            num_devices=num_devices,
            emb_dim=emb_dim
        ).to(self.device)
        
        self.model.load_state_dict(state_dict)
        self.model.eval()
        logger.info(f"✅ SOC model loaded with {num_devices} devices")
    
    def _prepare_features(self, current_reading: Dict, prev_reading: Optional[Dict] = None) -> Optional[np.ndarray]:
        """Prepare feature vector from SOC data"""
        try:
            soc = float(current_reading.get('soc', 100.0)) / 100.0
            
            # Calculate delta_t (time since last reading, in minutes)
            if prev_reading:
                ts_curr = pd.to_datetime(current_reading.get('ts'))
                ts_prev = pd.to_datetime(prev_reading.get('ts'))
                delta_t = (ts_curr - ts_prev).total_seconds() / 60.0
            else:
                delta_t = 0.0
            
            # Is charging?
            is_charging = 0.0
            ts = pd.to_datetime(current_reading.get('ts'))
            charge_start = pd.to_datetime(current_reading.get('charge_start_time'))
            discharge_end = pd.to_datetime(current_reading.get('discharging_time'))
            
            if ts >= charge_start and ts <= discharge_end:
                is_charging = 1.0
            
            # Time features
            hour = ts.hour
            hour_sin = np.sin(2 * np.pi * hour / 24)
            hour_cos = np.cos(2 * np.pi * hour / 24)
            
            features = np.array([
                soc, delta_t, is_charging, hour_sin, hour_cos
            ], dtype=np.float32)
            
            return features
        
        except Exception as e:
            logger.warning(f"Feature preparation error: {e}")
            return None
    
    def run(self, limit: int = None) -> List[Dict[str, Any]]:
        """Run battery health analysis on all chargers"""
        from ops_copilot.db.supabase_adapter import get_supabase_adapter
        
        adapter = get_supabase_adapter()
        charger_ids = adapter.get_all_device_ids()
        
        if limit:
            charger_ids = charger_ids[:limit]
        
        results = []
        for charger_id in charger_ids:
            try:
                # Get only the last SEQ_LEN row (1 reading for the sequence)
                data = adapter.get_soc_data(charger_id, limit=self.SEQ_LEN)
                if not data:
                    continue
                
                # Sort by timestamp
                data = sorted(data, key=lambda x: x.get('ts', ''))
                
                current = data[-1]
                prev = None  # No previous data in single-row fetch
                
                # Current SOC
                current_soc = float(current.get('soc', 100.0))
                
                # Predict next SOC
                if self.model:
                    try:
                        features = self._prepare_features(current, prev)
                        if features is not None:
                            X = torch.tensor(features[np.newaxis, np.newaxis, :]).to(self.device)
                            dev_idx = torch.tensor([0]).to(self.device)
                            
                            with torch.no_grad():
                                pred_soc_norm = self.model(X, dev_idx).item()
                            
                            predicted_soc = pred_soc_norm * 100.0
                        else:
                            predicted_soc = current_soc
                    except Exception as e:
                        logger.debug(f"Model inference failed: {e}, using heuristic")
                        predicted_soc = current_soc
                else:
                    # Fallback heuristic
                    is_charging = (pd.to_datetime(current.get('ts')) >= 
                                  pd.to_datetime(current.get('charge_start_time')))
                    if is_charging:
                        predicted_soc = min(current_soc + 1.5, 100.0)
                    else:
                        predicted_soc = max(current_soc - 1.0, 0.0)
                
                # Determine risk
                if predicted_soc < 20:
                    risk_level = "CRITICAL"
                elif predicted_soc < 40:
                    risk_level = "HIGH"
                elif predicted_soc < 60:
                    risk_level = "MEDIUM"
                else:
                    risk_level = "LOW"
                
                results.append({
                    'device_id': charger_id,
                    'current_soc': current_soc,
                    'predicted_soc': predicted_soc,
                    'risk_level': risk_level,
                    'timestamp': current.get('ts')
                })
                
                if risk_level in ['CRITICAL', 'HIGH']:
                    logger.info(f"[ALERT] {risk_level} battery at {charger_id}: {current_soc:.1f}% → {predicted_soc:.1f}%")
            
            except Exception as e:
                logger.warning(f"Error analyzing charger {charger_id}: {e}")
        
        logger.info(f"[OK] Analyzed {len(results)} devices")
        return results
