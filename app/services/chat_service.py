"""
Chat Service - Business logic for AI-powered chat interactions.
"""
import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import boto3
from botocore.exceptions import ClientError

from app.config import settings

logger = logging.getLogger(__name__)


class ChatService:
    """
    Service for managing AI chat interactions.
    Handles Claude integration and context management.
    """
    
    def __init__(self):
        """Initialize chat service with Bedrock client"""
        try:
            self.bedrock = boto3.client(
                service_name="bedrock-runtime",
                region_name=settings.aws_region
            )
            logger.info(f"✅ Chat service initialized (Bedrock region: {settings.aws_region})")
        except Exception as e:
            logger.warning(f"⚠️ Bedrock initialization failed: {e}")
            self.bedrock = None
    
    async def process_message(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Process user message and generate AI response.
        
        Args:
            message: User message
            context: Optional context data (predictions, alerts, etc.)
            
        Returns:
            AI-generated response
        """
        if not self.bedrock:
            return "AI service is not available. Please check Bedrock configuration."
        
        try:
            # Build prompt with context
            prompt = f"User question: {message}\n"
            
            if context:
                prompt += f"Context data: {json.dumps(context, default=str)}\n"
            
            prompt += "Provide a concise, actionable response for battery swap station operations."
            
            # Call Claude
            response = await self._call_claude(prompt, max_tokens=300)
            return response
            
        except Exception as e:
            logger.error(f"❌ Message processing failed: {e}")
            return f"Error processing message: {str(e)}"
    
    async def _call_claude(self, prompt: str, max_tokens: int = 500) -> str:
        """
        Call Claude via AWS Bedrock.
        
        Args:
            prompt: Prompt for Claude
            max_tokens: Maximum tokens in response
            
        Returns:
            Claude's response text
        """
        try:
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens,
                "temperature": 0.2
            }
            
            response = self.bedrock.invoke_model(
                modelId=settings.bedrock_model_id,
                body=json.dumps(body),
                contentType="application/json",
                accept="application/json"
            )
            
            response_body = json.loads(response["body"].read())
            return response_body["content"][0]["text"]
            
        except ClientError as e:
            logger.error(f"❌ Bedrock API error: {e}")
            raise
        except Exception as e:
            logger.error(f"❌ Claude call failed: {e}")
            raise
    
    async def explain_congestion(
        self,
        station_id: str,
        predicted_congestion: float,
        confidence: float
    ) -> Dict[str, Any]:
        """
        Get Claude explanation for congestion prediction.
        
        Args:
            station_id: Station identifier
            predicted_congestion: Predicted congestion level (0-1)
            confidence: Prediction confidence (0-1)
            
        Returns:
            Explanation with reasoning and recommendations
        """
        prompt = f"""
Analyze congestion at station {station_id}.

Predicted congestion: {predicted_congestion:.1%}
Confidence: {confidence:.1%}

Provide:
1. Why this congestion is happening
2. Immediate recommended actions
3. Expected resolution time
4. Impact on nearby drivers

Keep response under 200 words.
"""
        
        explanation = await self._call_claude(prompt, max_tokens=300)
        
        return {
            "status": "success",
            "station_id": station_id,
            "explanation": explanation,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def get_reroute_recommendation(
        self,
        station_id: str
    ) -> Dict[str, Any]:
        """
        Get Claude recommendation for rerouting drivers.
        
        Args:
            station_id: Congested station identifier
            
        Returns:
            Rerouting recommendations
        """
        prompt = f"""
Station {station_id} is experiencing congestion.

Recommend:
1. Top 3 nearest alternative stations
2. Estimated wait time difference
3. Driver incentives to encourage rerouting

Keep response under 150 words.
"""
        
        recommendation = await self._call_claude(prompt, max_tokens=250)
        
        return {
            "status": "success",
            "station_id": station_id,
            "recommendation": recommendation,
            "timestamp": datetime.utcnow().isoformat()
        }
