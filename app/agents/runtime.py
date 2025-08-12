import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.schema import HumanMessage

from app.storage.json_store import store
from app.events.bus import event_bus, Event
from app.policies.engine import decision_validator, prompt_composer, PolicyViolationError, RBACViolationError
from app.tools.core_tools import get_tools_for_role, AVAILABLE_TOOLS


class AgentExecutionError(Exception):
    pass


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
        
    def is_available(self) -> bool:
        """Check if this instance is available to process events"""
        return self.status == 'idle'
    
    def set_status(self, status: str, event_id: Optional[str] = None):
        """Update instance status"""
        self.status = status
        self.current_event_id = event_id
        if status == 'idle':
            self.last_processed_event = self.current_event_id
            self.current_event_id = None


class AgentRuntime:
    def __init__(self, model_name: str = "gemini-2.5-flash"):
        self.model_name = model_name
        self.llm = None
        self.agents_config = {}
        self.agent_instances = {}  # agent_id -> [AgentInstance, ...]
        self.log_dir = Path("logs")
        self.log_dir.mkdir(exist_ok=True)
        
        # Initialize LLM if API key is available
        self._initialize_llm()
        self._load_agents_config()
    
    def _initialize_llm(self):
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            print("Warning: GOOGLE_API_KEY not set. Agent runtime will not function.")
            return
        
        try:
            self.llm = ChatGoogleGenerativeAI(
                model=self.model_name,
                google_api_key=api_key,
                temperature=0.7,
                max_output_tokens=2048,
            )
        except Exception as e:
            print(f"Failed to initialize Gemini model: {e}")
    
    def _load_agents_config(self):
        try:
            agents_config = store.load_config('agents')
            self.agents_config = {
                agent['id']: agent 
                for agent in agents_config.get('agents', [])
            }
            
            # Create agent instances
            self._create_agent_instances()
            
            # Subscribe agents to their event types
            for agent_id, agent_config in self.agents_config.items():
                subscriptions = agent_config.get('subscriptions', [])
                if subscriptions:
                    event_bus.subscribe(agent_id, subscriptions)
                    
        except Exception as e:
            print(f"Failed to load agents config: {e}")
    
    def _create_agent_instances(self):
        """Create instances for each agent based on configuration"""
        self.agent_instances = {}
        
        for agent_id, agent_config in self.agents_config.items():
            instance_count = agent_config.get('instances', 1)
            instances = []
            
            for i in range(instance_count):
                if instance_count == 1:
                    instance_id = agent_id  # Keep original ID for single instance
                else:
                    instance_id = f"{agent_id}_instance_{i+1}"
                
                instance = AgentInstance(instance_id, agent_config, self.llm)
                instances.append(instance)
            
            self.agent_instances[agent_id] = instances
            print(f"Created {instance_count} instance(s) for agent {agent_id}")
    
    def reload_config(self):
        """Reload configuration from disk"""
        decision_validator.reload_configs()
        self._load_agents_config()
    
    def _get_available_instance(self, agent_id: str) -> Optional[AgentInstance]:
        """Get an available instance for the given agent"""
        instances = self.agent_instances.get(agent_id, [])
        for instance in instances:
            if instance.is_available():
                return instance
        return None
    
    def process_event_for_agent(self, agent_id: str, event: Event) -> Optional[Dict[str, Any]]:
        """Process a single event for a specific agent using available instance"""
        if not self.llm:
            raise AgentExecutionError("LLM not initialized")
        
        # Find available instance
        instance = self._get_available_instance(agent_id)
        if not instance:
            return {
                "agent_id": agent_id,
                "event_id": event.id,
                "error": "No available instances",
                "success": False
            }
        
        return self._process_event_for_instance(instance, event)
    
    def _process_event_for_instance(self, instance: AgentInstance, event: Event) -> Optional[Dict[str, Any]]:
        """Process a single event for a specific agent instance"""
        agent_config = instance.agent_config
        agent_id = instance.agent_id
        instance_id = instance.instance_id
        
        try:
            # Load current state
            shared_memory = store.load_state('shared_memory')
            status_snapshot = store.load_state('status_snapshot')
            
            # Update instance status
            instance.set_status('processing', event.id)
            self._update_agent_status(instance_id, 'processing', event.id)
            
            # Compose prompt
            prompt = prompt_composer.compose_prompt(
                agent_config, 
                event.to_dict(), 
                shared_memory, 
                status_snapshot
            )
            
            # Get LLM decision
            decision = self._get_llm_decision(prompt)
            
            # Validate decision
            role_id = agent_config['role']
            decision_validator.validate_decision(agent_id, role_id, decision)
            
            # Execute decision
            execution_result = self._execute_decision(agent_id, decision, shared_memory)
            
            # Log decision and execution
            self._log_agent_decision(instance_id, event.id, decision, execution_result)
            
            # Log prompt and response for debugging/analysis
            self._log_prompt_response(instance_id, event.id, prompt, decision)
            
            # Update instance status
            instance.set_status('idle', None)
            self._update_agent_status(instance_id, 'idle', None)
            
            return {
                "agent_id": agent_id,
                "instance_id": instance_id, 
                "event_id": event.id,
                "decision": decision,
                "execution_result": execution_result,
                "success": True
            }
            
        except (PolicyViolationError, RBACViolationError) as e:
            error_msg = f"Policy/RBAC violation: {str(e)}"
            self._log_agent_error(instance_id, event.id, error_msg)
            instance.set_status('error', event.id)
            self._update_agent_status(instance_id, 'error', event.id)
            return {
                "agent_id": agent_id,
                "instance_id": instance_id,
                "event_id": event.id,
                "error": error_msg,
                "success": False
            }
        
        except Exception as e:
            error_msg = f"Execution error: {str(e)}"
            self._log_agent_error(instance_id, event.id, error_msg)
            instance.set_status('error', event.id)
            self._update_agent_status(instance_id, 'error', event.id)
            return {
                "agent_id": agent_id,
                "instance_id": instance_id,
                "event_id": event.id,
                "error": error_msg,
                "success": False
            }
    
    def _get_llm_decision(self, prompt: str) -> Dict[str, Any]:
        """Get decision from LLM"""
        try:
            # Add JSON format instruction
            json_prompt = f"{prompt}\n\nIMPORTANT: Respond with ONLY a valid JSON object. No other text before or after."
            
            message = HumanMessage(content=json_prompt)
            response = self.llm.invoke([message])
            
            # Parse JSON response
            response_text = response.content.strip()
            
            # Remove any markdown code block formatting if present
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.startswith('```'):
                response_text = response_text[3:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            # Try to extract JSON from text if it's embedded
            if '{' in response_text and '}' in response_text:
                start = response_text.find('{')
                end = response_text.rfind('}') + 1
                response_text = response_text[start:end]
            
            decision = json.loads(response_text)
            return decision
            
        except json.JSONDecodeError as e:
            # Log the actual response for debugging
            self._log_agent_error("system", "debug", f"LLM Response parsing failed. Raw response: {response.content[:500]}...")
            raise AgentExecutionError(f"Invalid JSON response from LLM: {e}")
        except Exception as e:
            raise AgentExecutionError(f"LLM call failed: {e}")
    
    def _execute_decision(self, agent_id: str, decision: Dict[str, Any], shared_memory: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the agent's decision"""
        execution_result = {
            "tool_results": [],
            "writes_applied": [],
            "events_emitted": [],
            "errors": []
        }
        
        # Execute tool invocations
        tool_invocations = decision.get('tool_invocations', [])
        for tool_invocation in tool_invocations:
            try:
                tool_id = tool_invocation['tool_id']
                params = tool_invocation['params']
                
                if tool_id not in AVAILABLE_TOOLS:
                    execution_result["errors"].append(f"Unknown tool: {tool_id}")
                    continue
                
                tool = AVAILABLE_TOOLS[tool_id]
                result = tool.invoke(params)
                execution_result["tool_results"].append({
                    "tool_id": tool_id,
                    "params": params,
                    "result": result
                })
                
            except Exception as e:
                execution_result["errors"].append(f"Tool execution error for {tool_id}: {str(e)}")
        
        # Apply writes to shared memory
        writes = decision.get('writes', {})
        if 'shared_memory' in writes:
            try:
                memory_writes = writes['shared_memory']
                for key, value in memory_writes.items():
                    if key in shared_memory:
                        if isinstance(value, list) and isinstance(shared_memory[key], list):
                            shared_memory[key].extend(value)
                        else:
                            shared_memory[key] = value
                    else:
                        shared_memory[key] = value
                    execution_result["writes_applied"].append(f"Updated {key}")
                
                # Save updated shared memory
                store.save_state('shared_memory', shared_memory)
                
            except Exception as e:
                execution_result["errors"].append(f"Write operation error: {str(e)}")
        
        # Emit events
        emitted_events = decision.get('emitted_events', [])
        for event_data in emitted_events:
            try:
                event = Event(
                    event_type=event_data['type'],
                    payload=event_data['payload'],
                    meta={"emitted_by": agent_id}
                )
                event_bus.publish(event)
                execution_result["events_emitted"].append({
                    "type": event.type,
                    "id": event.id
                })
                
            except Exception as e:
                execution_result["errors"].append(f"Event emission error: {str(e)}")
        
        return execution_result
    
    def _update_agent_status(self, agent_id: str, status: str, last_event_id: Optional[str]):
        """Update agent status in snapshot"""
        try:
            status_snapshot = store.load_state('status_snapshot')
            
            # Update timestamp
            status_snapshot['timestamp'] = datetime.utcnow().isoformat() + "Z"
            
            # Update or add agent status
            agents = status_snapshot.get('agents', [])
            agent_found = False
            
            for agent in agents:
                if agent['id'] == agent_id:
                    agent['status'] = status
                    agent['last_event'] = last_event_id
                    agent_found = True
                    break
            
            if not agent_found:
                agents.append({
                    'id': agent_id,
                    'status': status,
                    'last_event': last_event_id
                })
            
            status_snapshot['agents'] = agents
            store.save_state('status_snapshot', status_snapshot)
            
        except Exception as e:
            print(f"Failed to update agent status: {e}")
    
    def _log_agent_decision(self, agent_id: str, event_id: str, decision: Dict[str, Any], execution_result: Dict[str, Any]):
        """Log agent decision to JSONL file"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "agent_id": agent_id,
            "event_id": event_id,
            "decision": decision,
            "execution_result": execution_result
        }
        
        decisions_log = self.log_dir / "agent_decisions.jsonl"
        with open(decisions_log, 'a', encoding='utf-8') as f:
            json.dump(log_entry, f, ensure_ascii=False)
            f.write('\n')
    
    def _log_agent_error(self, agent_id: str, event_id: str, error: str):
        """Log agent error"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "agent_id": agent_id,
            "event_id": event_id,
            "error": error,
            "level": "error"
        }
        
        errors_log = self.log_dir / "agent_errors.jsonl"
        with open(errors_log, 'a', encoding='utf-8') as f:
            json.dump(log_entry, f, ensure_ascii=False)
            f.write('\n')
    
    def _log_prompt_response(self, agent_id: str, event_id: str, prompt: str, response: Dict[str, Any]):
        """Log full prompt and LLM response for analysis"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "agent_id": agent_id,
            "event_id": event_id,
            "prompt": prompt,
            "llm_response": response,
            "prompt_length": len(prompt),
            "response_length": len(str(response))
        }
        
        prompts_log = self.log_dir / "agent_prompts.jsonl"
        with open(prompts_log, 'a', encoding='utf-8') as f:
            json.dump(log_entry, f, ensure_ascii=False)
            f.write('\n')
    
    def tick_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Process one event for a specific agent if available"""
        next_event_data = event_bus.get_next_event()
        if not next_event_data:
            return None
        
        target_agent_id, event = next_event_data
        if target_agent_id != agent_id:
            # Put it back in queue (simplified approach for PoC)
            event_bus.queue.put((target_agent_id, event))
            return None
        
        return self.process_event_for_agent(agent_id, event)
    
    def tick_all_agents(self) -> List[Dict[str, Any]]:
        """Process all pending events for all agents"""
        results = []
        
        while True:
            next_event_data = event_bus.get_next_event()
            if not next_event_data:
                break
            
            agent_id, event = next_event_data
            result = self.process_event_for_agent(agent_id, event)
            if result:
                results.append(result)
        
        return results
    
    def get_agent_status(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a specific agent and all its instances"""
        if agent_id not in self.agents_config:
            return None
        
        instances = self.agent_instances.get(agent_id, [])
        instance_statuses = []
        
        for instance in instances:
            instance_statuses.append({
                "instance_id": instance.instance_id,
                "status": instance.status,
                "current_event": instance.current_event_id,
                "last_processed": instance.last_processed_event
            })
        
        # Overall agent status
        all_idle = all(inst.status == 'idle' for inst in instances)
        any_processing = any(inst.status == 'processing' for inst in instances)
        any_error = any(inst.status == 'error' for inst in instances)
        
        if any_error:
            overall_status = "error"
        elif any_processing:
            overall_status = "processing"
        elif all_idle:
            overall_status = "idle"
        else:
            overall_status = "mixed"
        
        return {
            "id": agent_id,
            "name": self.agents_config[agent_id]['name'],
            "role": self.agents_config[agent_id]['role'],
            "overall_status": overall_status,
            "instance_count": len(instances),
            "instances": instance_statuses,
            "subscriptions": self.agents_config[agent_id].get('subscriptions', [])
        }
    
    def get_all_agents(self) -> List[Dict[str, Any]]:
        """Get status of all agents"""
        return [self.get_agent_status(agent_id) for agent_id in self.agents_config.keys()]


# Global instance
agent_runtime = AgentRuntime()