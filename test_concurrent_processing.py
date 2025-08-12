#!/usr/bin/env python3
"""
Concurrent Processing Test Script
Tests multiple agent instances processing events simultaneously
"""

import requests
import json
import time
import threading
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor


class ConcurrentProcessingTester:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        
    def submit_event(self, event_type, payload):
        """Submit an event and return response immediately"""
        try:
            response = requests.post(f"{self.base_url}/events", 
                                   json={"type": event_type, "payload": payload})
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            print(f"Error submitting event: {e}")
        return None
    
    def get_agent_status(self):
        """Get current agent status"""
        try:
            response = requests.get(f"{self.base_url}/agents")
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            print(f"Error getting agent status: {e}")
        return None
    
    def submit_multiple_events_rapidly(self, num_events=10):
        """Submit multiple events rapidly to test concurrent processing"""
        print(f"🚀 Submitting {num_events} events rapidly...")
        
        events_submitted = []
        start_time = time.time()
        
        # Submit events as fast as possible
        for i in range(num_events):
            payload = {
                "title": f"Concurrent Task {i+1}",
                "priority": "high_impact" if i % 3 == 0 else "medium",
                "batch": "concurrent_test",
                "task_number": i+1
            }
            
            result = self.submit_event("incoming_task", payload)
            if result:
                events_submitted.append(result['id'])
                print(f"  ✅ Event {i+1}: {result['id']}")
            else:
                print(f"  ❌ Event {i+1}: Failed")
        
        submission_time = time.time() - start_time
        print(f"📊 Submitted {len(events_submitted)} events in {submission_time:.2f}s")
        
        return events_submitted
    
    def monitor_concurrent_processing(self, duration=30):
        """Monitor agent instances during processing"""
        print(f"🔍 Monitoring concurrent processing for {duration}s...")
        
        start_time = time.time()
        snapshots = []
        
        while time.time() - start_time < duration:
            agents_status = self.get_agent_status()
            if agents_status:
                timestamp = datetime.now().isoformat()
                snapshot = {
                    "timestamp": timestamp,
                    "agents": agents_status
                }
                snapshots.append(snapshot)
                
                # Print current status
                print(f"\n📸 {timestamp}")
                for agent in agents_status:
                    processing_count = sum(1 for inst in agent['instances'] if inst['status'] == 'processing')
                    idle_count = sum(1 for inst in agent['instances'] if inst['status'] == 'idle')
                    error_count = sum(1 for inst in agent['instances'] if inst['status'] == 'error')
                    
                    print(f"  {agent['id']:12} ({agent['instance_count']} instances): "
                          f"Processing={processing_count}, Idle={idle_count}, Error={error_count}")
                    
                    # Show active instances
                    for inst in agent['instances']:
                        if inst['status'] != 'idle':
                            print(f"    └─ {inst['instance_id']}: {inst['status']} | Event: {inst.get('current_event', 'None')}")
            
            time.sleep(2)
        
        return snapshots
    
    def analyze_concurrency_results(self, snapshots):
        """Analyze the concurrent processing results"""
        print(f"\n📈 CONCURRENCY ANALYSIS:")
        print("=" * 50)
        
        max_concurrent = 0
        total_processing_time = 0
        instance_utilization = {}
        
        for snapshot in snapshots:
            concurrent_count = 0
            for agent in snapshot['agents']:
                for instance in agent['instances']:
                    if instance['status'] == 'processing':
                        concurrent_count += 1
                        
                        # Track instance utilization
                        inst_id = instance['instance_id']
                        if inst_id not in instance_utilization:
                            instance_utilization[inst_id] = 0
                        instance_utilization[inst_id] += 1
            
            max_concurrent = max(max_concurrent, concurrent_count)
            total_processing_time += concurrent_count
        
        print(f"📊 Peak Concurrent Processing: {max_concurrent} instances")
        print(f"📊 Total Instance-Seconds: {total_processing_time * 2}s (snapshots every 2s)")
        
        print(f"\n📊 Instance Utilization:")
        for inst_id, busy_snapshots in instance_utilization.items():
            utilization_pct = (busy_snapshots / len(snapshots)) * 100
            print(f"  {inst_id:20}: {busy_snapshots:2}/{len(snapshots)} snapshots ({utilization_pct:5.1f}% busy)")
        
        # Check for true parallelism
        parallel_events = [s for s in snapshots if sum(1 for a in s['agents'] for i in a['instances'] if i['status'] == 'processing') > 1]
        
        print(f"\n🎯 Parallelism Evidence:")
        print(f"  Snapshots with >1 concurrent processing: {len(parallel_events)}/{len(snapshots)}")
        
        if parallel_events:
            print(f"  ✅ TRUE CONCURRENT PROCESSING ACHIEVED!")
            print(f"  Example concurrent snapshot:")
            example = parallel_events[0]
            for agent in example['agents']:
                processing_instances = [i for i in agent['instances'] if i['status'] == 'processing']
                if processing_instances:
                    print(f"    {agent['id']}: {len(processing_instances)} instances processing simultaneously")
        else:
            print(f"  ⚠️  No concurrent processing detected - may need more events or faster submission")
    
    def run_concurrent_test(self):
        """Run complete concurrent processing test"""
        print("🎯 CONCURRENT PROCESSING TEST")
        print("=" * 50)
        
        # Check system health first
        try:
            health = requests.get(f"{self.base_url}/health").json()
            if health['status'] != 'healthy':
                print("❌ System not healthy")
                return
            print("✅ System is healthy")
        except:
            print("❌ Cannot connect to system")
            return
        
        # Show initial state
        print(f"\n📊 Initial Agent Configuration:")
        agents_status = self.get_agent_status()
        if agents_status:
            for agent in agents_status:
                print(f"  {agent['id']}: {agent['instance_count']} instances ({agent['overall_status']})")
        
        # Submit events rapidly
        events = self.submit_multiple_events_rapidly(15)
        
        if not events:
            print("❌ No events submitted successfully")
            return
        
        # Monitor processing
        snapshots = self.monitor_concurrent_processing(20)
        
        # Analyze results
        self.analyze_concurrency_results(snapshots)
        
        # Final status
        print(f"\n🏁 Final Status:")
        final_agents = self.get_agent_status()
        if final_agents:
            for agent in final_agents:
                print(f"  {agent['id']}: {agent['overall_status']} | {agent['instance_count']} instances")


if __name__ == "__main__":
    tester = ConcurrentProcessingTester()
    tester.run_concurrent_test()