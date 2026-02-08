
# Base image
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Copy requirements (assuming relative to backend root)
COPY requirements.txt .

# Install dependencies
# Added httpx, feedparser, langgraph manually as they might be missing in older reqs
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install httpx feedparser langgraph

# Copy source code
COPY . .

# Set python path
ENV PYTHONPATH=/app

# Default command (overridden in docker-compose)
CMD ["python", "start_microservices.py"]
