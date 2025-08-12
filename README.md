# Agentic System PoC

A policy-driven agentic system powered by Google's Gemini 2.5 Flash, implemented with LangChain and FastAPI. Features intelligent agents that make selective decisions based on policies and context, with instance-based concurrency for parallel processing.

## Features

- **Policy-Driven Agents**: Company policies and role-based constraints govern agent behavior
- **Selective Decision Making**: Agents intelligently choose whether to act based on policies and context
- **Instance-Based Concurrency**: Multiple agent instances process events simultaneously for true parallelism
- **Event-Based Architecture**: Agents react to events with subscription-based routing
- **RBAC Enforcement**: Role-based access control for tools and data scopes
- **Collaborative Agents**: RACI matrix defines collaboration patterns between agents
- **Gemini 2.5 Flash Integration**: Google's latest model for intelligent decision-making
- **JSON Configuration**: All configuration stored in JSON files for easy modification
- **Comprehensive Observability**: JSONL logs for events, decisions, tool calls, and errors
- **Dockerized**: Ready for containerized deployment with hot-reload configuration

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   FastAPI App   │    │   Event Bus      │    │  Agent Runtime  │
│                 │────│  - In-memory     │────│  - Multi-instance│
│ - REST API      │    │  - JSONL persist │    │  - LangChain    │
│ - Event ingest  │    │  - Subscriptions │    │  - Gemini 2.5   │
│ - Status track  │    │  - Deduplication │    │  - Policy check │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                        │                        │
         └────────────────────────┼────────────────────────┘
                                  │
                    ┌─────────────────────────────┐
                    │     Storage Layer           │
                    │ - JSON configs (roles,      │
                    │   policies, agents, tools)  │
                    │ - JSON state (memory,       │
                    │   snapshots, status)        │
                    │ - JSONL logs (events,       │
                    │   decisions, errors)        │
                    └─────────────────────────────┘
```

## Instance-Based Concurrency

The system supports true parallel processing through agent instances:

- **Multiple Instances**: Each agent can have multiple instances (`"instances": 3`)
- **Parallel Processing**: Instances process different events simultaneously
- **Independent State**: Each instance maintains separate processing state
- **Load Distribution**: Events distributed across available instances
- **Status Tracking**: Individual instance status monitoring via API

Example agent configuration with 3 instances:
```json
{
  "id": "executor_1",
  "role": "executor", 
  "name": "Executor Beta",
  "instances": 3,
  "subscriptions": ["plan_ready"]
}
```

## Quick Start

### Prerequisites

- Python 3.11+
- Google API key for Gemini models
- Docker (optional)

### Setup

1. **Clone and setup environment:**
   ```bash
   cp .env.example .env
   # Edit .env and add your GOOGLE_API_KEY
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application:**
   ```bash
   python -m app.main
   ```

   Or with uvicorn:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

### Docker Setup

1. **Build and run with Docker Compose:**
   ```bash
   docker-compose up --build
   ```

2. **Set environment variables:**
   ```bash
   export GOOGLE_API_KEY=your_api_key_here
   docker-compose up
   ```

## Usage

### API Endpoints

#### Core Operations
- **POST /events** - Submit new events
- **GET /events/{id}** - Retrieve specific event
- **GET /agents** - List all agents with instance status
- **GET /agents/{id}** - Get specific agent details
- **POST /agents/{id}/tick** - Force agent to process one event
- **POST /admin/tick-all** - Process all pending events

#### Configuration Management
- **POST /admin/reload-config** - Reload configuration from files
- **GET /memory/shared** - View shared memory
- **PUT /memory/shared** - Update shared memory

#### System Monitoring
- **GET /snapshot** - Get system status snapshot
- **GET /health** - System health check

### Testing Concurrent Processing

The system includes a comprehensive test script for validating concurrent processing:

```bash
python test_concurrent_processing.py
```

This test:
- Submits multiple events rapidly
- Monitors agent instance processing in real-time
- Analyzes true parallelism and instance utilization
- Provides detailed concurrency metrics

### Example Usage

1. **Submit a high-impact task:**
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

2. **Check agent status with instances:**
   ```bash
   curl "http://localhost:8000/agents"
   ```
   
   Response shows individual instance status:
   ```json
   {
     "agents": [
       {
         "id": "planner_1",
         "instance_count": 2,
         "overall_status": "processing",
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
     ]
   }
   ```

3. **View system snapshot:**
   ```bash
   curl "http://localhost:8000/snapshot"
   ```

## Agent Decision Making

Agents use Gemini 2.5 Flash to make intelligent, selective decisions:

### Decision Process
1. **Event Analysis**: Agent analyzes event relevance to its role
2. **Policy Check**: Validates against role policies and permissions  
3. **Context Evaluation**: Considers current state and priorities
4. **Decision**: Chooses to act (`plan`, `execute`, `notify`) or not act (`noop`)
5. **Execution**: If acting, uses tools and emits follow-up events
6. **Logging**: Records decision rationale and execution results

### Example Decision Scenarios
- **High-impact task**: Planner creates detailed plan and emits `plan_ready`
- **Low-priority info**: Planner decides `noop` - no action required
- **Incomplete request**: Agent emits `information_request` for clarification
- **Policy violation**: Agent refuses action and logs compliance note

## Configuration

### Agents (`data/config/agents.json`)
Define agents, their roles, instance count, subscriptions, and custom instructions:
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
      "collaborators": ["executor_1"]
    }
  ]
}
```

### Roles (`data/config/roles.json`)
Define roles with allowed tools and data access scopes.

### Policies (`data/config/policies.json`)
Company-wide and role-specific policies that govern agent behavior.

### Tools (`data/config/tools.json`)
Available tools and their parameter schemas.

### RACI Matrix (`data/config/raci.json`)
Collaboration patterns using RACI (Responsible, Accountable, Consulted, Informed) model.

## Example Workflow

1. **Task Submission**: Client submits "incoming_task" event
2. **Instance Selection**: Available planner instance selected for processing
3. **Decision Making**: Agent uses Gemini 2.5 Flash to analyze task against policies
4. **Selective Action**: Agent decides whether task requires planning (high_impact) or not (low priority)
5. **Plan Creation**: If acting, planner creates detailed plan and emits "plan_ready" event  
6. **Parallel Processing**: Multiple executor instances can process different plan_ready events simultaneously
7. **Collaboration**: Executor instances perform actions and emit "task_completed"
8. **Comprehensive Logging**: All decisions, tool calls, and results logged to JSONL files

## Logs and Observability

Comprehensive logging system with structured JSONL files:

- **`logs/events.jsonl`** - All system events with timestamps and metadata
- **`logs/agent_decisions.jsonl`** - Complete agent decision logs with:
  - Decision rationale and chosen action type
  - Tool invocations and parameters
  - Event emissions and results
  - Execution errors and tool failures
- **`logs/agent_errors.jsonl`** - Error logs with stack traces
- **`logs/notifications.jsonl`** - System notifications and status updates

### Example Decision Log Entry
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
          "plan_title": "Plan for Concurrent Task 1 (High Impact)"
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
    "events_emitted": [{"type": "plan_ready", "id": "evt_a861f3c6"}],
    "errors": []
  }
}
```

## Development

### Project Structure

```
app/
├── main.py              # FastAPI application with instance management
├── agents/
│   └── runtime.py       # Agent execution engine with concurrency
├── events/
│   └── bus.py          # Event system with deduplication
├── policies/
│   └── engine.py       # Policy validation & RBAC
├── storage/
│   └── json_store.py   # Configuration & state storage
└── tools/
    └── core_tools.py   # LangChain tools with Pydantic v2

data/
├── config/             # JSON configuration files
│   ├── agents.json     # Agent definitions with instance counts
│   ├── roles.json      # Role definitions and permissions
│   ├── policies.json   # Policy rules and constraints
│   ├── tools.json      # Tool definitions and schemas
│   └── raci.json       # Collaboration matrix
└── state/              # Runtime state files
    ├── shared_memory.json    # Shared agent memory
    └── status_snapshot.json  # Current system status

logs/                   # JSONL log files
├── events.jsonl        # All events
├── agent_decisions.jsonl # Decision logs with execution results
├── agent_errors.jsonl  # Error logs
└── notifications.jsonl # System notifications

test_concurrent_processing.py  # Comprehensive concurrency test script
```

### Adding New Agents

1. Add agent definition to `data/config/agents.json` with desired instance count
2. Ensure role exists in `data/config/roles.json`
3. Update RACI matrix if collaboration needed
4. Restart system or call `/admin/reload-config`

### Adding New Tools

1. Implement tool as LangChain BaseTool in `app/tools/core_tools.py`
2. Add tool definition to `data/config/tools.json`
3. Update role permissions to include new tool
4. Register tool in `AVAILABLE_TOOLS` dictionary

### Configuring Concurrency

Adjust instance counts in `data/config/agents.json`:
```json
{
  "id": "my_agent",
  "instances": 5,  // Number of concurrent instances
  "subscriptions": ["event_type"]
}
```

## Security Considerations

- **Policy Enforcement**: Policies enforce ethical guidelines and data access controls
- **RBAC Protection**: Role-based access control prevents unauthorized tool usage
- **Input Validation**: JSON schema validation for all inputs and configurations
- **Model Safety**: Gemini model temperature set for deterministic, safe responses
- **Request Limits**: HTTP request tool has safety timeouts and size limits
- **Decision Logging**: All agent decisions logged for audit and compliance

## Performance & Scalability

### Current Capabilities
- **Concurrent Processing**: Multiple agent instances process events in parallel
- **In-Memory Performance**: Fast event routing and processing
- **Efficient Storage**: JSON configuration with JSONL append-only logs
- **Status Tracking**: Real-time instance monitoring and metrics

### Limitations (PoC)
- Single-process, in-memory event queue
- Local JSON file persistence only
- No distributed processing across machines
- Basic tool set (search, plan writer, HTTP, notifications)
- Simplified collaboration model

## Operational Scenarios

This system is designed for operational decision-making scenarios such as:

### Manufacturing Quality Control
- **Events**: Quality alerts, inspection results, equipment status
- **Decisions**: Route defective items, schedule maintenance, escalate issues
- **Agents**: Quality inspectors, maintenance schedulers, compliance officers

### Supply Chain Management  
- **Events**: Inventory levels, shipment delays, demand forecasts
- **Decisions**: Reorder supplies, reroute shipments, adjust production
- **Agents**: Inventory planners, logistics coordinators, demand analysts

### Financial Transaction Processing
- **Events**: Transaction requests, fraud alerts, compliance checks
- **Decisions**: Approve/deny transactions, flag suspicious activity, escalate risks
- **Agents**: Transaction processors, fraud analysts, compliance monitors

### IT Operations Management
- **Events**: System alerts, performance metrics, security incidents
- **Decisions**: Auto-remediate issues, scale resources, escalate outages
- **Agents**: System monitors, capacity planners, security responders

## Next Steps

- Implement vector search for document retrieval and knowledge management
- Add more sophisticated tool ecosystem (databases, APIs, file operations)
- Implement persistent agent memory and long-term context management
- Add streaming responses and real-time event updates via WebSocket
- Scale to distributed event processing with message queues
- Add advanced observability with metrics, traces, and dashboards
- Implement horizontal scaling across multiple processes/containers
- Add user authentication and multi-tenant support
- Create web dashboard for system monitoring and agent management