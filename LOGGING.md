# Logging and Observability

Comprehensive documentation for the logging system in the Agentic System PoC.

## Overview

The system provides detailed observability through structured JSONL (JSON Lines) logging. Every event, decision, tool execution, and error is logged with full context for analysis, debugging, and audit purposes.

## Logging Architecture

```
Event Processing
      ↓
Decision Making ──→ logs/agent_decisions.jsonl
      ↓
Tool Execution ──→ (included in decisions)
      ↓
Event Emission ──→ logs/events.jsonl
      ↓
Error Handling ──→ logs/agent_errors.jsonl
      ↓
Notifications ────→ logs/notifications.jsonl
```

## Log Files

All log files are stored in the `logs/` directory using JSONL format (one JSON object per line).

### 1. Event Log (`logs/events.jsonl`)

Records all events in the system, including user-submitted events and agent-emitted events.

**Structure:**
```json
{
  "id": "evt_abc123",
  "type": "incoming_task", 
  "payload": {
    "title": "Launch marketing campaign",
    "priority": "high_impact",
    "budget": 50000
  },
  "timestamp": "2025-08-12T09:16:14.275232Z",
  "meta": {
    "emitted_by": "planner_1_instance_1"  // Only for agent-emitted events
  }
}
```

**Key Fields:**
- `id` - Unique event identifier (evt_XXXXXXXX)
- `type` - Event type (incoming_task, plan_ready, task_completed, etc.)
- `payload` - Event data/parameters
- `timestamp` - ISO 8601 timestamp
- `meta.emitted_by` - Agent instance that emitted this event (if applicable)

### 2. Agent Decision Log (`logs/agent_decisions.jsonl`)

Records every agent decision with complete context, rationale, and execution results.

**Structure:**
```json
{
  "timestamp": "2025-08-12T09:16:20.909875Z",
  "agent_id": "planner_1_instance_1",
  "event_id": "evt_7dbca38c", 
  "decision": {
    "action_type": "plan",
    "tool_invocations": [
      {
        "tool_id": "plan_writer",
        "params": {
          "plan_title": "Plan for Concurrent Task 1 (High Impact)",
          "plan_steps": [
            {
              "step_id": "1",
              "description": "Analyze task requirements",
              "assigned_role": "Executor"
            }
          ]
        }
      }
    ],
    "emitted_events": [
      {
        "event_type": "plan_ready",
        "payload": {
          "plan_title": "Plan for Concurrent Task 1 (High Impact)",
          "task_id": "evt_7dbca38c"
        }
      }
    ],
    "notes": "High-impact task requires detailed planning as per role policies"
  },
  "execution_result": {
    "tool_results": [],
    "writes_applied": [],
    "events_emitted": [
      {
        "type": "plan_ready",
        "id": "evt_a861f3c6"
      }
    ],
    "errors": [
      "Tool execution error for plan_writer: Field required [type=missing]"
    ]
  }
}
```

**Key Fields:**
- `timestamp` - When decision was made
- `agent_id` - Instance ID that made the decision
- `event_id` - Event that triggered the decision
- `decision.action_type` - Type of action: plan, execute, notify, noop, request_info
- `decision.tool_invocations` - Tools attempted to be used
- `decision.emitted_events` - Events the agent intended to emit
- `decision.notes` - Agent's reasoning for the decision
- `execution_result.tool_results` - Actual tool execution results
- `execution_result.events_emitted` - Events actually emitted
- `execution_result.errors` - Any errors that occurred

### 3. Error Log (`logs/agent_errors.jsonl`)

Records agent processing errors with full stack traces and context.

**Structure:**
```json
{
  "timestamp": "2025-08-12T09:16:25.123456Z",
  "agent_id": "executor_1_instance_2",
  "event_id": "evt_def456",
  "error_type": "ToolExecutionError",
  "error_message": "HTTP request timeout after 30 seconds",
  "stack_trace": "Traceback (most recent call last):\n  File ...",
  "context": {
    "tool_name": "http_request",
    "tool_params": {
      "url": "https://api.example.com/data",
      "timeout": 30
    },
    "retry_count": 2
  }
}
```

**Key Fields:**
- `timestamp` - When error occurred
- `agent_id` - Instance that encountered the error
- `event_id` - Event being processed when error occurred
- `error_type` - Python exception type
- `error_message` - Human-readable error description
- `stack_trace` - Full Python stack trace
- `context` - Additional context (tool, params, etc.)

### 4. Notification Log (`logs/notifications.jsonl`)

Records system notifications and status updates.

**Structure:**
```json
{
  "timestamp": "2025-08-12T09:16:30.456789Z",
  "type": "system_startup",
  "level": "info",
  "message": "Agentic system started with 5 agent instances",
  "details": {
    "agents_loaded": 2,
    "total_instances": 5,
    "config_version": "1.0.0"
  }
}
```

**Notification Types:**
- `system_startup` - System initialization
- `config_reload` - Configuration reloaded
- `agent_status_change` - Agent status changes
- `event_queue_full` - Queue capacity warnings
- `llm_api_error` - LLM service issues

## Decision Action Types

### 1. plan
Agent creates a plan and emits plan_ready event.
```json
{
  "action_type": "plan",
  "tool_invocations": [{"tool_id": "plan_writer", "params": {...}}],
  "emitted_events": [{"event_type": "plan_ready", "payload": {...}}]
}
```

### 2. execute
Agent performs execution actions using tools.
```json
{
  "action_type": "execute", 
  "tool_invocations": [
    {"tool_id": "http_request", "params": {...}},
    {"tool_id": "notification", "params": {...}}
  ]
}
```

### 3. notify
Agent sends notifications or status updates.
```json
{
  "action_type": "notify",
  "emitted_events": [{"event_type": "task_completed", "payload": {...}}]
}
```

### 4. noop
Agent decides no action is required.
```json
{
  "action_type": "noop",
  "notes": "Event is low priority and not relevant to current objectives"
}
```

### 5. request_info
Agent needs more information before proceeding.
```json
{
  "action_type": "request_info",
  "emitted_events": [{"event_type": "information_request", "payload": {...}}]
}
```

## Log Analysis Examples

### 1. Find All High-Impact Task Decisions

```bash
grep '"priority": "high_impact"' logs/events.jsonl | \
  jq -r '.id' | \
  while read event_id; do
    grep "\"event_id\": \"$event_id\"" logs/agent_decisions.jsonl
  done
```

### 2. Analyze Agent Performance

```bash
# Count decisions by agent
cat logs/agent_decisions.jsonl | jq -r '.agent_id' | sort | uniq -c

# Count action types
cat logs/agent_decisions.jsonl | jq -r '.decision.action_type' | sort | uniq -c

# Find agents with errors
cat logs/agent_decisions.jsonl | jq 'select(.execution_result.errors | length > 0)'
```

### 3. Track Event Processing Flow

```bash
# Find all events related to a specific task
TASK_ID="evt_abc123"
echo "Original event:"
grep "\"id\": \"$TASK_ID\"" logs/events.jsonl

echo "Agent decision:"
grep "\"event_id\": \"$TASK_ID\"" logs/agent_decisions.jsonl

echo "Follow-up events:"
grep "\"task_id\": \"$TASK_ID\"" logs/events.jsonl
```

### 4. Monitor Concurrent Processing

```bash
# Find events processed simultaneously
cat logs/agent_decisions.jsonl | \
  jq -r '.timestamp + " " + .agent_id + " " + .event_id' | \
  sort | \
  uniq -c | \
  awk '$1 > 1'  # Events processed at same timestamp
```

## Real-time Log Monitoring

### Tail All Logs
```bash
tail -f logs/*.jsonl
```

### Monitor Agent Decisions
```bash
tail -f logs/agent_decisions.jsonl | jq '.'
```

### Watch for Errors
```bash
tail -f logs/agent_errors.jsonl | jq '.error_message'
```

### Monitor Specific Agent
```bash
tail -f logs/agent_decisions.jsonl | grep "planner_1" | jq '.'
```

## Log Rotation and Management

### Current Implementation
- Append-only JSONL files
- No automatic rotation (PoC limitation)
- Files grow indefinitely

### Recommended Production Setup
```bash
# Use logrotate for file management
cat > /etc/logrotate.d/agentic-system <<EOF
/path/to/logs/*.jsonl {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 644 user group
    postrotate
        systemctl reload agentic-system
    endscript
}
EOF
```

## Structured Query Examples

### Python Log Analysis

```python
import json
from datetime import datetime, timedelta

def analyze_agent_performance(log_file="logs/agent_decisions.jsonl"):
    """Analyze agent performance metrics"""
    agent_stats = {}
    
    with open(log_file, 'r') as f:
        for line in f:
            entry = json.loads(line)
            agent_id = entry['agent_id']
            
            if agent_id not in agent_stats:
                agent_stats[agent_id] = {
                    'total_decisions': 0,
                    'action_types': {},
                    'error_count': 0,
                    'processing_times': []
                }
            
            stats = agent_stats[agent_id]
            stats['total_decisions'] += 1
            
            action_type = entry['decision']['action_type']
            stats['action_types'][action_type] = stats['action_types'].get(action_type, 0) + 1
            
            if entry['execution_result']['errors']:
                stats['error_count'] += 1
    
    return agent_stats

# Usage
stats = analyze_agent_performance()
for agent_id, metrics in stats.items():
    print(f"{agent_id}: {metrics['total_decisions']} decisions, "
          f"{metrics['error_count']} errors")
```

### jq Query Examples

```bash
# Get all noop decisions with reasoning
cat logs/agent_decisions.jsonl | \
  jq 'select(.decision.action_type == "noop") | {agent_id, event_id, notes: .decision.notes}'

# Find tool execution errors
cat logs/agent_decisions.jsonl | \
  jq 'select(.execution_result.errors | length > 0) | 
      {agent_id, event_id, errors: .execution_result.errors}'

# Count events by type in last hour
HOUR_AGO=$(date -u -d '1 hour ago' '+%Y-%m-%dT%H:%M:%S')
cat logs/events.jsonl | \
  jq --arg hour_ago "$HOUR_AGO" \
     'select(.timestamp > $hour_ago) | .type' | \
  sort | uniq -c
```

## Integration with Monitoring Systems

### Prometheus Metrics (Future)
```python
# Example metrics to export
agent_decisions_total = Counter('agent_decisions_total', 
                              ['agent_id', 'action_type'])
agent_errors_total = Counter('agent_errors_total', 
                           ['agent_id', 'error_type'])
event_processing_duration = Histogram('event_processing_duration_seconds',
                                    ['agent_id'])
```

### ELK Stack Integration
```yaml
# logstash.conf
input {
  file {
    path => "/path/to/logs/*.jsonl"
    codec => "json_lines"
    type => "agentic_system"
  }
}

filter {
  if [type] == "agentic_system" {
    date {
      match => [ "timestamp", "ISO8601" ]
    }
  }
}

output {
  elasticsearch {
    hosts => ["localhost:9200"]
    index => "agentic-system-%{+YYYY.MM.dd}"
  }
}
```

## Privacy and Security Considerations

### Data Sensitivity
- **Agent decisions** may contain business logic and reasoning
- **Event payloads** may include sensitive task data
- **Error logs** may expose internal system details
- **Tool parameters** may include API keys or credentials

### Best Practices
1. **Log sanitization**: Remove sensitive data before logging
2. **Access control**: Restrict log file access to authorized users
3. **Retention policies**: Delete old logs containing sensitive data
4. **Encryption**: Encrypt logs at rest in production
5. **Audit trails**: Log access to log files themselves

### Example Sanitization

```python
def sanitize_log_entry(entry):
    """Remove sensitive data from log entries"""
    sensitive_keys = ['api_key', 'password', 'token', 'secret']
    
    if 'decision' in entry and 'tool_invocations' in entry['decision']:
        for tool in entry['decision']['tool_invocations']:
            if 'params' in tool:
                for key in sensitive_keys:
                    if key in tool['params']:
                        tool['params'][key] = '[REDACTED]'
    
    return entry
```

## Troubleshooting Common Issues

### 1. Tool Execution Errors

**Problem**: Frequent tool execution failures
```bash
# Find most common tool errors
cat logs/agent_decisions.jsonl | \
  jq -r '.execution_result.errors[]' | \
  grep "Tool execution error" | \
  sort | uniq -c | sort -nr
```

**Solution**: Check tool configurations and network connectivity

### 2. Agent Stuck in Processing

**Problem**: Agent instance stuck in processing state
```bash
# Find long-running processing events
cat logs/agent_decisions.jsonl | \
  jq 'select(.timestamp < "'$(date -u -d '10 minutes ago' '+%Y-%m-%dT%H:%M:%S')'Z"")' | \
  jq 'select(.agent_id == "stuck_agent_instance")'
```

**Solution**: Check for infinite loops or network timeouts

### 3. Event Queue Backlog

**Problem**: Events not being processed
```bash
# Check event processing rate
cat logs/events.jsonl | \
  jq -r '.timestamp' | \
  sort | \
  uniq -c | \
  tail -10  # Last 10 time periods
```

**Solution**: Increase agent instances or optimize processing time

## Future Enhancements

### Planned Features
- **Structured metrics** export to Prometheus/Grafana
- **Real-time dashboards** for system monitoring
- **Log aggregation** across multiple system instances  
- **Automated anomaly detection** in logs
- **Performance analytics** and optimization recommendations
- **Log-based alerting** for critical events
- **Compliance reporting** from audit logs