# Setup and Configuration Guide

Complete guide for setting up, configuring, and customizing the Agentic System PoC.

## Prerequisites

### System Requirements
- **Python**: 3.11 or higher
- **Memory**: Minimum 4GB RAM (8GB+ recommended for multiple instances)
- **Storage**: 1GB for logs and configuration files
- **Network**: Internet access for Google Gemini API calls

### Required Services
- **Google Cloud Platform**: Account with Gemini API access
- **Docker** (optional): For containerized deployment

## Quick Setup

### 1. Environment Setup

```bash
# Clone or download the project
cd agentic-system-poc

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. API Key Configuration

Create environment file:
```bash
cp .env.example .env
```

Edit `.env` file:
```bash
# Google API Configuration
GOOGLE_API_KEY=your_gemini_api_key_here

# Optional: System Configuration
LOG_LEVEL=INFO
API_HOST=0.0.0.0
API_PORT=8000
```

**Getting Google API Key:**
1. Go to [Google AI Studio](https://aistudio.google.com/)
2. Sign in with your Google account
3. Click "Get API key" 
4. Create new API key or use existing one
5. Copy the API key to your `.env` file

### 3. Verify Installation

```bash
# Test the system
python -m app.main
```

You should see:
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 4. Test Basic Functionality

In another terminal:
```bash
# Check system health
curl http://localhost:8000/health

# Submit a test event
curl -X POST "http://localhost:8000/events" \
  -H "Content-Type: application/json" \
  -d '{
    "type": "incoming_task",
    "payload": {
      "title": "Test task",
      "priority": "high_impact"
    }
  }'

# Check agent status
curl http://localhost:8000/agents
```

## Configuration Deep Dive

### Agent Configuration (`data/config/agents.json`)

```json
{
  "agents": [
    {
      "id": "planner_1",                    // Unique agent identifier
      "role": "planner",                    // Reference to role definition
      "name": "Strategic Planner",          // Human-readable name
      "instances": 2,                       // Number of concurrent instances
      "subscriptions": [                    // Event types to process
        "incoming_task",
        "info_available"
      ],
      "custom_instructions": [              // Agent-specific guidelines
        "Prioritize tasks tagged as high_impact.",
        "Create detailed plans with clear steps.",
        "Defer execution to executors; produce plan and emit plan_ready."
      ],
      "collaborators": ["executor_1"],      // RACI collaborators
      "policy_overrides": [                 // Role policy overrides
        {
          "policy_id": "task_handling",
          "override_value": "always_create_plan"
        }
      ]
    }
  ]
}
```

**Key Configuration Options:**

- **instances**: Controls concurrency (1-10 recommended)
- **subscriptions**: Event types the agent responds to
- **custom_instructions**: Specific behavioral guidelines
- **collaborators**: Other agents this agent works with
- **policy_overrides**: Override role-level policies

### Role Configuration (`data/config/roles.json`)

```json
{
  "roles": [
    {
      "id": "planner",
      "name": "Task Planner",
      "description": "Creates detailed plans for incoming tasks",
      "allowed_tools": [                    // Tools this role can use
        "plan_writer",
        "search",
        "notification"
      ],
      "data_access_scopes": [               // Data access permissions
        "shared_memory",
        "task_data",
        "planning_resources"
      ],
      "permissions": [                      // Additional permissions
        "emit_plan_ready",
        "request_information",
        "update_shared_memory"
      ]
    }
  ]
}
```

### Policy Configuration (`data/config/policies.json`)

```json
{
  "company_policies": [
    {
      "id": "data_privacy",
      "title": "Data Privacy Protection",
      "description": "Never expose or log customer personal information",
      "rules": [
        "Do not include personal identifiers in logs",
        "Sanitize customer data in tool parameters",
        "Require explicit consent for data processing"
      ],
      "enforcement_level": "strict"
    }
  ],
  "role_policies": {
    "planner": [
      {
        "id": "planning_standards",
        "title": "Planning Standards",
        "rules": [
          "All plans must include clear success criteria",
          "High-impact tasks require detailed breakdown",
          "Plans must specify responsible roles for each step"
        ]
      }
    ]
  }
}
```

### Tool Configuration (`data/config/tools.json`)

```json
{
  "tools": [
    {
      "id": "plan_writer",
      "name": "Plan Writer",
      "description": "Creates structured plans for tasks",
      "parameters": {
        "type": "object",
        "properties": {
          "plan": {
            "type": "string",
            "description": "Detailed plan content"
          }
        },
        "required": ["plan"]
      },
      "timeout_seconds": 30
    }
  ]
}
```

### RACI Matrix (`data/config/raci.json`)

```json
{
  "interactions": [
    {
      "event_type": "incoming_task",
      "responsible": ["planner"],          // Who does the work
      "accountable": ["planner"],          // Who is ultimately responsible
      "consulted": [],                     // Who provides input
      "informed": ["executor"]             // Who needs to know
    },
    {
      "event_type": "plan_ready", 
      "responsible": ["executor"],
      "accountable": ["executor"],
      "consulted": ["planner"],
      "informed": []
    }
  ]
}
```

## Advanced Configuration

### Scaling for High Throughput

For high-volume processing:

```json
{
  "id": "high_throughput_processor",
  "instances": 8,                        // More instances
  "subscriptions": ["batch_data", "streaming_data"],
  "custom_instructions": [
    "Process events efficiently with minimal latency",
    "Batch similar operations when possible",
    "Emit progress updates every 100 items"
  ]
}
```

### Specialized Agent Roles

**Quality Assurance Agent:**
```json
{
  "id": "qa_specialist",
  "role": "quality_checker",
  "instances": 2,
  "subscriptions": ["task_completed", "deliverable_ready"],
  "custom_instructions": [
    "Verify all deliverables meet quality standards",
    "Check compliance with company policies",
    "Escalate quality issues immediately"
  ]
}
```

**Escalation Handler:**
```json
{
  "id": "escalation_manager", 
  "role": "manager",
  "instances": 1,                        // Single instance for consistency
  "subscriptions": ["escalation", "critical_alert"],
  "custom_instructions": [
    "Handle all escalations within 5 minutes",
    "Notify relevant stakeholders immediately", 
    "Document resolution steps"
  ]
}
```

### Custom Event Types

Add new event types by updating agent subscriptions:

```json
{
  "subscriptions": [
    "custom_workflow_start",
    "data_validation_required", 
    "approval_needed",
    "scheduled_maintenance"
  ]
}
```

## Environment-Specific Setup

### Development Environment

```bash
# .env.development
GOOGLE_API_KEY=your_dev_key
LOG_LEVEL=DEBUG
API_PORT=8001

# Enable hot reload
uvicorn app.main:app --reload --port 8001
```

### Production Environment

```bash
# .env.production
GOOGLE_API_KEY=your_prod_key
LOG_LEVEL=INFO
API_PORT=8000

# Run with gunicorn for production
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Docker Setup

**Build and run:**
```bash
# Build image
docker build -t agentic-system .

# Run with environment file
docker run -d \
  --name agentic-system \
  --env-file .env \
  -p 8000:8000 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  agentic-system
```

**Docker Compose setup:**
```yaml
version: '3.8'

services:
  agentic-system:
    build: .
    ports:
      - "8000:8000"
    environment:
      - GOOGLE_API_KEY=${GOOGLE_API_KEY}
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
```

## Performance Tuning

### Instance Configuration Guidelines

**CPU-bound tasks:**
```json
{
  "instances": 4,  // Number of CPU cores
  "custom_instructions": [
    "Use efficient algorithms for data processing",
    "Minimize computation in decision logic"
  ]
}
```

**I/O-bound tasks:**
```json
{
  "instances": 12,  // 2-3x CPU cores for I/O wait
  "custom_instructions": [
    "Use async operations when possible",
    "Implement proper timeout handling"
  ]
}
```

**Memory-intensive tasks:**
```json
{
  "instances": 2,  // Fewer instances to manage memory
  "custom_instructions": [
    "Process data in chunks",
    "Clear large objects after use"
  ]
}
```

### System Resource Monitoring

```bash
# Monitor resource usage
docker stats agentic-system

# Check log growth
du -h logs/

# Monitor API performance
curl -w "Time: %{time_total}s\n" http://localhost:8000/health
```

## Troubleshooting Setup Issues

### 1. API Key Problems

**Symptom:** LLM API errors
```bash
# Test API key directly
curl -X POST \
  -H "Authorization: Bearer $GOOGLE_API_KEY" \
  -H "Content-Type: application/json" \
  https://generativelanguage.googleapis.com/v1/models
```

**Solutions:**
- Verify API key format and permissions
- Check Google Cloud billing and quotas
- Ensure Gemini API is enabled

### 2. Import/Module Errors

**Symptom:** Python import failures
```bash
# Check Python path
python -c "import sys; print('\n'.join(sys.path))"

# Verify package installation
pip list | grep -E "(langchain|fastapi|pydantic)"
```

**Solutions:**
- Activate virtual environment
- Reinstall requirements: `pip install -r requirements.txt --force-reinstall`
- Check Python version compatibility

### 3. Configuration Errors

**Symptom:** Agent configuration loading failures
```bash
# Validate JSON syntax
python -m json.tool data/config/agents.json
python -m json.tool data/config/roles.json
```

**Solutions:**
- Fix JSON syntax errors
- Verify required fields are present
- Check file permissions

### 4. Port Conflicts

**Symptom:** "Address already in use" errors
```bash
# Find process using port 8000
lsof -i :8000

# Kill conflicting process
kill -9 <PID>
```

**Solutions:**
- Change port in `.env` file
- Stop conflicting services
- Use different port: `uvicorn app.main:app --port 8001`

## Security Setup

### Production Security Checklist

- [ ] Change default API port
- [ ] Set up reverse proxy (nginx/Apache)
- [ ] Enable HTTPS/TLS encryption
- [ ] Configure firewall rules
- [ ] Set up log rotation
- [ ] Implement API rate limiting
- [ ] Monitor log access
- [ ] Regular security updates

### Network Security

```nginx
# nginx configuration
server {
    listen 443 ssl;
    server_name your-domain.com;
    
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## Backup and Recovery

### Configuration Backup

```bash
# Create backup
tar -czf config-backup-$(date +%Y%m%d).tar.gz data/config/

# Restore backup
tar -xzf config-backup-20250812.tar.gz
```

### Database Migration (Future)

```python
# Migration script template
def migrate_config_v1_to_v2():
    """Migrate configuration from v1 to v2 format"""
    with open('data/config/agents.json', 'r') as f:
        config = json.load(f)
    
    # Add new fields with defaults
    for agent in config['agents']:
        if 'instances' not in agent:
            agent['instances'] = 1
    
    with open('data/config/agents.json', 'w') as f:
        json.dump(config, f, indent=2)
```

## Integration Examples

### Webhook Integration

```python
# webhook_client.py
import requests
import json

def setup_webhook_handler():
    """Set up webhook to receive system events"""
    
    @app.route('/webhook/agentic-system', methods=['POST'])
    def handle_webhook():
        event = request.json
        
        if event['type'] == 'task_completed':
            # Notify external system
            notify_completion(event['payload'])
        
        return {'status': 'received'}
```

### External API Integration

```python
# external_api.py
def submit_external_task(title, priority, external_id):
    """Submit task from external system"""
    
    response = requests.post('http://localhost:8000/events', json={
        'type': 'incoming_task',
        'payload': {
            'title': title,
            'priority': priority,
            'external_id': external_id
        },
        'meta': {
            'source': 'external_api',
            'correlation_id': str(uuid.uuid4())
        }
    })
    
    return response.json()
```

## Next Steps

After successful setup:

1. **Customize Configuration**: Modify agents, roles, and policies for your use case
2. **Add Custom Tools**: Implement domain-specific tools in `app/tools/core_tools.py`
3. **Set up Monitoring**: Implement log analysis and alerting
4. **Scale Resources**: Adjust instance counts based on load testing
5. **Integration**: Connect to existing systems via API or webhooks
6. **Testing**: Run concurrent processing tests regularly
7. **Documentation**: Document your custom configurations and procedures