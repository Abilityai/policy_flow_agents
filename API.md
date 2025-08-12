# API Documentation

Complete API reference for the Agentic System PoC.

## Base URL

```
http://localhost:8000
```

## Authentication

Currently, no authentication is required. All endpoints are publicly accessible.

## Core Operations

### Submit Event

Submit a new event to the system for agent processing.

**Endpoint:** `POST /events`

**Request Body:**
```json
{
  "type": "string",           // Event type (required)
  "payload": "object",        // Event data (required)
  "meta": "object"           // Optional metadata
}
```

**Response:**
```json
{
  "id": "evt_abc123",
  "type": "incoming_task", 
  "payload": {
    "title": "Launch marketing campaign",
    "priority": "high_impact"
  },
  "timestamp": "2025-08-12T09:16:14.275232Z",
  "meta": {}
}
```

**Example:**
```bash
curl -X POST "http://localhost:8000/events" \
  -H "Content-Type: application/json" \
  -d '{
    "type": "incoming_task",
    "payload": {
      "title": "Launch marketing campaign",
      "priority": "high_impact",
      "budget": 50000
    }
  }'
```

### Get Event

Retrieve a specific event by ID.

**Endpoint:** `GET /events/{event_id}`

**Response:**
```json
{
  "id": "evt_abc123",
  "type": "incoming_task",
  "payload": {
    "title": "Launch marketing campaign", 
    "priority": "high_impact"
  },
  "timestamp": "2025-08-12T09:16:14.275232Z",
  "meta": {}
}
```

**Example:**
```bash
curl "http://localhost:8000/events/evt_abc123"
```

## Agent Management

### List All Agents

Get status of all agents including instance-level details.

**Endpoint:** `GET /agents`

**Response:**
```json
{
  "agents": [
    {
      "id": "planner_1",
      "name": "Planner Alpha", 
      "role": "planner",
      "instance_count": 2,
      "overall_status": "processing",
      "subscriptions": ["incoming_task", "info_available"],
      "instances": [
        {
          "instance_id": "planner_1_instance_1",
          "status": "processing",
          "current_event": "evt_abc123",
          "last_processed": "evt_xyz789"
        },
        {
          "instance_id": "planner_1_instance_2", 
          "status": "idle",
          "current_event": null,
          "last_processed": "evt_def456"
        }
      ]
    }
  ]
}
```

**Status Values:**
- `idle` - Instance available for processing
- `processing` - Instance currently processing an event
- `error` - Instance encountered an error

**Overall Status Logic:**
- `processing` - At least one instance processing
- `idle` - All instances idle
- `error` - All instances in error state
- `mixed` - Mix of statuses across instances

**Example:**
```bash
curl "http://localhost:8000/agents"
```

### Get Specific Agent

Get detailed information about a specific agent.

**Endpoint:** `GET /agents/{agent_id}`

**Response:**
```json
{
  "id": "planner_1",
  "name": "Planner Alpha",
  "role": "planner", 
  "instance_count": 2,
  "overall_status": "idle",
  "subscriptions": ["incoming_task", "info_available"],
  "custom_instructions": [
    "Prioritize tasks tagged as high_impact.",
    "Defer execution to executors; produce plan and emit plan_ready."
  ],
  "collaborators": ["executor_1"],
  "instances": [
    {
      "instance_id": "planner_1_instance_1",
      "status": "idle", 
      "current_event": null,
      "last_processed": "evt_abc123"
    },
    {
      "instance_id": "planner_1_instance_2",
      "status": "idle",
      "current_event": null, 
      "last_processed": "evt_def456"
    }
  ]
}
```

**Example:**
```bash
curl "http://localhost:8000/agents/planner_1"
```

### Force Agent Processing

Force a specific agent to process one event from the queue.

**Endpoint:** `POST /agents/{agent_id}/tick`

**Response:**
```json
{
  "agent_id": "planner_1",
  "processed": true,
  "event_id": "evt_abc123",
  "instance_id": "planner_1_instance_1",
  "message": "Event processed successfully"
}
```

**Example:**
```bash
curl -X POST "http://localhost:8000/agents/planner_1/tick"
```

## System Administration

### Process All Events

Force all agents to process pending events (useful for testing/debugging).

**Endpoint:** `POST /admin/tick-all`

**Response:**
```json
{
  "processed_count": 5,
  "agents_processed": ["planner_1", "executor_1"],
  "message": "All pending events processed"
}
```

**Example:**
```bash
curl -X POST "http://localhost:8000/admin/tick-all"
```

### Reload Configuration

Reload agent, role, policy, and tool configurations from JSON files.

**Endpoint:** `POST /admin/reload-config`

**Response:**
```json
{
  "success": true,
  "reloaded": {
    "agents": 2,
    "roles": 3, 
    "policies": 4,
    "tools": 5,
    "raci": 1
  },
  "message": "Configuration reloaded successfully"
}
```

**Example:**
```bash
curl -X POST "http://localhost:8000/admin/reload-config"
```

## Memory Management

### Get Shared Memory

Retrieve current shared memory state accessible to all agents.

**Endpoint:** `GET /memory/shared`

**Response:**
```json
{
  "current_projects": ["project_alpha", "project_beta"],
  "active_campaigns": {
    "q1_launch": {
      "status": "planning",
      "budget": 50000
    }
  },
  "system_status": "operational"
}
```

**Example:**
```bash
curl "http://localhost:8000/memory/shared"
```

### Update Shared Memory

Update shared memory with new data.

**Endpoint:** `PUT /memory/shared`

**Request Body:**
```json
{
  "current_projects": ["project_alpha", "project_beta", "project_gamma"],
  "active_campaigns": {
    "q1_launch": {
      "status": "executing",
      "budget": 50000
    }
  }
}
```

**Response:**
```json
{
  "success": true,
  "message": "Shared memory updated successfully"
}
```

**Example:**
```bash
curl -X PUT "http://localhost:8000/memory/shared" \
  -H "Content-Type: application/json" \
  -d '{
    "current_projects": ["project_alpha", "project_beta", "project_gamma"]
  }'
```

## System Status

### Get System Snapshot

Get comprehensive system status including agents, events, and memory.

**Endpoint:** `GET /snapshot`

**Response:**
```json
{
  "timestamp": "2025-08-12T09:16:24.363281Z",
  "agents": [
    {
      "id": "planner_1",
      "status": "processing",
      "instance_count": 2,
      "instances": [
        {
          "instance_id": "planner_1_instance_1",
          "status": "processing",
          "current_event": "evt_abc123"
        },
        {
          "instance_id": "planner_1_instance_2", 
          "status": "idle"
        }
      ]
    }
  ],
  "event_queue": {
    "pending_events": 3,
    "processed_events": 15
  },
  "shared_memory": {
    "current_projects": ["project_alpha"],
    "system_status": "operational"
  }
}
```

**Example:**
```bash
curl "http://localhost:8000/snapshot"
```

### Health Check

Check system health and availability.

**Endpoint:** `GET /health`

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-08-12T09:16:24.363281Z",
  "version": "1.0.0",
  "components": {
    "event_bus": "healthy",
    "agents": "healthy", 
    "storage": "healthy",
    "llm": "healthy"
  }
}
```

**Status Values:**
- `healthy` - All systems operational
- `degraded` - Some components have issues
- `unhealthy` - Critical systems down

**Example:**
```bash
curl "http://localhost:8000/health"
```

## Event Types

### Standard Event Types

The system recognizes several standard event types:

#### incoming_task
Task submission events that require agent processing.

**Payload Structure:**
```json
{
  "title": "string",           // Task title (required)
  "priority": "string",        // Priority level: high_impact, medium, low
  "description": "string",     // Optional task description  
  "deadline": "string",        // Optional deadline
  "budget": "number",          // Optional budget
  "department": "string"       // Optional department
}
```

#### plan_ready
Events emitted when a plan is ready for execution.

**Payload Structure:**
```json
{
  "plan_title": "string",      // Plan title (required)
  "task_id": "string",         // Original task ID (required)
  "plan_id": "string"          // Optional plan identifier
}
```

#### task_completed
Events indicating task completion.

**Payload Structure:**
```json
{
  "task_id": "string",         // Original task ID (required)
  "status": "string",          // Status: completed, failed, partial
  "message": "string",         // Completion message
  "results": "object"          // Optional results data
}
```

#### info_available
Information availability notifications.

**Payload Structure:**
```json
{
  "source": "string",          // Information source
  "topic": "string",           // Topic/subject
  "urgency": "string",         // Urgency: high, medium, low
  "content": "object"          // Optional content data
}
```

## Error Responses

### Standard Error Format

All API errors follow this format:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable error message",
    "details": "Additional error details if available"
  },
  "timestamp": "2025-08-12T09:16:24.363281Z"
}
```

### Common Error Codes

- `EVENT_NOT_FOUND` - Event ID not found
- `AGENT_NOT_FOUND` - Agent ID not found  
- `INVALID_EVENT_TYPE` - Unknown event type
- `VALIDATION_ERROR` - Request validation failed
- `PROCESSING_ERROR` - Agent processing error
- `CONFIG_ERROR` - Configuration error
- `STORAGE_ERROR` - Storage operation failed

### HTTP Status Codes

- `200` - Success
- `201` - Created (for new events)
- `400` - Bad Request (validation errors)
- `404` - Not Found (missing resource)
- `500` - Internal Server Error

## Rate Limits

Currently, no rate limits are enforced. However, consider these guidelines:

- **Event submission**: Recommended max 100 events/second
- **Status checks**: Recommended max 10 requests/second
- **Configuration reloads**: Should be rare (manual operations)

## Webhooks (Future)

Webhook support is planned for future releases:

- Event completion notifications
- Agent status change notifications  
- System health alerts
- Custom event triggers

## SDK Examples

### Python Example

```python
import requests
import json

class AgenticSystemClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        
    def submit_event(self, event_type, payload, meta=None):
        response = requests.post(
            f"{self.base_url}/events",
            json={
                "type": event_type,
                "payload": payload, 
                "meta": meta or {}
            }
        )
        return response.json()
        
    def get_agents(self):
        response = requests.get(f"{self.base_url}/agents")
        return response.json()
        
    def get_system_snapshot(self):
        response = requests.get(f"{self.base_url}/snapshot") 
        return response.json()

# Usage
client = AgenticSystemClient()

# Submit a task
event = client.submit_event(
    "incoming_task",
    {
        "title": "Launch product",
        "priority": "high_impact",
        "budget": 100000
    }
)

# Check agent status
agents = client.get_agents()
print(f"Active agents: {len(agents['agents'])}")
```

### JavaScript Example

```javascript
class AgenticSystemClient {
  constructor(baseUrl = 'http://localhost:8000') {
    this.baseUrl = baseUrl;
  }
  
  async submitEvent(type, payload, meta = {}) {
    const response = await fetch(`${this.baseUrl}/events`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ type, payload, meta })
    });
    return response.json();
  }
  
  async getAgents() {
    const response = await fetch(`${this.baseUrl}/agents`);
    return response.json();
  }
}

// Usage
const client = new AgenticSystemClient();

// Submit a task
const event = await client.submitEvent('incoming_task', {
  title: 'Launch product',
  priority: 'high_impact',
  budget: 100000
});

// Check status
const agents = await client.getAgents();
console.log(`Active agents: ${agents.agents.length}`);
```