# Docker Deployment Guide

Complete guide for deploying the Agentic System PoC using Docker and Docker Compose.

## Overview

The system supports containerized deployment with Docker, providing:
- **Isolated Environment**: Consistent runtime across different systems
- **Easy Deployment**: One-command startup with Docker Compose
- **Volume Persistence**: Configuration and logs persist across container restarts
- **Health Monitoring**: Built-in health checks and restart policies
- **Scalable Architecture**: Ready for container orchestration

## Quick Start

### Prerequisites
- Docker 20.10+ and Docker Compose 2.0+
- Google API key for Gemini models

### Basic Deployment

1. **Set up environment:**
   ```bash
   # Copy environment template
   cp .env.example .env
   
   # Edit with your API key
   echo "GOOGLE_API_KEY=your_api_key_here" >> .env
   ```

2. **Deploy with Docker Compose:**
   ```bash
   # Build and start
   docker-compose up --build
   
   # Run in background
   docker-compose up -d --build
   ```

3. **Verify deployment:**
   ```bash
   # Check status
   docker-compose ps
   
   # View logs
   docker-compose logs -f
   
   # Test API
   curl http://localhost:8000/health
   ```

## Docker Configuration

### Dockerfile Analysis

```dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    curl \  # Added for health checks
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better Docker layer caching
COPY requirements.txt ./

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ app/
COPY data/ data/

# Create logs directory
RUN mkdir -p logs

# Set environment variables
ENV PYTHONPATH=/app
ENV DATA_DIR=/app/data
ENV LOG_DIR=/app/logs

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# Run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose Configuration

```yaml
version: '3.8'

services:
  agentic-api:
    build: .
    container_name: agentic-system
    ports:
      - "8000:8000"
    environment:
      # Data and logging directories
      - DATA_DIR=/app/data
      - LOG_DIR=/app/logs
      
      # LLM configuration
      - MODEL_PROVIDER=google
      - MODEL_NAME=gemini-2.5-flash
      - GOOGLE_API_KEY=${GOOGLE_API_KEY}
      
      # Server configuration
      - HOST=0.0.0.0
      - PORT=8000
      - LOG_LEVEL=INFO
      
    volumes:
      # Persist configuration and logs
      - ./data:/app/data
      - ./logs:/app/logs
      
    restart: unless-stopped
    
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 10s

networks:
  default:
    name: agentic-system
```

## Advanced Deployment Options

### Production Deployment

**docker-compose.prod.yml:**
```yaml
version: '3.8'

services:
  agentic-api:
    build: 
      context: .
      target: production
    container_name: agentic-system-prod
    ports:
      - "8000:8000"
    environment:
      - GOOGLE_API_KEY=${GOOGLE_API_KEY}
      - LOG_LEVEL=INFO
      - ENVIRONMENT=production
    volumes:
      - ./data:/app/data:ro          # Read-only config
      - ./logs:/app/logs
      - ./backups:/app/backups       # Backup directory
    restart: always
    
    # Resource limits
    deploy:
      resources:
        limits:
          memory: 2G
          cpus: '1.0'
        reservations:
          memory: 1G
          cpus: '0.5'
    
    # Security settings
    security_opt:
      - no-new-privileges:true
    read_only: true
    tmpfs:
      - /tmp
    
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 30s

  # Reverse proxy
  nginx:
    image: nginx:alpine
    container_name: agentic-nginx
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - agentic-api
    restart: always

volumes:
  logs:
    driver: local
  data:
    driver: local
```

### Multi-Instance Deployment

For high availability and load distribution:

```yaml
version: '3.8'

services:
  agentic-api-1:
    build: .
    container_name: agentic-system-1
    ports:
      - "8001:8000"
    environment:
      - GOOGLE_API_KEY=${GOOGLE_API_KEY}
      - INSTANCE_ID=instance_1
    volumes:
      - ./data:/app/data:ro
      - ./logs/instance1:/app/logs

  agentic-api-2:
    build: .
    container_name: agentic-system-2
    ports:
      - "8002:8000"
    environment:
      - GOOGLE_API_KEY=${GOOGLE_API_KEY}
      - INSTANCE_ID=instance_2
    volumes:
      - ./data:/app/data:ro
      - ./logs/instance2:/app/logs

  # Load balancer
  haproxy:
    image: haproxy:alpine
    container_name: agentic-lb
    ports:
      - "8000:8000"
    volumes:
      - ./haproxy.cfg:/usr/local/etc/haproxy/haproxy.cfg:ro
    depends_on:
      - agentic-api-1
      - agentic-api-2
    restart: always
```

## Volume Management

### Persistent Storage

The system uses volumes for:

1. **Configuration (`./data`)**: Agent, role, policy, and tool definitions
2. **Logs (`./logs`)**: JSONL log files for events, decisions, and errors
3. **State (`./data/state`)**: Runtime state and snapshots

### Volume Configuration

```bash
# Create named volumes
docker volume create agentic-data
docker volume create agentic-logs

# Use in compose
volumes:
  - agentic-data:/app/data
  - agentic-logs:/app/logs
```

### Backup and Restore

```bash
# Backup configuration
docker run --rm \
  -v agentic-data:/data \
  -v $(pwd):/backup \
  alpine tar czf /backup/config-backup.tar.gz /data

# Backup logs
docker run --rm \
  -v agentic-logs:/logs \
  -v $(pwd):/backup \
  alpine tar czf /backup/logs-backup.tar.gz /logs

# Restore configuration
docker run --rm \
  -v agentic-data:/data \
  -v $(pwd):/backup \
  alpine tar xzf /backup/config-backup.tar.gz -C /
```

## Environment Configuration

### Environment Variables

**Core Configuration:**
```bash
# LLM Settings
GOOGLE_API_KEY=your_api_key_here
MODEL_PROVIDER=google
MODEL_NAME=gemini-2.5-flash

# Server Settings  
HOST=0.0.0.0
PORT=8000
LOG_LEVEL=INFO

# Directory Settings
DATA_DIR=/app/data
LOG_DIR=/app/logs

# Instance Settings
INSTANCE_ID=instance_1
ENVIRONMENT=production
```

**Advanced Configuration:**
```bash
# Performance Tuning
UVICORN_WORKERS=1
MAX_CONCURRENT_REQUESTS=100
REQUEST_TIMEOUT=300

# Monitoring
ENABLE_METRICS=true
METRICS_PORT=9090
HEALTH_CHECK_INTERVAL=30

# Security
CORS_ORIGINS=http://localhost:3000,https://yourdomain.com
API_KEY_REQUIRED=false
RATE_LIMIT_REQUESTS=1000
```

### Environment Files

**`.env.development`:**
```bash
GOOGLE_API_KEY=dev_key_here
LOG_LEVEL=DEBUG
ENVIRONMENT=development
ENABLE_DEBUG_LOGS=true
```

**`.env.production`:**
```bash
GOOGLE_API_KEY=prod_key_here
LOG_LEVEL=INFO
ENVIRONMENT=production
ENABLE_METRICS=true
CORS_ORIGINS=https://yourdomain.com
```

**`.env.testing`:**
```bash
GOOGLE_API_KEY=test_key_here
LOG_LEVEL=DEBUG
ENVIRONMENT=testing
MOCK_LLM_RESPONSES=true
```

## Container Orchestration

### Docker Swarm

**stack.yml:**
```yaml
version: '3.8'

services:
  agentic-api:
    image: agentic-system:latest
    ports:
      - "8000:8000"
    environment:
      - GOOGLE_API_KEY_FILE=/run/secrets/google_api_key
    secrets:
      - google_api_key
    volumes:
      - data:/app/data
      - logs:/app/logs
    deploy:
      replicas: 3
      restart_policy:
        condition: on-failure
        delay: 5s
        max_attempts: 3
      update_config:
        parallelism: 1
        delay: 10s
      placement:
        constraints:
          - node.role == worker

secrets:
  google_api_key:
    file: ./google_api_key.txt

volumes:
  data:
    driver: local
  logs:
    driver: local
```

### Kubernetes

**deployment.yaml:**
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: agentic-system
spec:
  replicas: 3
  selector:
    matchLabels:
      app: agentic-system
  template:
    metadata:
      labels:
        app: agentic-system
    spec:
      containers:
      - name: agentic-api
        image: agentic-system:latest
        ports:
        - containerPort: 8000
        env:
        - name: GOOGLE_API_KEY
          valueFrom:
            secretKeyRef:
              name: google-api-key
              key: key
        volumeMounts:
        - name: config-volume
          mountPath: /app/data
          readOnly: true
        - name: logs-volume
          mountPath: /app/logs
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
      volumes:
      - name: config-volume
        configMap:
          name: agentic-config
      - name: logs-volume
        emptyDir: {}
```

## Monitoring and Observability

### Container Metrics

```bash
# Monitor container stats
docker stats agentic-system

# View resource usage
docker-compose top

# Check container health
docker inspect --format='{{.State.Health.Status}}' agentic-system
```

### Log Management

```bash
# View logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f agentic-api

# Log rotation with Docker
docker run --rm \
  -v /var/lib/docker/containers:/var/lib/docker/containers:ro \
  -v /var/log:/var/log \
  logrotate/logrotate
```

### Health Monitoring

The container includes comprehensive health checks:

```bash
# Check health status
curl -f http://localhost:8000/health

# Docker health check
docker inspect --format='{{range .State.Health.Log}}{{.Output}}{{end}}' agentic-system
```

## Security Best Practices

### Container Security

```dockerfile
# Use non-root user
RUN adduser --disabled-password --gecos '' --uid 1001 appuser
USER appuser

# Security options in compose
security_opt:
  - no-new-privileges:true
read_only: true
tmpfs:
  - /tmp:noexec,nosuid,size=100m
```

### Secret Management

```bash
# Use Docker secrets
echo "your_api_key" | docker secret create google_api_key -

# Use in compose
secrets:
  google_api_key:
    external: true

services:
  agentic-api:
    secrets:
      - google_api_key
    environment:
      - GOOGLE_API_KEY_FILE=/run/secrets/google_api_key
```

### Network Security

```yaml
networks:
  frontend:
    driver: bridge
  backend:
    driver: bridge
    internal: true  # No external access

services:
  agentic-api:
    networks:
      - backend
  nginx:
    networks:
      - frontend
      - backend
```

## Troubleshooting

### Common Issues

**1. Container won't start:**
```bash
# Check logs
docker-compose logs agentic-api

# Check container status
docker ps -a

# Inspect container
docker inspect agentic-system
```

**2. Health check failures:**
```bash
# Test health endpoint
curl -v http://localhost:8000/health

# Check container health
docker inspect --format='{{.State.Health}}' agentic-system
```

**3. Volume permission issues:**
```bash
# Fix permissions
sudo chown -R 1001:1001 ./data ./logs

# Or use named volumes
docker volume create agentic-data
docker volume create agentic-logs
```

**4. API key issues:**
```bash
# Verify environment variable
docker exec agentic-system env | grep GOOGLE_API_KEY

# Test API key
docker exec agentic-system python -c "import os; print(os.getenv('GOOGLE_API_KEY'))"
```

### Performance Tuning

**Resource Limits:**
```yaml
deploy:
  resources:
    limits:
      memory: 2G
      cpus: '1.0'
    reservations:
      memory: 1G
      cpus: '0.5'
```

**Optimize Build:**
```dockerfile
# Multi-stage build
FROM python:3.11-slim as builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --user -r requirements.txt

FROM python:3.11-slim as runtime
WORKDIR /app
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH
COPY app/ app/
COPY data/ data/
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Maintenance Operations

### Updates and Rollbacks

```bash
# Update application
docker-compose build --no-cache
docker-compose up -d

# Rollback to previous version
docker tag agentic-system:latest agentic-system:backup
docker-compose down
docker-compose up -d
```

### Backup Operations

```bash
# Automated backup script
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
docker run --rm \
  -v agentic-data:/data \
  -v agentic-logs:/logs \
  -v $(pwd)/backups:/backup \
  alpine sh -c "
    tar czf /backup/agentic-backup-$DATE.tar.gz /data /logs
    find /backup -name '*.tar.gz' -mtime +7 -delete
  "
```

### Log Rotation

```yaml
# Add to docker-compose.yml
logging:
  driver: "json-file"
  options:
    max-size: "100m"
    max-file: "3"
```

This completes the comprehensive Docker deployment documentation, covering everything from basic deployment to advanced orchestration and security practices.