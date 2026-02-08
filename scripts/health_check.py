#!/usr/bin/env python
"""
Quick health check script to test backend components
"""
import os
import sys
from dotenv import load_dotenv

# Load environment
load_dotenv()

print("=" * 60)
print("BACKEND HEALTH CHECK")
print("=" * 60)

# 1. Check Python version
print(f"\n✓ Python version: {sys.version.split()[0]}")

# 2. Check dependencies
print("\n📦 Checking dependencies...")
try:
    import fastapi
    print(f"  ✓ FastAPI: {fastapi.__version__}")
except ImportError as e:
    print(f"  ✗ FastAPI: {e}")

try:
    import uvicorn
    print(f"  ✓ Uvicorn: {uvicorn.__version__}")
except ImportError as e:
    print(f"  ✗ Uvicorn: {e}")

try:
    import torch
    print(f"  ✓ PyTorch: {torch.__version__}")
except ImportError as e:
    print(f"  ✗ PyTorch: {e}")

try:
    import boto3
    print(f"  ✓ Boto3: {boto3.__version__}")
except ImportError as e:
    print(f"  ✗ Boto3: {e}")

# 3. Check ML models
print("\n🤖 Checking ML models...")
import os.path
models = [
    ("Congestion LSTM (old)", "best_model.pt"),
    ("SOC LSTM (old)", "best_soc_model.pt"),
    ("Congestion LSTM (new)", "src/models/congestion_lstm.pt"),
    ("SOC LSTM (new)", "src/models/soc_lstm.pt"),
]
for name, path in models:
    if os.path.exists(path):
        size_mb = os.path.getsize(path) / (1024 * 1024)
        print(f"  ✓ {name}: {size_mb:.2f} MB")
    else:
        print(f"  ✗ {name}: Not found")

# 4. Check environment variables
print("\n🔧 Checking environment variables...")
env_vars = [
    "AWS_REGION",
    "BEDROCK_MODEL_ID",
    "SUPABASE_URL",
    "DATABASE_URL",
]
for var in env_vars:
    value = os.getenv(var)
    if value:
        # Mask sensitive values
        if "KEY" in var or "PASSWORD" in var or "TOKEN" in var:
            display = f"{value[:10]}..." if len(value) > 10 else "***"
        else:
            display = value[:50] + "..." if len(value) > 50 else value
        print(f"  ✓ {var}: {display}")
    else:
        print(f"  ✗ {var}: Not set")

# 5. Test database connection
print("\n💾 Testing database connection...")
try:
    from ops_copilot.db.supabase_adapter import get_supabase_adapter
    adapter = get_supabase_adapter()
    print("  ✓ Supabase adapter initialized")
except Exception as e:
    print(f"  ✗ Database connection failed: {str(e)[:100]}")

# 6. Test AWS Bedrock
print("\n☁️  Testing AWS Bedrock...")
try:
    import boto3
    bedrock = boto3.client(
        service_name="bedrock-runtime",
        region_name=os.getenv("AWS_REGION", "us-west-2")
    )
    print("  ✓ Bedrock client initialized")
    
    # Try to list models (this will fail if credentials are expired)
    try:
        # This is a lightweight call to test credentials
        bedrock.list_foundation_models(byProvider="anthropic")
        print("  ✓ AWS credentials are valid")
    except Exception as e:
        if "ExpiredToken" in str(e) or "expired" in str(e).lower():
            print(f"  ⚠️  AWS credentials expired: {str(e)[:100]}")
        else:
            print(f"  ⚠️  AWS Bedrock test failed: {str(e)[:100]}")
except Exception as e:
    print(f"  ✗ Bedrock initialization failed: {str(e)[:100]}")

# 7. Test ML agents
print("\n🧠 Testing ML agents...")
try:
    from ops_copilot.agents.lstm_agents import SimpleCongestionAgent
    agent = SimpleCongestionAgent()
    print("  ✓ Congestion agent initialized")
except Exception as e:
    print(f"  ✗ Congestion agent failed: {str(e)[:100]}")

try:
    from ops_copilot.agents.lstm_agents import SimpleUptimeAgent
    agent = SimpleUptimeAgent()
    print("  ✓ Uptime agent initialized")
except Exception as e:
    print(f"  ✗ Uptime agent failed: {str(e)[:100]}")

print("\n" + "=" * 60)
print("HEALTH CHECK COMPLETE")
print("=" * 60)
