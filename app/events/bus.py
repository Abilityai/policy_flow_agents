import json
import uuid
from datetime import datetime
from pathlib import Path
from queue import Queue
from threading import Lock
from typing import Any, Dict, List, Optional, Set


class Event:
    def __init__(self, event_type: str, payload: Dict[str, Any], event_id: Optional[str] = None, meta: Optional[Dict[str, Any]] = None):
        self.id = event_id or f"evt_{uuid.uuid4().hex[:8]}"
        self.type = event_type
        self.payload = payload
        self.timestamp = datetime.utcnow().isoformat() + "Z"
        self.meta = meta or {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "payload": self.payload,
            "timestamp": self.timestamp,
            "meta": self.meta
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Event':
        event = cls(
            event_type=data["type"],
            payload=data["payload"],
            event_id=data.get("id"),
            meta=data.get("meta", {})
        )
        if "timestamp" in data:
            event.timestamp = data["timestamp"]
        return event


class EventBus:
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        self.events_log = self.log_dir / "events.jsonl"
        
        # In-memory queue and tracking
        self.queue = Queue()
        self.processed_events: Set[str] = set()
        self.event_store: Dict[str, Event] = {}
        self.subscriptions: Dict[str, List[str]] = {}  # event_type -> [agent_ids]
        
        # Thread safety
        self.lock = Lock()
    
    def subscribe(self, agent_id: str, event_types: List[str]) -> None:
        with self.lock:
            for event_type in event_types:
                if event_type not in self.subscriptions:
                    self.subscriptions[event_type] = []
                if agent_id not in self.subscriptions[event_type]:
                    self.subscriptions[event_type].append(agent_id)
    
    def unsubscribe(self, agent_id: str, event_types: Optional[List[str]] = None) -> None:
        with self.lock:
            if event_types is None:
                # Unsubscribe from all event types
                for subscribers in self.subscriptions.values():
                    if agent_id in subscribers:
                        subscribers.remove(agent_id)
            else:
                for event_type in event_types:
                    if event_type in self.subscriptions and agent_id in self.subscriptions[event_type]:
                        self.subscriptions[event_type].remove(agent_id)
    
    def publish(self, event: Event) -> bool:
        with self.lock:
            # Check for duplicate
            if event.id in self.processed_events:
                return False
            
            # Store event
            self.event_store[event.id] = event
            self.processed_events.add(event.id)
            
            # Log to JSONL
            self._log_event(event)
            
            # Enqueue for subscribers
            subscribers = self.subscriptions.get(event.type, [])
            if subscribers:
                for agent_id in subscribers:
                    self.queue.put((agent_id, event))
            
            return True
    
    def publish_dict(self, event_type: str, payload: Dict[str, Any], event_id: Optional[str] = None) -> str:
        event = Event(event_type, payload, event_id)
        self.publish(event)
        return event.id
    
    def get_next_event(self) -> Optional[tuple[str, Event]]:
        try:
            return self.queue.get_nowait()
        except:
            return None
    
    def get_event(self, event_id: str) -> Optional[Event]:
        return self.event_store.get(event_id)
    
    def get_subscribers(self, event_type: str) -> List[str]:
        with self.lock:
            return self.subscriptions.get(event_type, []).copy()
    
    def _log_event(self, event: Event) -> None:
        with open(self.events_log, 'a', encoding='utf-8') as f:
            json.dump(event.to_dict(), f, ensure_ascii=False)
            f.write('\n')
    
    def load_events_from_log(self) -> List[Event]:
        events = []
        if not self.events_log.exists():
            return events
        
        try:
            with open(self.events_log, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            event_data = json.loads(line)
                            event = Event.from_dict(event_data)
                            events.append(event)
                            # Rebuild event store
                            self.event_store[event.id] = event
                            self.processed_events.add(event.id)
                        except json.JSONDecodeError:
                            continue
        except FileNotFoundError:
            pass
        
        return events
    
    def get_all_events(self) -> List[Event]:
        return list(self.event_store.values())
    
    def clear_queue(self) -> None:
        with self.lock:
            while not self.queue.empty():
                try:
                    self.queue.get_nowait()
                except:
                    break


# Global instance
event_bus = EventBus()