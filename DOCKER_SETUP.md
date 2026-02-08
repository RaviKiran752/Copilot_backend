# Docker Setup for Linux (Without Docker Desktop)

## Issue
Docker Desktop was removed, so we need to use the native Docker daemon.

## Solution 1: Start Docker Daemon (Recommended)

### 1. Start Docker Service
```bash
sudo systemctl start docker
```

### 2. Enable Docker to Start on Boot (Optional)
```bash
sudo systemctl enable docker
```

### 3. Add Your User to Docker Group (Avoid sudo)
```bash
sudo usermod -aG docker $USER
newgrp docker  # Activate the changes
```

### 4. Verify Docker is Running
```bash
docker ps
```

### 5. Fix docker-compose.yml (Remove obsolete version)
Edit `docker/docker-compose.yml` and remove the first line:
```yaml
version: '3.8'  # ← Remove this line
```

### 6. Start PostgreSQL
```bash
docker-compose -f docker/docker-compose.yml up -d postgres
```

## Solution 2: Use Docker Run Directly

If docker-compose still has issues, run PostgreSQL directly:

```bash
docker run -d \
  --name ops-copilot-db \
  -e POSTGRES_USER=copilot \
  -e POSTGRES_PASSWORD=copilot123 \
  -e POSTGRES_DB=operations_copilot \
  -p 5432:5432 \
  -v $(pwd)/docker/init.sql:/docker-entrypoint-initdb.d/init.sql \
  postgres:15-alpine
```

### Check if it's running:
```bash
docker ps
```

### View logs:
```bash
docker logs ops-copilot-db
```

### Stop the container:
```bash
docker stop ops-copilot-db
docker rm ops-copilot-db
```

## Solution 3: Install PostgreSQL Natively (No Docker)

If you prefer not to use Docker:

### Install PostgreSQL
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
```

### Start PostgreSQL
```bash
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

### Create Database and User
```bash
sudo -u postgres psql

-- In psql:
CREATE USER copilot WITH PASSWORD 'copilot123';
CREATE DATABASE operations_copilot OWNER copilot;
GRANT ALL PRIVILEGES ON DATABASE operations_copilot TO copilot;
\q
```

### Run Init Script
```bash
psql -h localhost -U copilot -d operations_copilot -f docker/init.sql
```

### Update .env
No changes needed - already configured for localhost:5432

## Quick Test

After starting PostgreSQL (any method):

```bash
# Test connection
psql -h localhost -p 5432 -U copilot -d operations_copilot

# Or test with Python
python scripts/health_check.py
```

## Troubleshooting

### "Cannot connect to Docker daemon"
```bash
# Check if Docker is running
sudo systemctl status docker

# If not running
sudo systemctl start docker
```

### "Permission denied"
```bash
# Add user to docker group
sudo usermod -aG docker $USER
newgrp docker
```

### "Port 5432 already in use"
```bash
# Check what's using the port
sudo lsof -i :5432

# If it's another PostgreSQL, stop it
sudo systemctl stop postgresql
```

## Recommended Approach

**For development:** Use Docker (Solution 1 or 2)
- Easy to start/stop
- Isolated from system
- Matches production setup

**For production:** Use native PostgreSQL (Solution 3)
- Better performance
- Easier to manage
- Standard deployment

## Next Steps

Once PostgreSQL is running:

1. Test the backend:
   ```bash
   python src/main.py
   ```

2. Check health:
   ```bash
   curl http://localhost:8000/health
   ```

3. View API docs:
   ```bash
   open http://localhost:8000/docs
   ```
