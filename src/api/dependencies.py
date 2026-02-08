"""
Dependency injection for FastAPI routes.
"""
from src.db.supabase_adapter import get_supabase_adapter
from src.core.agents.lstm_agents import SimpleCongestionAgent, SimpleUptimeAgent

# Initialize backend service (singleton pattern)
class BackendService:
    """Backend service with ML agents and database adapter."""

    def __init__(self):
        """Initialize backend components."""
        self.adapter = get_supabase_adapter()
        self.congestion_agent = SimpleCongestionAgent()
        self.uptime_agent = SimpleUptimeAgent()
        self.alerts = []

        # Initialize Bedrock for Claude
        import os
        import boto3
        import logging

        logger = logging.getLogger(__name__)

        self.aws_region = os.getenv("AWS_REGION", "us-west-2")
        self.bedrock_model = os.getenv(
            "BEDROCK_MODEL_ID",
            "anthropic.claude-3-sonnet-20240229-v1:0"
        )

        try:
            self.bedrock = boto3.client(
                service_name="bedrock-runtime",
                region_name=self.aws_region
            )
            logger.info(f"Bedrock client initialized (region: {self.aws_region})")
        except Exception as e:
            logger.warning(f"⚠️ Bedrock initialization: {e}")
            self.bedrock = None

    def call_claude(self, prompt: str, max_tokens: int = 500) -> str:
        """
        Call Claude via AWS Bedrock.

        Args:
            prompt: User prompt
            max_tokens: Maximum tokens in response

        Returns:
            str: Claude's response
        """
        if not self.bedrock:
            return "Bedrock not configured"

        try:
            import json

            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens,
                "temperature": 0.2
            }

            response = self.bedrock.invoke_model(
                modelId=self.bedrock_model,
                body=json.dumps(body),
                contentType="application/json",
                accept="application/json"
            )

            response_body = json.loads(response["body"].read())
            return response_body["content"][0]["text"]

        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Claude call failed: {e}")
            return f"Error: {str(e)}"


# Create singleton instance
backend_service = BackendService()


def get_backend_service() -> BackendService:
    """
    Dependency injection for backend service.

    Returns:
        BackendService: Singleton backend service instance
    """
    return backend_service
