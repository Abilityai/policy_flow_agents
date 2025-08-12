# Instance-Based Concurrency

This document details the instance-based concurrency implementation that enables true parallel processing in the Agentic System PoC.

## Overview

The system supports multiple instances of each agent, allowing for concurrent processing of different events. Each instance operates independently while sharing the same configuration, role, and policies.

## Architecture

### Agent Instance Model

```
Agent Definition (agents.json)
├── Agent ID: "planner_1"
├── Instance Count: 3
└── Instances:
    ├── "planner_1_instance_1" (idle/processing/error)
    ├── "planner_1_instance_2" (idle/processing/error)  
    └── "planner_1_instance_3" (idle/processing/error)
```

### Instance Lifecycle

1. **Initialization**: Agent instances created based on configuration
2. **Event Distribution**: Events routed to available instances
3. **Independent Processing**: Each instance processes events separately
4. **Status Tracking**: Individual instance status monitored
5. **Load Balancing**: Events distributed across idle instances

## Configuration

### Agent Definition with Instances

```json
{
  "agents": [
    {
      "id": "planner_1",
      "role": "planner",
      "name": "Planner Alpha", 
      "instances": 2,
      "subscriptions": ["incoming_task", "info_available"],
      "custom_instructions": [
        "Prioritize tasks tagged as high_impact.",
        "Defer execution to executors; produce plan and emit plan_ready."
      ],
      "collaborators": ["executor_1"],
      "policy_overrides": []
    },
    {
      "id": "executor_1",
      "role": "executor",
      "name": "Executor Beta",
      "instances": 3,
      "subscriptions": ["plan_ready"],
      "custom_instructions": [
        "Acknowledge completion by emitting task_completed."
      ],
      "collaborators": ["planner_1"],
      "policy_overrides": []
    }
  ]
}
```

### Instance Naming Convention

- **Base Agent**: `planner_1`
- **Instance IDs**: `planner_1_instance_1`, `planner_1_instance_2`, etc.
- **Status Tracking**: Individual status per instance

## Implementation Details

### AgentInstance Class

```python
class AgentInstance:
    """Individual agent instance that can process events independently"""
    
    def __init__(self, instance_id: str, agent_config: Dict[str, Any], llm):
        self.instance_id = instance_id
        self.agent_id = agent_config['id']  # Original agent ID
        self.agent_config = agent_config
        self.llm = llm
        self.status = 'idle'
        self.current_event_id = None
        self.last_processed_event = None
        
    async def process_event(self, event: Event) -> Optional[Dict[str, Any]]:
        """Process a single event independently"""
        # Set status to processing
        self.status = 'processing'
        self.current_event_id = event.id
        
        try:
            # Process event using policies and tools
            result = await self._execute_decision(event)
            
            # Update tracking
            self.last_processed_event = event.id
            self.status = 'idle'
            self.current_event_id = None
            
            return result
            
        except Exception as e:
            self.status = 'error'
            raise
```

### Event Distribution

Events are distributed to agent instances using a simple round-robin approach:

1. **Subscription Check**: Find agents subscribed to event type
2. **Instance Selection**: Select available (idle) instance 
3. **Load Distribution**: Rotate through instances for balance
4. **Fallback**: If all busy, queue event for next available

```python
def find_available_instance(self, agent_id: str) -> Optional[AgentInstance]:
    """Find an available instance for the given agent"""
    agent_instances = self.instances.get(agent_id, [])
    
    # Try to find idle instance
    for instance in agent_instances:
        if instance.status == 'idle':
            return instance
    
    # No idle instances available
    return None
```

## API Endpoints for Instance Monitoring

### GET /agents - List All Agents with Instance Status

```bash
curl http://localhost:8000/agents
```

Response:
```json
{
  "agents": [
    {
      "id": "planner_1",
      "name": "Planner Alpha",
      "role": "planner",
      "instance_count": 2,
      "overall_status": "processing",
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

### GET /snapshot - System Status Snapshot

```bash
curl http://localhost:8000/snapshot
```

Response includes instance-level status for all agents.

## Concurrent Processing Benefits

### 1. True Parallelism
- Multiple events processed simultaneously
- Independent agent instances avoid blocking
- Improved system throughput

### 2. Load Distribution  
- Events distributed across available instances
- Automatic load balancing
- Reduced processing latency

### 3. Fault Isolation
- Instance errors don't affect other instances
- Individual instance recovery
- System resilience

### 4. Scalability
- Easy configuration-based scaling
- Add instances without code changes
- Resource utilization optimization

## Testing Concurrent Processing

### Test Script: `test_concurrent_processing.py`

The system includes a comprehensive test script to validate concurrent processing:

```bash
python test_concurrent_processing.py
```

### Test Features

1. **Rapid Event Submission**: Submits multiple events quickly
2. **Real-time Monitoring**: Tracks instance status during processing  
3. **Concurrency Analysis**: Measures true parallelism
4. **Utilization Metrics**: Shows instance usage patterns
5. **Performance Assessment**: Validates concurrent processing

### Example Test Output

```
🎯 CONCURRENT PROCESSING TEST
==================================================
✅ System is healthy

📊 Initial Agent Configuration:
  planner_1: 2 instances (idle)
  executor_1: 3 instances (idle)

🚀 Submitting 15 events rapidly...
  ✅ Event 1: evt_7dbca38c
  ✅ Event 2: evt_0678106c
  ...
📊 Submitted 15 events in 0.35s

🔍 Monitoring concurrent processing for 20s...

📸 2025-08-12T09:16:20.909875Z
  planner_1    (2 instances): Processing=2, Idle=0, Error=0
    └─ planner_1_instance_1: processing | Event: evt_7dbca38c
    └─ planner_1_instance_2: processing | Event: evt_0678106c

📈 CONCURRENCY ANALYSIS:
==================================================
📊 Peak Concurrent Processing: 2 instances
📊 Total Instance-Seconds: 84s (snapshots every 2s)

📊 Instance Utilization:
  planner_1_instance_1 :  8/10 snapshots ( 80.0% busy)
  planner_1_instance_2 :  7/10 snapshots ( 70.0% busy)

🎯 Parallelism Evidence:
  Snapshots with >1 concurrent processing: 7/10
  ✅ TRUE CONCURRENT PROCESSING ACHIEVED!
```

## Performance Considerations

### Memory Usage
- Each instance maintains separate state
- Minimal memory overhead per instance
- Shared configuration and policies

### CPU Utilization
- Parallel processing utilizes multiple CPU cores
- I/O-bound operations benefit from concurrency
- LLM API calls processed concurrently

### Event Queue Management
- In-memory queue for fast event routing
- JSONL persistence for durability
- Event deduplication prevents double-processing

## Limitations and Trade-offs

### Current Limitations
- Single-process concurrency (no distributed instances)
- In-memory state (not persistent across restarts)
- Simple round-robin distribution (no advanced load balancing)
- No dynamic instance scaling

### Future Enhancements
- Multi-process/multi-node instance distribution
- Persistent instance state and recovery
- Advanced load balancing algorithms
- Dynamic scaling based on queue depth
- Instance health monitoring and automatic recovery

## Best Practices

### Instance Count Configuration
- **CPU-bound tasks**: Instances ≈ CPU cores
- **I/O-bound tasks**: Instances > CPU cores (typically 2-4x)
- **Memory constraints**: Consider memory per instance
- **Start small**: Begin with 2-3 instances per agent

### Monitoring and Observability
- Monitor instance utilization rates
- Track processing latency per instance
- Watch for error rates by instance
- Alert on stuck or failed instances

### Event Design
- Design events for independent processing
- Avoid dependencies between concurrent events
- Use event metadata for priority/routing
- Keep event payloads reasonably sized

## Configuration Examples

### High-throughput Processing
```json
{
  "id": "data_processor",
  "instances": 8,
  "subscriptions": ["data_batch", "data_item"]
}
```

### Low-latency Decision Making
```json
{
  "id": "risk_assessor", 
  "instances": 4,
  "subscriptions": ["transaction_request", "fraud_alert"]
}
```

### Resource-intensive Analysis
```json
{
  "id": "document_analyzer",
  "instances": 2,
  "subscriptions": ["document_upload", "analysis_request"]
}
```

## Troubleshooting

### Common Issues

1. **All instances busy**: Increase instance count or optimize processing
2. **Uneven load distribution**: Check event timing and agent policies  
3. **Instance stuck in processing**: Monitor for long-running operations
4. **Memory usage high**: Reduce instance count or optimize memory usage

### Debugging Tools

- **Status API**: Monitor real-time instance status
- **Decision logs**: Track processing by instance ID
- **Test script**: Validate concurrent processing behavior
- **Health endpoint**: Overall system health check