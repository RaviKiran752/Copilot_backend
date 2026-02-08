"""
Congestion Prediction Agent
Predicts station congestion using PyTorch model
"""

import torch
import torch.nn as nn
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import logging

from ops_copilot.config import CONGESTION_MODEL_PATH, CONGESTION_FEATURES, SEQ_LEN_CONGESTION
from ops_copilot.db.engine import db_engine
from ops_copilot.db.queries import CongestionQueries, StationQueries

logger = logging.getLogger(__name__)


@dataclass
class CongestionPredictionResult:
    """Result from congestion prediction"""
    station_id: str
    predicted_congestion: float  # 0.0 to 1.0
    confidence: float  # 0.0 to 1.0
    risk_level: str  # LOW, MEDIUM, HIGH, CRITICAL
    prediction_timestamp: datetime
    rationale: str


class CongestionModel(nn.Module):
    """PyTorch LSTM model for congestion prediction"""
    
    def __init__(self, input_size: int, hidden_size: int = 64, num_layers: int = 2, num_classes: int = 3):
        super(CongestionModel, self).__init__()
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True, dropout=0.2)
        self.fc_station = nn.Linear(hidden_size, 32)
        self.fc_location = nn.Linear(hidden_size, 32)
        self.fc_combined = nn.Linear(64, 16)
        self.fc_out = nn.Linear(16, num_classes)
        
    def forward(self, x, station_embedding, location_embedding):
        """Forward pass"""
        lstm_out, _ = self.lstm(x)
        last_hidden = lstm_out[:, -1, :]
        
        station_feat = torch.relu(self.fc_station(last_hidden))
        location_feat = torch.relu(self.fc_location(last_hidden))
        combined = torch.cat([station_feat, location_feat], dim=1)
        
        combined = torch.relu(self.fc_combined(combined))
        out = torch.softmax(self.fc_out(combined), dim=1)
        
        return out


class CongestionAgent:
    """Agent for predicting station congestion"""
    
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load PyTorch model from disk"""
        try:
            self.model = CongestionModel(input_size=len(CONGESTION_FEATURES), num_classes=3)
            checkpoint = torch.load(CONGESTION_MODEL_PATH, map_location=self.device)
            try:
                # Try strict load first
                self.model.load_state_dict(checkpoint)
            except Exception as e_strict:
                # If strict load fails, try common alternatives and a non-strict load
                logger.warning(f"Strict state_dict load failed: {e_strict}; attempting fallback loads")
                state = None
                if isinstance(checkpoint, dict):
                    # common keys used by different save conventions
                    state = checkpoint.get("state_dict") or checkpoint.get("model_state_dict") or checkpoint
                else:
                    state = checkpoint

                try:
                    self.model.load_state_dict(state, strict=False)
                    logger.warning("Loaded congestion model with strict=False; architecture mismatch may affect predictions.")
                except Exception as e_fallback:
                    logger.error(f"Failed to load congestion model (fallback): {e_fallback}")
                    raise
            self.model.to(self.device)
            self.model.eval()
            logger.info(f"Congestion model loaded from {CONGESTION_MODEL_PATH}")
        except Exception as e:
            logger.error(f"Failed to load congestion model: {e}")
            raise
    
    def predict_batch(self, data: np.ndarray) -> np.ndarray:
        """
        Predict congestion for batch of data
        
        Args:
            data: numpy array of shape (batch_size, seq_len, num_features)
        
        Returns:
            Predictions of shape (batch_size, 3) with class probabilities
        """
        with torch.no_grad():
            x = torch.tensor(data, dtype=torch.float32).to(self.device)
            # Dummy embeddings (in production, use real station/location embeddings)
            station_emb = torch.randn(x.shape[0], 32).to(self.device)
            location_emb = torch.randn(x.shape[0], 32).to(self.device)
            
            predictions = self.model(x, station_emb, location_emb)
        
        return predictions.cpu().numpy()
    
    def run(self, stations_data: Dict[str, np.ndarray]) -> List[CongestionPredictionResult]:
        """
        Run congestion prediction for all stations
        
        Args:
            stations_data: Dict mapping station_id to (seq_len, num_features) array
        
        Returns:
            List of prediction results
        """
        results = []
        
        try:
            with db_engine.session_generator() as session:
                for station_id, data in stations_data.items():
                    if data.shape[0] < SEQ_LEN_CONGESTION:
                        logger.warning(f"Insufficient data for station {station_id}")
                        continue
                    
                    # Prepare sequence
                    seq = data[-SEQ_LEN_CONGESTION:].reshape(1, SEQ_LEN_CONGESTION, -1)
                    
                    # Predict
                    pred_probs = self.predict_batch(seq)[0]  # (3,) for 3 classes
                    predicted_class = np.argmax(pred_probs)
                    confidence = float(pred_probs[predicted_class])
                    
                    # Map class to congestion level (0=LOW, 1=MEDIUM, 2=HIGH)
                    congestion_mapping = [0.2, 0.5, 0.8]
                    predicted_congestion = congestion_mapping[predicted_class]
                    
                    # Determine risk level
                    if predicted_congestion >= 0.75:
                        risk_level = "CRITICAL"
                    elif predicted_congestion >= 0.5:
                        risk_level = "HIGH"
                    elif predicted_congestion >= 0.3:
                        risk_level = "MEDIUM"
                    else:
                        risk_level = "LOW"
                    
                    # Save prediction
                    result = CongestionPredictionResult(
                        station_id=station_id,
                        predicted_congestion=predicted_congestion,
                        confidence=confidence,
                        risk_level=risk_level,
                        prediction_timestamp=datetime.utcnow() + timedelta(hours=1),
                        rationale=f"Predicted {predicted_congestion:.1%} congestion based on historical pattern"
                    )
                    
                    CongestionQueries.save_prediction(
                        session=session,
                        station_id=station_id,
                        predicted_congestion=predicted_congestion,
                        confidence=confidence,
                        risk_level=risk_level,
                        prediction_timestamp=result.prediction_timestamp
                    )
                    
                    results.append(result)
                    logger.info(f"Station {station_id}: {risk_level} congestion ({predicted_congestion:.1%})")
        
        except Exception as e:
            logger.error(f"Congestion agent error: {e}", exc_info=True)
        
        return results
