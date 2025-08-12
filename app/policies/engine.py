from typing import Any, Dict, List, Optional, Set
from app.storage.json_store import store


class PolicyViolationError(Exception):
    pass


class RBACViolationError(Exception):
    pass


class DecisionValidator:
    def __init__(self):
        self.roles = {}
        self.policies = {}
        self.raci_matrix = {}
        self.reload_configs()
    
    def reload_configs(self) -> None:
        configs = store.load_all_configs()
        
        # Load roles
        roles_config = configs.get('roles', {})
        self.roles = {role['id']: role for role in roles_config.get('roles', [])}
        
        # Load policies
        self.policies = configs.get('policies', {})
        
        # Load RACI matrix
        raci_config = configs.get('raci', {})
        self.raci_matrix = {}
        for entry in raci_config.get('matrix', []):
            event_type = entry['event_type']
            self.raci_matrix[event_type] = {k: v for k, v in entry.items() if k != 'event_type'}
    
    def get_role_permissions(self, role_id: str) -> Dict[str, Any]:
        return self.roles.get(role_id, {})
    
    def validate_tool_access(self, role_id: str, tool_ids: List[str]) -> None:
        role = self.roles.get(role_id)
        if not role:
            raise RBACViolationError(f"Unknown role: {role_id}")
        
        allowed_tools = set(role.get('allowed_tools', []))
        for tool_id in tool_ids:
            if tool_id not in allowed_tools:
                raise RBACViolationError(f"Role {role_id} not allowed to use tool: {tool_id}")
    
    def validate_data_access(self, role_id: str, data_scopes: List[str]) -> None:
        role = self.roles.get(role_id)
        if not role:
            raise RBACViolationError(f"Unknown role: {role_id}")
        
        allowed_scopes = set(role.get('data_scopes', []))
        for scope in data_scopes:
            if scope not in allowed_scopes:
                raise RBACViolationError(f"Role {role_id} not allowed to access: {scope}")
    
    def validate_write_access(self, role_id: str, write_scopes: List[str]) -> None:
        role = self.roles.get(role_id)
        if not role:
            raise RBACViolationError(f"Unknown role: {role_id}")
        
        allowed_writes = set(role.get('write_scopes', []))
        for scope in write_scopes:
            if scope not in allowed_writes:
                raise RBACViolationError(f"Role {role_id} not allowed to write to: {scope}")
    
    def validate_decision(self, agent_id: str, role_id: str, decision: Dict[str, Any]) -> None:
        # Validate decision structure
        required_fields = ['action_type']
        for field in required_fields:
            if field not in decision:
                raise PolicyViolationError(f"Missing required field in decision: {field}")
        
        # Validate tool invocations
        tool_invocations = decision.get('tool_invocations', [])
        if tool_invocations:
            tool_ids = [tool['tool_id'] for tool in tool_invocations]
            self.validate_tool_access(role_id, tool_ids)
        
        # Validate writes
        writes = decision.get('writes', {})
        if writes:
            write_scopes = []
            if 'shared_memory' in writes:
                write_scopes.append('shared_memory.write')
            if 'plans' in writes.get('shared_memory', {}):
                write_scopes.append('plans.write')
            if 'tasks' in writes.get('shared_memory', {}):
                write_scopes.append('tasks.write')
            
            if write_scopes:
                self.validate_write_access(role_id, write_scopes)
        
        # Validate event emission
        emitted_events = decision.get('emitted_events', [])
        if emitted_events:
            self.validate_write_access(role_id, ['events.emit'])
    
    def check_raci_responsibility(self, event_type: str, role_id: str) -> Optional[str]:
        raci_entry = self.raci_matrix.get(event_type, {})
        return raci_entry.get(role_id)
    
    def get_responsible_roles(self, event_type: str) -> List[str]:
        raci_entry = self.raci_matrix.get(event_type, {})
        return [role for role, responsibility in raci_entry.items() if responsibility in ['R', 'A']]
    
    def validate_collaboration(self, agent_id: str, collaborator_ids: List[str]) -> None:
        configs = store.load_all_configs()
        agents_config = configs.get('agents', {})
        
        agent_config = None
        for agent in agents_config.get('agents', []):
            if agent['id'] == agent_id:
                agent_config = agent
                break
        
        if not agent_config:
            raise PolicyViolationError(f"Agent {agent_id} not found in configuration")
        
        allowed_collaborators = set(agent_config.get('collaborators', []))
        for collab_id in collaborator_ids:
            if collab_id not in allowed_collaborators:
                raise PolicyViolationError(f"Agent {agent_id} not allowed to collaborate with {collab_id}")


class PromptComposer:
    def __init__(self):
        self.validator = DecisionValidator()
    
    def compose_prompt(self, agent_config: Dict[str, Any], event: Dict[str, Any], 
                      shared_memory: Dict[str, Any], status_snapshot: Dict[str, Any]) -> str:
        
        role_id = agent_config['role']
        
        # Get policies
        company_policies = self.validator.policies.get('company_policies', [])
        role_policies = self.validator.policies.get('role_policies', {}).get(role_id, [])
        custom_instructions = agent_config.get('custom_instructions', [])
        
        # Get role constraints
        role_config = self.validator.roles.get(role_id, {})
        allowed_tools = role_config.get('allowed_tools', [])
        data_scopes = role_config.get('data_scopes', [])
        write_scopes = role_config.get('write_scopes', [])
        
        # Build prompt
        prompt_parts = []
        
        # System identity
        prompt_parts.append(f"You are {agent_config['name']} (ID: {agent_config['id']}) with role: {role_config.get('name', role_id)}")
        
        # Company policies
        if company_policies:
            prompt_parts.append("\nCOMPANY POLICIES:")
            for policy in company_policies:
                prompt_parts.append(f"- {policy}")
        
        # Role policies
        if role_policies:
            prompt_parts.append(f"\nROLE POLICIES FOR {role_id.upper()}:")
            for policy in role_policies:
                prompt_parts.append(f"- {policy}")
        
        # Custom instructions
        if custom_instructions:
            prompt_parts.append(f"\nCUSTOM INSTRUCTIONS:")
            for instruction in custom_instructions:
                prompt_parts.append(f"- {instruction}")
        
        # Role constraints
        prompt_parts.append(f"\nROLE CONSTRAINTS:")
        prompt_parts.append(f"- Allowed tools: {', '.join(allowed_tools) if allowed_tools else 'None'}")
        prompt_parts.append(f"- Data access: {', '.join(data_scopes) if data_scopes else 'None'}")
        prompt_parts.append(f"- Write permissions: {', '.join(write_scopes) if write_scopes else 'None'}")
        
        # Current status
        prompt_parts.append(f"\nCURRENT STATUS:")
        prompt_parts.append(f"- Timestamp: {status_snapshot.get('timestamp', 'Not set')}")
        agent_status = next((a for a in status_snapshot.get('agents', []) if a['id'] == agent_config['id']), {})
        prompt_parts.append(f"- Your status: {agent_status.get('status', 'unknown')}")
        
        # Shared memory excerpt
        prompt_parts.append(f"\nSHARED MEMORY EXCERPT:")
        for key, value in shared_memory.items():
            if isinstance(value, list):
                prompt_parts.append(f"- {key}: {len(value)} items")
                if value:  # Show recent items
                    recent_items = value[-3:] if len(value) > 3 else value
                    for i, item in enumerate(recent_items):
                        prompt_parts.append(f"  {i+1}. {str(item)[:100]}...")
            else:
                prompt_parts.append(f"- {key}: {str(value)[:100]}")
        
        # Current event
        prompt_parts.append(f"\nCURRENT EVENT:")
        prompt_parts.append(f"- Type: {event['type']}")
        prompt_parts.append(f"- Payload: {event['payload']}")
        prompt_parts.append(f"- ID: {event['id']}")
        prompt_parts.append(f"- Timestamp: {event['timestamp']}")
        
        # RACI context
        raci_responsibility = self.validator.check_raci_responsibility(event['type'], role_id)
        if raci_responsibility:
            raci_meaning = {
                'R': 'Responsible (you should act on this)',
                'A': 'Accountable (you should oversee this)', 
                'C': 'Consulted (you should provide input)',
                'I': 'Informed (you should be aware of this)'
            }
            prompt_parts.append(f"\nRACI RESPONSIBILITY: {raci_responsibility} - {raci_meaning.get(raci_responsibility, '')}")
        
        # Decision format with emphasis on choice
        prompt_parts.append(f"\nDECISION REQUIRED - ANALYZE THEN CHOOSE:")
        prompt_parts.append("You MUST decide whether to act or not based on:")
        prompt_parts.append("- Is this event relevant to your role and responsibilities?")
        prompt_parts.append("- Do your policies require or permit action?")
        prompt_parts.append("- Is there sufficient information to act appropriately?")
        prompt_parts.append("- Would acting add value or is it better to wait?")
        
        prompt_parts.append(f"\nVALID ACTION TYPES:")
        prompt_parts.append('- "noop": Take no action (explain why in notes)')
        prompt_parts.append('- "plan": Create plans (planner role only)')
        prompt_parts.append('- "execute": Perform tasks (executor role only)')
        prompt_parts.append('- "request_info": Ask for more information')
        prompt_parts.append('- "notify": Send notifications')
        
        prompt_parts.append(f"\nRESPOND WITH JSON ONLY:")
        prompt_parts.append('{"action_type": "noop", "notes": "Not relevant to my role"} OR {"action_type": "plan", "tool_invocations": [{"tool_id": "search", "params": {"query": "example"}}], "notes": "Creating plan because..."}')
        prompt_parts.append("\nRequired: action_type, notes. Optional: tool_invocations, writes, emitted_events.")
        
        return '\n'.join(prompt_parts)


# Global instances
decision_validator = DecisionValidator()
prompt_composer = PromptComposer()