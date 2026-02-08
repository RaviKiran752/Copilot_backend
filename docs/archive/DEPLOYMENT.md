# DEPLOYMENT GUIDE

Comprehensive guide for deploying Ops Copilot to production AWS infrastructure.

---

## 📋 Pre-Deployment Checklist

### AWS Account Setup
- [ ] AWS account with permissions for:
  - Aurora RDS (PostgreSQL)
  - Bedrock (Claude access)
  - Secrets Manager
  - IAM roles/policies
- [ ] AWS credentials configured locally
- [ ] Region selected (e.g., us-west-2)

### Infrastructure Ready
- [ ] Aurora RDS cluster created and running
- [ ] Database security group allows inbound on port 5432
- [ ] Database credentials stored in Secrets Manager (optional but recommended)
- [ ] Bedrock API access verified (check quotas in your region)

### Local Development
- [ ] Python 3.10+ installed
- [ ] PyTorch models available:
  - `best_model.pt` (congestion model)
  - `best_soc_model.pt` (uptime model)
- [ ] Dependencies installed: `pip install -r requirements.txt`

---

## 🚀 Step-by-Step Deployment

### Phase 1: Environment Configuration

**1.1 Create `.env` file** (already done in your case)

Copy the provided `.env` template and fill in your values:

```bash
cd /path/to/backend
# Edit .env with your AWS credentials and database details
nano .env  # or use your editor
```

**Key variables to verify:**
```
AWS_REGION=us-west-2
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0
DB_SECRET_ARN=arn:aws:secretsmanager:...  # or use direct credentials
```

**1.2 Validate environment**

```bash
python -m ops_copilot.setup validate
```

Expected output:
```
ENVIRONMENT VALIDATION
============================================================
  ✓ aws_credentials
  ✓ aws_region
  ✓ bedrock_model
  ✓ database
  ✓ ml_service

✓ ALL CHECKS PASSED
```

### Phase 2: Database Initialization

**2.1 Create database tables**

```bash
python -m ops_copilot.setup init
```

This creates:
- `stations`
- `chargers`
- `congestion_predictions`
- `uptime_predictions`
- `inventory_forecasts`
- `alerts`
- `recommendations`
- `execution_logs`

**2.2 (Optional) Seed sample data**

```bash
python -m ops_copilot.setup init --seed
```

Creates 5 sample stations with 3 chargers each.

**2.3 Verify database**

```bash
python -m ops_copilot.setup stats
```

Expected output:
```
Database Statistics:
  Stations: 5
  Chargers: 15
  Active Alerts: 0
  Total Alerts: 0
```

### Phase 3: System Health Check

**3.1 Run full health check**

```bash
python -m ops_copilot.setup health
```

Expected output:
```
System Health:
  Database: ✓
  Models: ✓
  Bedrock: ✓
  Status: ✓ HEALTHY
```

### Phase 4: Deploy Services

#### Option A: Docker Deployment (Recommended)

**4A.1 Create Dockerfile**

```dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Expose ports
EXPOSE 8000  # FastAPI
EXPOSE 50051 # gRPC

# Start application
CMD ["uvicorn", "ops_copilot.api:app", "--host", "0.0.0.0", "--port", "8000"]
```

**4A.2 Build image**

```bash
docker build -t ops-copilot:latest .
```

**4A.3 Run container**

```bash
docker run \
  --env-file .env \
  -p 8000:8000 \
  -p 50051:50051 \
  ops-copilot:latest
```

#### Option B: EC2 Deployment

**4B.1 SSH to EC2 instance**

```bash
ssh -i your-key.pem ec2-user@your-instance.compute.amazonaws.com
```

**4B.2 Clone repository**

```bash
git clone https://github.com/your-org/ops-copilot.git
cd ops-copilot/backend
```

**4B.3 Install dependencies**

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**4B.4 Copy `.env` and models**

```bash
# Copy .env file securely
scp -i your-key.pem .env ec2-user@your-instance:~/ops-copilot/backend/

# Copy model files
scp -i your-key.pem models/*.pt ec2-user@your-instance:~/ops-copilot/backend/models/
```

**4B.5 Initialize database**

```bash
python -m ops_copilot.setup init
```

**4B.6 Start application with systemd**

Create `/etc/systemd/system/ops-copilot.service`:

```ini
[Unit]
Description=Ops Copilot Service
After=network.target

[Service]
Type=simple
User=ec2-user
WorkingDirectory=/home/ec2-user/ops-copilot/backend
Environment="PATH=/home/ec2-user/ops-copilot/backend/venv/bin"
EnvironmentFile=/home/ec2-user/ops-copilot/backend/.env
ExecStart=/home/ec2-user/ops-copilot/backend/venv/bin/uvicorn ops_copilot.api:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Start service:

```bash
sudo systemctl daemon-reload
sudo systemctl start ops-copilot
sudo systemctl enable ops-copilot  # Auto-start on reboot
```

### Phase 5: API Deployment

**5.1 Create FastAPI app** (`ops_copilot/api.py`)

```python
from fastapi import FastAPI
from ops_copilot.main import orchestrator, health_check

app = FastAPI(title="Ops Copilot API")

@app.get("/health")
def get_health():
    return health_check()

@app.get("/alerts")
def get_alerts():
    return orchestrator.alert_manager.get_alert_summary()

@app.post("/run-cycle")
def run_cycle(station_data: dict, device_data: dict):
    return orchestrator.run_full_prediction_cycle(station_data, device_data)
```

**5.2 Deploy with gunicorn (production)**

```bash
pip install gunicorn
gunicorn ops_copilot.api:app -w 4 -b 0.0.0.0:8000
```

**5.3 Put behind load balancer (AWS ALB)**

- Create Application Load Balancer
- Point to target group on port 8000
- Configure SSL/TLS certificate
- Set up health check: `/health`

### Phase 6: Scheduler Deployment

**6.1 For local/development:**

Use APScheduler (already in requirements.txt):

```python
from apscheduler.schedulers.background import BackgroundScheduler
from ops_copilot.scheduler.inventory_cron import run_inventory_rebalancing

scheduler = BackgroundScheduler()
scheduler.add_job(
    run_inventory_rebalancing,
    'cron',
    hour=2,  # 2 AM
    minute=0
)
scheduler.start()
```

**6.2 For production (AWS):**

Use **EventBridge + Lambda** to trigger scheduler:

Create Lambda function:

```python
def lambda_handler(event, context):
    from ops_copilot.scheduler.inventory_cron import run_inventory_rebalancing
    result = run_inventory_rebalancing()
    return {
        'statusCode': 200,
        'body': result
    }
```

Create EventBridge rule:

```
Schedule: cron(0 2 * * ? *)  # 2 AM UTC daily
Target: ops-copilot-scheduler Lambda
```

### Phase 7: Monitoring & Logging

**7.1 CloudWatch Logs**

```python
import logging
import watchtower

logging.basicConfig(
    handlers=[
        watchtower.CloudWatchLogHandler(
            log_group='ops-copilot',
            stream_name='predictions'
        )
    ],
    level=logging.INFO
)
```

**7.2 CloudWatch Metrics**

```python
import boto3

cloudwatch = boto3.client('cloudwatch')

cloudwatch.put_metric_data(
    Namespace='OpsCopilot',
    MetricData=[
        {
            'MetricName': 'AlertsCreated',
            'Value': alert_count,
            'Unit': 'Count'
        }
    ]
)
```

**7.3 X-Ray Tracing** (optional)

```python
from aws_xray_sdk.core import xray_recorder

@xray_recorder.capture('predict_congestion')
def predict_congestion(...):
    ...
```

---

## 📊 Post-Deployment Verification

### 1. Test API Endpoints

```bash
# Health check
curl http://your-api.com/health

# Get alerts
curl http://your-api.com/alerts

# Run prediction cycle
curl -X POST http://your-api.com/run-cycle \
  -H "Content-Type: application/json" \
  -d '{"station_data": {...}, "device_data": {...}}'
```

### 2. Check Database

```python
from ops_copilot.db.engine import db_engine
from ops_copilot.db.queries import ExecutionLogQueries

with db_engine.session_generator() as session:
    logs = ExecutionLogQueries.get_execution_history(session, 'full_prediction_cycle', hours=1)
    print(f"Recent executions: {len(logs)}")
    for log in logs[:3]:
        print(f"  {log.task_name}: {log.status} ({log.duration_ms}ms)")
```

### 3. Monitor Logs

```bash
# CloudWatch Logs Insights query
fields @timestamp, @message
| filter @message like /ERROR|CRITICAL/
| stats count() by @message
```

---

## 🔧 Configuration for Production

### Database Optimization

```python
# In config.py for production:
DB_POOL_SIZE = 20
DB_MAX_OVERFLOW = 40
DB_POOL_RECYCLE = 3600
DB_ECHO = False  # Disable SQL logging
```

### Alert Settings

```python
# From your .env:
CONGESTION_THRESHOLD = 0.85        # Adjust based on operations
UPTIME_RISK_THRESHOLD = 0.40       # Alert when uptime < 40%
ALERT_COOLDOWN_MINUTES = 15        # Prevent alert spam
ALERT_DEDUPLICATION_WINDOW = 30    # 30-minute dedup window
```

### Model Serving

```python
# Option 1: Load from S3
MODEL_BUCKET = 's3://ops-copilot-models'
CONGESTION_MODEL_PATH = f'{MODEL_BUCKET}/best_model.pt'
SOC_UPTIME_MODEL_PATH = f'{MODEL_BUCKET}/best_soc_model.pt'

# Option 2: Load from local (if on EC2)
CONGESTION_MODEL_PATH = '/opt/models/best_model.pt'
SOC_UPTIME_MODEL_PATH = '/opt/models/best_soc_model.pt'
```

---

## 🔐 Security Checklist

- [ ] AWS credentials in `.env` are never committed to git
- [ ] Use IAM roles instead of hardcoded credentials when possible
- [ ] Enable encryption at rest (RDS, Secrets Manager)
- [ ] Enable encryption in transit (TLS for database, API)
- [ ] Restrict security groups:
  - RDS: Only from application server
  - API: Only from load balancer
  - gRPC: Only from authorized clients
- [ ] Enable MFA on AWS account
- [ ] Regular password rotation (Secrets Manager)
- [ ] Audit logs enabled (CloudTrail)
- [ ] VPC security groups properly configured

---

## 📈 Scaling Considerations

### Horizontal Scaling

```bash
# Deploy multiple API instances behind load balancer
# Each instance shares the same RDS database

# Auto-scaling with ECS:
- Min tasks: 2
- Max tasks: 10
- Target CPU: 70%
- Target Memory: 80%
```

### Database Scaling

```python
# Connection pooling reduces database load
# For high throughput:
- Enable read replicas for queries
- Use Aurora auto-scaling
- Consider caching layer (Redis)
```

### Model Optimization

```python
# For faster predictions:
- Quantize models (reduce size)
- Use batch inference
- Consider ONNX runtime for CPU inference
```

---

## 🆘 Troubleshooting

### Application won't start

```bash
# Check logs
tail -f /var/log/ops-copilot.log

# Test environment
python -m ops_copilot.setup validate

# Test database
python -c "from ops_copilot.db.engine import db_engine; print(db_engine.health_check())"
```

### Predictions not being generated

```bash
# Check if scheduler is running
ps aux | grep ops-copilot

# Check execution logs
python -m ops_copilot.setup stats

# Check CloudWatch Logs
aws logs tail /aws/lambda/ops-copilot-scheduler --follow
```

### Database connection issues

```bash
# Test connection string
python -c "from ops_copilot.config_loader import config_loader; print(config_loader.build_database_url())"

# Verify AWS Secrets Manager
aws secretsmanager get-secret-value --secret-id your-secret-arn
```

### Bedrock errors

```bash
# Check Bedrock access
aws bedrock list-foundation-models --region us-west-2

# Check quotas
aws service-quotas list-service-quotas --service-code bedrock
```

---

## 📞 Support & Monitoring

### Daily Health Checks

```bash
# Automated daily health check
0 8 * * * /home/ec2-user/ops-copilot/backend/venv/bin/python -m ops_copilot.setup health
```

### Weekly Reports

```bash
# Generate weekly summary
aws logs insights \
  --log-group-name /aws/ops-copilot \
  --start-time $(date -d '7 days ago' +%s) \
  --query 'select count(*) as predictions, count(distinct alert_type) as alert_types group by date_trunc(\'day\', @timestamp)'
```

---

**Deployment Ready!** ✅

For additional support, check `README.md` or `QUICKSTART.md`.
