# Agent Decision-Making Guide

Complete documentation on how agents make intelligent, selective decisions in the Agentic System PoC.

## Overview

Agents in this system use Google's Gemini 2.5 Flash model to make intelligent, context-aware decisions about whether and how to respond to events. This selective decision-making is a key feature that prevents agents from automatically responding to every event.

## Decision-Making Architecture

```
Event Received
      ↓
Policy & Role Check ──→ Access Control
      ↓
Context Analysis ────→ LLM Decision Engine (Gemini 2.5 Flash)
      ↓
Decision Types:
├── plan          ──→ Create plan, emit plan_ready
├── execute       ──→ Use tools, perform actions  
├── notify        ──→ Send notifications/updates
├── request_info  ──→ Ask for more information
└── noop          ──→ No action required
      ↓
Tool Execution & Event Emission
      ↓
Comprehensive Logging
```

## Decision Process

### 1. Event Reception and Filtering

When an event is received:
```python
# Check if agent subscribes to this event type
if event.type not in agent.subscriptions:
    return  # Agent doesn't process this event type

# Route to available instance
available_instance = find_available_instance(agent_id)
if not available_instance:
    queue_event()  # All instances busy
```

### 2. Policy and RBAC Validation

```python
# Validate role permissions
if not policy_engine.validate_role_access(agent.role, event.type):
    log_policy_violation()
    return

# Check tool permissions
allowed_tools = get_role_tools(agent.role)
```

### 3. Context Gathering

The agent gathers context from multiple sources:
- **Event payload**: The specific event data
- **Shared memory**: Current system state and active projects
- **Agent history**: Previous decisions and actions
- **Role policies**: Behavioral guidelines and constraints
- **Custom instructions**: Agent-specific directives

### 4. LLM Decision Prompt

The system constructs a detailed prompt for Gemini 2.5 Flash:

```python
def build_decision_prompt(event, agent_config, context):
    prompt_parts = [
        f"You are {agent_config['name']}, a {agent_config['role']} agent.",
        f"Role: {get_role_description(agent_config['role'])}",
        f"Custom Instructions: {agent_config['custom_instructions']}",
        "",
        f"EVENT TO ANALYZE:",
        f"Type: {event.type}",
        f"Payload: {json.dumps(event.payload, indent=2)}",
        "",
        f"CURRENT CONTEXT:",
        f"Shared Memory: {json.dumps(context['shared_memory'], indent=2)}",
        "",
        f"POLICIES TO FOLLOW:",
    ]
    
    # Add relevant policies
    for policy in get_relevant_policies(agent_config['role'], event.type):
        prompt_parts.append(f"- {policy['title']}: {policy['description']}")
    
    prompt_parts.extend([
        "",
        "DECISION REQUIRED - ANALYZE THEN CHOOSE:",
        "You MUST decide whether to act or not based on:",
        "- Is this event relevant to your role and responsibilities?",
        "- Do your policies require or permit action?",
        "- Is the information sufficient to make a decision?",
        "- Does this align with your custom instructions?",
        "",
        "AVAILABLE ACTIONS:",
        "1. plan - Create a detailed plan (emit plan_ready event)",
        "2. execute - Perform actions using available tools",
        "3. notify - Send notifications or status updates", 
        "4. request_info - Request additional information",
        "5. noop - No action required (explain why)",
        "",
        "RESPONSE FORMAT (JSON):",
        "Respond with a JSON object containing your decision..."
    ])
    
    return "\n".join(prompt_parts)
```

### 5. LLM Decision Processing

Gemini 2.5 Flash analyzes the prompt and returns a structured decision:

```json
{
  "action_type": "plan",
  "reasoning": "This high-impact task requires detailed planning as per my role policies",
  "tool_invocations": [
    {
      "tool_id": "plan_writer",
      "params": {
        "plan": "Detailed plan content..."
      }
    }
  ],
  "emitted_events": [
    {
      "event_type": "plan_ready",
      "payload": {
        "plan_title": "Launch Marketing Campaign Plan",
        "task_id": "evt_abc123"
      }
    }
  ],
  "notes": "Creating comprehensive plan with timeline and resource allocation"
}
```

## Decision Types Explained

### 1. plan
**When used**: Planner agents receiving tasks that require structured planning

**Characteristics**:
- Creates detailed, actionable plans
- Emits `plan_ready` event for executors
- Includes step-by-step breakdown
- Assigns responsibilities to appropriate roles

**Example**:
```json
{
  "action_type": "plan",
  "tool_invocations": [
    {
      "tool_id": "plan_writer",
      "params": {
        "plan": "## Marketing Campaign Launch Plan\n1. Market research (Analyst)\n2. Content creation (Creator)\n3. Campaign execution (Executor)"
      }
    }
  ],
  "emitted_events": [
    {
      "event_type": "plan_ready", 
      "payload": {"plan_title": "Marketing Campaign Launch Plan", "task_id": "evt_abc123"}
    }
  ]
}
```

### 2. execute  
**When used**: Executor agents receiving actionable plans or direct execution requests

**Characteristics**:
- Uses tools to perform concrete actions
- May involve external API calls, notifications, or data processing
- Updates shared memory with progress
- Emits completion events

**Example**:
```json
{
  "action_type": "execute",
  "tool_invocations": [
    {
      "tool_id": "http_request",
      "params": {
        "url": "https://api.marketing.com/campaigns",
        "method": "POST",
        "data": {"name": "Q1 Launch", "budget": 50000}
      }
    },
    {
      "tool_id": "notification",
      "params": {
        "recipient": "marketing_team",
        "message": "Campaign Q1 Launch has been created"
      }
    }
  ],
  "emitted_events": [
    {
      "event_type": "task_completed",
      "payload": {"task_id": "evt_abc123", "status": "completed"}
    }
  ]
}
```

### 3. notify
**When used**: Any agent needing to communicate status updates or alerts

**Characteristics**:
- Sends notifications to users or systems
- Updates stakeholders on progress
- Reports completion or issues
- No tool execution, only communication

**Example**:
```json
{
  "action_type": "notify",
  "emitted_events": [
    {
      "event_type": "status_update",
      "payload": {
        "message": "Marketing campaign planning is complete",
        "status": "ready_for_execution",
        "next_steps": "Awaiting executor assignment"
      }
    }
  ]
}
```

### 4. request_info
**When used**: Agent lacks sufficient information to proceed

**Characteristics**:
- Identifies specific information gaps
- Requests clarification or additional data
- Pauses processing until information received
- Maintains context for follow-up

**Example**:
```json
{
  "action_type": "request_info", 
  "emitted_events": [
    {
      "event_type": "information_request",
      "payload": {
        "original_task_id": "evt_abc123",
        "requested_info": [
          "Target audience demographics",
          "Campaign budget constraints", 
          "Timeline and key milestones",
          "Success metrics and KPIs"
        ],
        "reason": "Need additional details to create comprehensive marketing campaign plan"
      }
    }
  ]
}
```

### 5. noop (No Operation)
**When used**: Agent determines no action is required

**Characteristics**:
- Explicitly decides not to act
- Provides reasoning for non-action
- Common for low-priority or irrelevant events
- Demonstrates intelligent selective processing

**Example**:
```json
{
  "action_type": "noop",
  "notes": "Event is marked as low priority and doesn't align with current high-impact focus areas. The information about competitor analysis can be reviewed later when there's a specific need for market intelligence."
}
```

## Decision Factors

### Role-Based Decision Making

**Planner Role**:
```json
{
  "focus_areas": [
    "Task decomposition and planning",
    "Resource allocation", 
    "Timeline development",
    "Risk assessment"
  ],
  "decision_criteria": [
    "Is this a plannable task?",
    "Does it require structured approach?",
    "Are there dependencies to consider?",
    "Is the scope clear and defined?"
  ]
}
```

**Executor Role**:
```json
{
  "focus_areas": [
    "Action implementation",
    "Tool usage and automation",
    "Progress tracking",
    "Deliverable creation"
  ],
  "decision_criteria": [
    "Is there a clear plan to execute?",
    "Do I have the necessary tools/permissions?",
    "Are dependencies satisfied?",
    "Is the expected outcome defined?"
  ]
}
```

### Priority-Based Decisions

**High-Impact Tasks**:
- Always receive detailed attention
- Trigger comprehensive planning
- Get priority resource allocation
- Generate detailed progress tracking

**Medium Priority Tasks**:
- Evaluated against current workload
- May be queued for later processing
- Receive standard processing approach
- Balanced resource allocation

**Low Priority Tasks**:
- Often result in `noop` decisions
- May be batched with similar tasks
- Minimal resource allocation
- Can be deferred or delegated

### Context-Aware Decisions

**Current System Load**:
```python
# Agent considers system state
if shared_memory.get('high_priority_tasks_active', 0) > 5:
    if event.priority != 'high_impact':
        return noop_decision("Focusing on high-priority tasks")
```

**Historical Context**:
```python
# Agent considers recent decisions
recent_decisions = get_recent_decisions(agent_id, hours=1)
similar_events = [d for d in recent_decisions 
                 if d.event_type == event.type]

if len(similar_events) > 3:
    return noop_decision("Similar events recently processed")
```

## Decision Quality Factors

### 1. Reasoning Quality
- Clear explanation of decision rationale
- Reference to specific policies or instructions
- Consideration of context and priorities
- Logical flow from analysis to conclusion

### 2. Action Appropriateness
- Action type matches the event and role
- Tool selection is relevant and authorized
- Event emissions follow expected patterns
- Resource usage is proportional to importance

### 3. Policy Compliance
- Adherence to company policies
- Respect for role boundaries and permissions
- Ethical considerations addressed
- Security and privacy requirements met

## Advanced Decision Patterns

### Conditional Logic
```json
{
  "action_type": "plan",
  "notes": "High-impact task with sufficient budget ($50,000+) warrants comprehensive planning. If budget were lower, would recommend simplified approach.",
  "conditional_factors": {
    "budget_threshold": 25000,
    "priority_level": "high_impact",
    "timeline_flexibility": "moderate"
  }
}
```

### Collaborative Decisions
```json
{
  "action_type": "plan",
  "collaboration_notes": "This plan requires input from both technical and marketing teams. Will coordinate with executor_1 for implementation and notify stakeholders of timeline.",
  "expected_collaborators": ["executor_1", "technical_reviewer"]
}
```

### Risk Assessment
```json
{
  "action_type": "request_info",
  "risk_analysis": {
    "identified_risks": [
      "Insufficient budget information may lead to over-scoped plan",
      "Unclear timeline could cause resource conflicts",
      "Missing stakeholder approval process"
    ],
    "mitigation_strategy": "Request complete project parameters before proceeding"
  }
}
```

## Monitoring Decision Quality

### Decision Metrics

Track decision effectiveness:
```python
# Decision outcome tracking
decision_metrics = {
    'plan_success_rate': 0.85,      # Plans that lead to successful execution
    'noop_accuracy': 0.92,          # Appropriate noop decisions
    'info_request_resolution': 0.78, # Info requests that get resolved
    'tool_execution_success': 0.89   # Successful tool executions
}
```

### Decision Analysis Queries

```bash
# Find all noop decisions with reasoning
cat logs/agent_decisions.jsonl | \
  jq 'select(.decision.action_type == "noop") | 
      {agent_id, event_id, reasoning: .decision.notes}'

# Analyze decision patterns by priority
cat logs/events.jsonl | \
  jq -r '.id + " " + .payload.priority' | \
  while read event_id priority; do
    decision=$(grep "\"event_id\": \"$event_id\"" logs/agent_decisions.jsonl | \
               jq -r '.decision.action_type')
    echo "$priority: $decision"
  done | sort | uniq -c
```

### Decision Quality Indicators

**Good Decision Indicators**:
- Clear, specific reasoning
- Appropriate action for event type
- Consistent with role and policies
- Successful tool execution
- Expected event emission patterns

**Poor Decision Indicators**:
- Generic or unclear reasoning
- Action mismatch with event/role
- Tool execution failures
- Policy violations
- Excessive information requests

## Tuning Decision Making

### Prompt Engineering

Adjust decision prompts for better outcomes:
```python
# Emphasize specific decision criteria
decision_emphasis = [
    "CRITICAL: Only act on high-impact tasks during peak hours",
    "PRIORITY: Focus on customer-facing issues first", 
    "EFFICIENCY: Batch similar tasks when possible"
]
```

### Policy Refinement

Update policies based on decision patterns:
```json
{
  "id": "task_prioritization_v2",
  "title": "Enhanced Task Prioritization",
  "rules": [
    "High-impact tasks always get immediate attention",
    "Medium tasks require workload assessment",
    "Low tasks can be batched or deferred up to 24 hours",
    "Customer escalations override all other priorities"
  ]
}
```

### Agent Instruction Optimization

Refine custom instructions based on decision analysis:
```json
{
  "custom_instructions": [
    "Before planning, verify budget and timeline constraints",
    "For marketing tasks, always consider target audience",
    "Escalate budget requests over $25,000 immediately",
    "Include risk assessment in all high-impact plans"
  ]
}
```

## Decision-Making Best Practices

### For System Administrators

1. **Monitor Decision Patterns**: Regularly analyze decision logs
2. **Tune Agent Instructions**: Refine based on observed behaviors
3. **Update Policies**: Keep policies current with business needs
4. **Balance Selectivity**: Ensure agents aren't too restrictive or permissive
5. **Performance Feedback**: Use execution outcomes to improve decision quality

### For Agent Configuration

1. **Clear Role Definition**: Define precise responsibilities and boundaries
2. **Specific Instructions**: Provide concrete, actionable guidance
3. **Policy Alignment**: Ensure agent instructions align with company policies
4. **Context Awareness**: Give agents sufficient context for good decisions
5. **Collaboration Clarity**: Define collaboration patterns and expectations

### For Event Design

1. **Rich Context**: Include sufficient information for decision-making
2. **Clear Priority**: Specify priority levels consistently
3. **Action Metadata**: Include hints about expected actions
4. **Correlation IDs**: Link related events for context
5. **Deadline Information**: Provide timeline constraints when relevant