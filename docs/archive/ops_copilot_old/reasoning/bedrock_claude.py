"""
Bedrock Claude Integration
Uses AWS Bedrock Claude for explainability and reasoning
Generates clear reasoning, expected impact, and confidence scores
"""

import json
import logging
from typing import Dict, Optional
import boto3
from datetime import datetime

from ops_copilot.config import AWS_REGION, BEDROCK_MODEL_ID

logger = logging.getLogger(__name__)


class BedrockClaude:
    """Interface to AWS Bedrock Claude for LLM operations"""
    
    def __init__(self):
        self.region = AWS_REGION
        self.model_id = BEDROCK_MODEL_ID
        self.client = self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Bedrock client"""
        try:
            client = boto3.client('bedrock-runtime', region_name=self.region)
            logger.info(f"Bedrock client initialized for region {self.region}, model {self.model_id}")
            return client
        except Exception as e:
            logger.error(f"Failed to initialize Bedrock client: {e}")
            return None
    
    def _make_request(self, prompt: str, max_tokens: int = 500) -> Optional[str]:
        """Make request to Claude via Bedrock"""
        if not self.client:
            logger.warning("Bedrock client not initialized")
            return None
        
        try:
            response = self.client.invoke_model(
                modelId=self.model_id,
                body=json.dumps({
                    "anthropic_version": "bedrock-2023-06-01",
                    "max_tokens": max_tokens,
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ]
                })
            )
            
            response_body = json.loads(response['body'].read())
            
            if 'content' in response_body and len(response_body['content']) > 0:
                return response_body['content'][0]['text']
            
            return None
        
        except Exception as e:
            logger.error(f"Bedrock request error: {e}")
            return None
    
    def explain_congestion_alert(self, station_id: str, predicted_congestion: float,
                                 confidence: float) -> Dict:
        """Generate explanation for congestion alert"""
        
        prompt = f"""You are an operations expert analyzing a battery swap station.

Station {station_id} is predicted to experience {predicted_congestion:.0%} congestion with {confidence:.0%} confidence.

Provide a brief, actionable explanation (2-3 sentences max) that answers:
1. What does this congestion level mean for operations?
2. What immediate impact should ops expect?
3. What's the recommended action?

Format your response as JSON with keys: reasoning, impact, recommendation"""
        
        response_text = self._make_request(prompt, max_tokens=300)
        
        if response_text:
            try:
                return json.loads(response_text)
            except:
                # Fallback if JSON parsing fails
                return {
                    'reasoning': response_text[:200],
                    'impact': 'Increased wait times for drivers',
                    'recommendation': 'Monitor closely and be ready to reroute drivers'
                }
        
        # Fallback response if Claude unavailable
        return {
            'reasoning': f'Predicted congestion at {predicted_congestion:.0%}',
            'impact': 'Driver wait times will increase',
            'recommendation': 'Recommend driver rerouting to nearby stations'
        }
    
    def explain_uptime_alert(self, device_id: str, predicted_uptime: float,
                            predicted_soc: float, confidence: float) -> Dict:
        """Generate explanation for uptime/SOC alert"""
        
        prompt = f"""You are an infrastructure expert monitoring charging devices.

Device {device_id} is predicted to have {predicted_uptime:.0%} effective uptime (SOC: {predicted_soc:.0%}) with {confidence:.0%} confidence.

Provide a brief explanation (2-3 sentences max) that addresses:
1. What's the operational risk?
2. Will this impact customer swaps?
3. What maintenance or intervention might help?

Format as JSON with keys: reasoning, risk_level, recommended_action"""
        
        response_text = self._make_request(prompt, max_tokens=300)
        
        if response_text:
            try:
                return json.loads(response_text)
            except:
                return {
                    'reasoning': f'Device uptime trending to {predicted_uptime:.0%}',
                    'risk_level': 'HIGH' if predicted_uptime < 0.5 else 'MEDIUM',
                    'recommended_action': 'Schedule maintenance inspection'
                }
        
        return {
            'reasoning': f'Charger SOC at {predicted_soc:.0%}, affecting availability',
            'risk_level': 'HIGH' if predicted_uptime < 0.5 else 'MEDIUM',
            'recommended_action': 'Prioritize for maintenance'
        }
    
    def explain_inventory_recommendation(self, station_id: str, forecast_imbalance: float,
                                        available: int, needed: int) -> Dict:
        """Generate explanation for inventory rebalancing recommendation"""
        
        prompt = f"""You are a supply chain optimizer managing battery inventory.

Station {station_id} has {available} batteries available, but needs ~{needed} for optimal operations.
Forecast imbalance: {forecast_imbalance:.0%}.

Explain (2-3 sentences) why rebalancing is recommended and what the expected benefit is.

Format as JSON with keys: rationale, expected_benefit, priority"""
        
        response_text = self._make_request(prompt, max_tokens=300)
        
        if response_text:
            try:
                return json.loads(response_text)
            except:
                return {
                    'rationale': f'Station has {forecast_imbalance:.0%} imbalance',
                    'expected_benefit': 'Improved driver satisfaction and reduced wait times',
                    'priority': 'HIGH' if forecast_imbalance > 0.7 else 'MEDIUM'
                }
        
        return {
            'rationale': f'Inventory imbalance at {forecast_imbalance:.0%}',
            'expected_benefit': 'Restore service capacity',
            'priority': 'HIGH' if forecast_imbalance > 0.7 else 'MEDIUM'
        }
    
    def generate_ops_report(self, summary: Dict) -> str:
        """Generate human-readable ops report from system state"""
        
        prompt = f"""You are an operations analyst. Summarize this system status in plain language (3-4 sentences):

- Active alerts: {summary.get('active_alerts', 0)}
- Critical alerts: {summary.get('critical_alerts', 0)}
- Stations with high congestion: {summary.get('high_congestion_stations', 0)}
- Devices with low uptime: {summary.get('low_uptime_devices', 0)}
- Inventory imbalances: {summary.get('inventory_issues', 0)}

What are the top 2 recommended actions for ops to take right now?"""
        
        response_text = self._make_request(prompt, max_tokens=400)
        
        return response_text or "Unable to generate report. Check Bedrock connectivity."
