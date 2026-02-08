"""
SOC/Uptime Prediction Agent
Predicts charger effective uptime using State of Charge (SOC) model
"""

import torch
import torch.nn as nn
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import logging

from ops_copilot.config import SOC_UPTIME_MODEL_PATH, SOC_FEATURES, SEQ_LEN_SOC
from ops_copilot.db.engine import db_engine
from ops_copilot.db.queries import UptimeQueries

logger = logging.getLogger(__name__)


@dataclass
class UptimePredictionResult:
    """Result from uptime prediction"""
    device_id: str
    predicted_uptime: float  # 0.0 to 1.0 (effective availability)
    predicted_soc: float  # Predicted state of charge
    confidence: float  # 0.0 to 1.0
    risk_level: str  # LOW, MEDIUM, HIGH, CRITICAL
    prediction_timestamp: datetime
    rationale: str


class SOCUptimeModel(nn.Module):
    """PyTorch LSTM model for SOC/uptime prediction"""
    
    def __init__(self, input_size: int, hidden_size: int = 32, num_layers: int = 1):
        super(SOCUptimeModel, self).__init__()
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True, dropout=0.1)
        self.fc_device = nn.Linear(hidden_size, 16)
        self.fc_soc = nn.Linear(16, 1)  # Output: predicted SOC
        
    def forward(self, x):
        """Forward pass"""
        lstm_out, _ = self.lstm(x)
        last_hidden = lstm_out[:, -1, :]
        
        device_feat = torch.relu(self.fc_device(last_hidden))
        soc_out = torch.sigmoid(self.fc_soc(device_feat))  # Sigmoid for 0-1 output
        
        return soc_out


class SOCUptimeAgent:
    """Agent for predicting charger uptime and SOC"""
    
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load PyTorch model from disk"""
        try:
            self.model = SOCUptimeModel(input_size=len(SOC_FEATURES))
            checkpoint = torch.load(SOC_UPTIME_MODEL_PATH, map_location=self.device)
            self.model.load_state_dict(checkpoint)
            self.model.to(self.device)
            self.model.eval()
            logger.info(f"SOC/Uptime model loaded from {SOC_UPTIME_MODEL_PATH}")
        except Exception as e:
            logger.error(f"Failed to load SOC/uptime model: {e}")
            raise
    
    def predict_batch(self, data: np.ndarray) -> np.ndarray:
        """
        Predict SOC for batch of data
        
        Args:
            data: numpy array of shape (batch_size, seq_len, num_features)
        
        Returns:
            Predictions of shape (batch_size, 1) with SOC values
        """
        with torch.no_grad():
            x = torch.tensor(data, dtype=torch.float32).to(self.device)
            predictions = self.model(x)
        
        return predictions.cpu().numpy()
    
    def soc_to_uptime(self, soc: float) -> Tuple[float, str]:
        """
        Convert SOC to effective uptime/availability metric
        
        Rules:
        - SOC >= 80%: HIGH uptime (device can charge effectively)
        - SOC 60-80%: MEDIUM uptime
        - SOC 40-60%: LOW uptime (device may not meet demand)
        - SOC < 40%: CRITICAL (device unavailable)
        """
        if soc >= 0.80:
            uptime = 0.95
            risk = "LOW"
        elif soc >= 0.60:
            uptime = 0.75
            risk = "MEDIUM"
        elif soc >= 0.40:
            uptime = 0.50
            risk = "HIGH"
        else:
            uptime = 0.20
            risk = "CRITICAL"
        
        return uptime, risk
    
    def run(self, devices_data: Dict[str, np.ndarray]) -> List[UptimePredictionResult]:
        """
        Run uptime prediction for all devices
        
        Args:
            devices_data: Dict mapping device_id to (seq_len, num_features) array
        
        Returns:
            List of prediction results
        """
        results = []
        
        try:
            with db_engine.session_generator() as session:
                for device_id, data in devices_data.items():
                    if data.shape[0] < SEQ_LEN_SOC:
                        logger.warning(f"Insufficient data for device {device_id}")
                        continue
                    
                    # Prepare sequence
                    seq = data[-SEQ_LEN_SOC:].reshape(1, SEQ_LEN_SOC, -1)
                    
                    # Predict SOC
                    predicted_soc = float(self.predict_batch(seq)[0, 0])
                    
                    # Convert to uptime metric
                    predicted_uptime, risk_level = self.soc_to_uptime(predicted_soc)
                    
                    # Confidence based on model certainty
                    confidence = 0.85 if 0.4 <= predicted_soc <= 0.9 else 0.70
                    
                    # Save prediction
                    result = UptimePredictionResult(
                        device_id=device_id,
                        predicted_uptime=predicted_uptime,
                        predicted_soc=predicted_soc,
                        confidence=confidence,
                        risk_level=risk_level,
                        prediction_timestamp=datetime.utcnow() + timedelta(hours=1),
                        rationale=f"Device SOC trending to {predicted_soc:.1%}; effective uptime {predicted_uptime:.1%}"
                    )
                    
                    UptimeQueries.save_prediction(
                        session=session,
                        device_id=device_id,
                        predicted_uptime=predicted_uptime,
                        predicted_soc=predicted_soc,
                        confidence=confidence,
                        risk_level=risk_level,
                        prediction_timestamp=result.prediction_timestamp
                    )
                    
                    results.append(result)
                    logger.info(f"Device {device_id}: {risk_level} uptime (SOC {predicted_soc:.1%})")
        
        except Exception as e:
            logger.error(f"SOC/Uptime agent error: {e}", exc_info=True)
        
        return results
