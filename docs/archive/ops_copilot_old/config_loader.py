"""
Enhanced Configuration Loader
Handles AWS Secrets Manager integration and environment validation
"""

import os
import json
import logging
from typing import Optional, Dict, Any
import boto3

logger = logging.getLogger(__name__)


class ConfigLoader:
    """Loads and validates configuration from environment and AWS Secrets Manager"""
    
    def __init__(self):
        self.aws_region = os.getenv("AWS_REGION", "us-west-2")
        self.secrets_client = self._init_secrets_client()
        self._secrets_cache = {}
    
    def _init_secrets_client(self):
        """Initialize AWS Secrets Manager client"""
        try:
            return boto3.client('secretsmanager', region_name=self.aws_region)
        except Exception as e:
            logger.warning(f"Could not initialize Secrets Manager client: {e}")
            return None
    
    def get_db_credentials(self) -> Dict[str, Any]:
        """
        Get database credentials from Secrets Manager or environment variables
        
        Priority:
        1. AWS Secrets Manager (if DB_SECRET_ARN is set)
        2. Environment variables (direct connection)
        """
        
        secret_arn = os.getenv("DB_SECRET_ARN")
        
        if secret_arn and self.secrets_client:
            try:
                return self._get_secret(secret_arn)
            except Exception as e:
                logger.error(f"Failed to retrieve secret {secret_arn}: {e}")
                logger.info("Falling back to environment variables")
        
        # Fallback to environment variables
        return {
            "host": os.getenv("DB_HOST", "localhost"),
            "port": int(os.getenv("DB_PORT", "5432")),
            "dbname": os.getenv("DB_NAME", "copilot"),
            "username": os.getenv("DB_USER", "postgres"),
            "password": os.getenv("DB_PASSWORD", ""),
            "sslmode": os.getenv("DB_SSLMODE", "disable")
        }
    
    def _get_secret(self, secret_arn: str) -> Dict[str, Any]:
        """Retrieve and cache secret from AWS Secrets Manager"""
        
        if secret_arn in self._secrets_cache:
            return self._secrets_cache[secret_arn]
        
        try:
            response = self.secrets_client.get_secret_value(SecretId=secret_arn)
            
            if 'SecretString' in response:
                secret = json.loads(response['SecretString'])
            else:
                secret = json.loads(response['SecretBinary'])
            
            self._secrets_cache[secret_arn] = secret
            logger.info(f"Successfully retrieved secret from Secrets Manager")
            return secret
        
        except Exception as e:
            logger.error(f"Error retrieving secret: {e}")
            raise
    
    def build_database_url(self) -> str:
        """Build SQLAlchemy database URL from credentials"""
        creds = self.get_db_credentials()
        
        # Handle both AWS Secrets Manager format and direct format
        username = creds.get("username") or creds.get("user")
        password = creds.get("password")
        host = creds.get("host")
        port = creds.get("port", 5432)
        dbname = creds.get("dbname") or creds.get("database")
        
        if not all([username, host, dbname]):
            raise ValueError("Missing required database credentials")
        
        if password:
            return f"postgresql://{username}:{password}@{host}:{port}/{dbname}"
        else:
            return f"postgresql://{username}@{host}:{port}/{dbname}"
    
    def validate_environment(self) -> Dict[str, bool]:
        """Validate critical environment variables and services"""
        
        validation = {
            'aws_credentials': False,
            'aws_region': False,
            'bedrock_model': False,
            'database': False,
            'ml_service': False
        }
        
        try:
            # Check AWS credentials
            sts = boto3.client('sts', region_name=self.aws_region)
            sts.get_caller_identity()
            validation['aws_credentials'] = True
            logger.info("✓ AWS credentials valid")
        except Exception as e:
            logger.warning(f"AWS credentials check failed: {e}")
        
        # Check AWS region
        if self.aws_region:
            validation['aws_region'] = True
            logger.info(f"✓ AWS region configured: {self.aws_region}")
        
        # Check Bedrock model
        if os.getenv("BEDROCK_MODEL_ID"):
            validation['bedrock_model'] = True
            logger.info(f"✓ Bedrock model configured")
        
        # Check database connectivity
        try:
            db_url = self.build_database_url()
            from sqlalchemy import create_engine
            engine = create_engine(db_url, pool_pre_ping=True, connect_args={"timeout": 5})
            with engine.connect() as conn:
                conn.execute("SELECT 1")
            validation['database'] = True
            logger.info("✓ Database connection successful")
        except Exception as e:
            logger.warning(f"Database check failed: {e}")
        
        # Check ML service
        ml_service_url = os.getenv("ML_SERVICE_URL")
        if ml_service_url:
            try:
                import requests
                response = requests.get(f"{ml_service_url}/health", timeout=5)
                if response.status_code == 200:
                    validation['ml_service'] = True
                    logger.info("✓ ML service is running")
            except Exception as e:
                logger.warning(f"ML service check failed: {e}")
        
        return validation
    
    def get_alert_thresholds(self) -> Dict[str, float]:
        """Get alert thresholds from environment"""
        return {
            'congestion_threshold': float(os.getenv("CONGESTION_THRESHOLD", "0.85")),
            'uptime_risk_threshold': float(os.getenv("UPTIME_RISK_THRESHOLD", "0.40")),
            'alert_cooldown_minutes': int(os.getenv("ALERT_COOLDOWN_MINUTES", "15")),
            'deduplication_window': int(os.getenv("ALERT_DEDUPLICATION_WINDOW", "30")),
        }
    
    def get_inventory_config(self) -> Dict[str, Any]:
        """Get inventory agent configuration from environment"""
        return {
            'check_interval': os.getenv("INVENTORY_CHECK_INTERVAL", "24h"),
            'ml_service_url': os.getenv("ML_SERVICE_URL", "http://localhost:8000"),
        }


# Singleton instance
config_loader = ConfigLoader()


def get_config_loader() -> ConfigLoader:
    """Get global config loader instance"""
    return config_loader


def validate_and_log_environment() -> Dict[str, bool]:
    """Validate environment and log results"""
    logger.info("=" * 80)
    logger.info("ENVIRONMENT VALIDATION")
    logger.info("=" * 80)
    
    validation = config_loader.validate_environment()
    
    logger.info("\nValidation Results:")
    for check, passed in validation.items():
        status = "✓" if passed else "✗"
        logger.info(f"  {status} {check}")
    
    all_passed = all(validation.values())
    logger.info(f"\nOverall Status: {'✓ ALL CHECKS PASSED' if all_passed else '✗ SOME CHECKS FAILED'}")
    logger.info("=" * 80)
    
    return validation
