#!/usr/bin/env python3
"""
Event Stream Simulation Script
Tests agent decision-making with diverse event types to demonstrate selective behavior
"""

import requests
import json
import time
import sys
from datetime import datetime


class EventStreamSimulator:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.events = []
        
    def submit_event(self, event_type, payload, wait_time=3):
        """Submit an event and wait for processing"""
        print(f"\n🎯 Submitting: {event_type}")
        print(f"   Payload: {json.dumps(payload, indent=2)}")
        
        response = requests.post(f"{self.base_url}/events", 
                               json={"type": event_type, "payload": payload})
        
        if response.status_code == 200:
            event_data = response.json()
            print(f"   ✅ Event {event_data['id']} accepted")
            time.sleep(wait_time)  # Wait for processing
            return event_data['id']
        else:
            print(f"   ❌ Failed: {response.status_code}")
            return None
    
    def check_agent_decisions(self):
        """Check agent status and recent decisions"""
        agents_response = requests.get(f"{self.base_url}/agents")
        if agents_response.status_code == 200:
            agents = agents_response.json()
            print(f"\n📊 Agent Status:")
            for agent in agents:
                print(f"   - {agent['id']} ({agent['role']}): {agent['status']} | Last event: {agent.get('last_event', 'None')}")
        
        # Show recent decision if available
        try:
            with open('logs/agent_decisions.jsonl', 'r') as f:
                lines = f.readlines()
                if lines:
                    last_decision = json.loads(lines[-1])
                    print(f"   💭 Last decision: {last_decision['decision']['action_type']} by {last_decision['agent_id']}")
                    print(f"      Reasoning: {last_decision['decision'].get('notes', 'No notes')[:100]}...")
        except:
            print("   📝 No recent decisions found")
    
    def run_diverse_event_stream(self):
        """Run a comprehensive test with diverse events"""
        print("🚀 STARTING DIVERSE EVENT STREAM TEST")
        print("=" * 50)
        print("Testing agent decision-making with various event types...")
        
        # Test 1: Relevant task for planner
        self.submit_event("incoming_task", {
            "title": "Design new API architecture",
            "priority": "high_impact",
            "department": "engineering"
        })
        self.check_agent_decisions()
        
        # Test 2: Irrelevant event (should trigger noop)
        self.submit_event("system_maintenance", {
            "type": "database_backup",
            "scheduled_time": "03:00 UTC",
            "duration": "30 minutes"
        })
        self.check_agent_decisions()
        
        # Test 3: Information request
        self.submit_event("info_available", {
            "source": "market_research",
            "topic": "competitor_analysis",
            "urgency": "low"
        })
        self.check_agent_decisions()
        
        # Test 4: Low priority task (test decision logic)
        self.submit_event("incoming_task", {
            "title": "Update company wiki",
            "priority": "low",
            "deadline": "next_month"
        })
        self.check_agent_decisions()
        
        # Test 5: Urgent but incomplete information
        self.submit_event("incoming_task", {
            "title": "URGENT: Handle customer escalation",
            "priority": "critical",
            # Missing key details intentionally
        })
        self.check_agent_decisions()
        
        # Test 6: Event outside business domain
        self.submit_event("weather_alert", {
            "type": "storm_warning",
            "location": "regional_office",
            "severity": "moderate"
        })
        self.check_agent_decisions()
        
        # Test 7: Another high-impact task for comparison
        self.submit_event("incoming_task", {
            "title": "Launch mobile app beta",
            "priority": "high_impact", 
            "budget": 100000,
            "timeline": "Q1_2025"
        })
        self.check_agent_decisions()
        
        print(f"\n🎉 EVENT STREAM SIMULATION COMPLETE")
        print("=" * 50)
        
        # Final analysis
        self.analyze_results()
    
    def analyze_results(self):
        """Analyze the decision patterns"""
        print(f"\n📈 DECISION ANALYSIS:")
        
        try:
            # Count decisions by type
            decisions = {"noop": 0, "plan": 0, "execute": 0, "notify": 0, "request_info": 0}
            agent_actions = {"planner_1": [], "executor_1": []}
            
            with open('logs/agent_decisions.jsonl', 'r') as f:
                for line in f:
                    decision_log = json.loads(line)
                    action = decision_log['decision']['action_type']
                    agent = decision_log['agent_id']
                    
                    decisions[action] += 1
                    agent_actions[agent].append(action)
            
            print(f"   Decision Distribution:")
            for action, count in decisions.items():
                print(f"     - {action}: {count}")
            
            print(f"\n   Agent Behavior:")
            for agent, actions in agent_actions.items():
                print(f"     - {agent}: {actions}")
            
            # Show selective behavior examples
            print(f"\n   🧠 Evidence of Intelligent Decision-Making:")
            with open('logs/agent_decisions.jsonl', 'r') as f:
                lines = f.readlines()[-7:]  # Last 7 decisions
                
                for line in lines:
                    decision_log = json.loads(line)
                    action = decision_log['decision']['action_type'] 
                    notes = decision_log['decision'].get('notes', '')[:150]
                    event_id = decision_log['event_id']
                    
                    print(f"     {event_id}: {action.upper()} - {notes}...")
        
        except Exception as e:
            print(f"   Error analyzing results: {e}")
    
    def check_system_health(self):
        """Verify system is ready"""
        try:
            response = requests.get(f"{self.base_url}/health")
            if response.status_code == 200:
                health = response.json()
                if health['status'] == 'healthy' and health['components']['llm'] == 'ok':
                    print("✅ System is healthy and LLM is configured")
                    return True
                else:
                    print(f"❌ System not ready: {health}")
                    return False
        except:
            print("❌ Cannot connect to system")
            return False


if __name__ == "__main__":
    simulator = EventStreamSimulator()
    
    if not simulator.check_system_health():
        print("Please start the system first: uvicorn app.main:app --host 0.0.0.0 --port 8000")
        sys.exit(1)
    
    simulator.run_diverse_event_stream()