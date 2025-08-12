import os
from datetime import datetime
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel

from app.events.bus import event_bus, Event
from app.agents.runtime import agent_runtime
from app.storage.json_store import store


# Pydantic models for API
class EventCreate(BaseModel):
    type: str
    payload: Dict[str, Any]
    id: Optional[str] = None


class EventResponse(BaseModel):
    id: str
    accepted: bool
    message: Optional[str] = None


class AgentTickResponse(BaseModel):
    agent_id: str
    processed_event: Optional[Dict[str, Any]] = None
    message: str


class HealthResponse(BaseModel):
    status: str
    timestamp: str
    components: Dict[str, str]


# Initialize FastAPI app
app = FastAPI(
    title="Agentic System PoC",
    description="Policy-driven agentic system powered by Gemini 2.5",
    version="1.0.0"
)


@app.on_event("startup")
async def startup_event():
    """Initialize the system on startup"""
    # Load existing events from log
    event_bus.load_events_from_log()
    print("Agentic system started successfully")


# Event endpoints
@app.post("/events", response_model=EventResponse)
async def create_event(event: EventCreate, background_tasks: BackgroundTasks):
    """Ingest a new event"""
    try:
        # Create event
        new_event = Event(
            event_type=event.type,
            payload=event.payload,
            event_id=event.id
        )
        
        # Publish to event bus
        accepted = event_bus.publish(new_event)
        
        if accepted:
            # Trigger agent processing in background
            background_tasks.add_task(agent_runtime.tick_all_agents)
            
            return EventResponse(
                id=new_event.id,
                accepted=True,
                message="Event published and agents triggered"
            )
        else:
            return EventResponse(
                id=new_event.id,
                accepted=False,
                message="Event was duplicate (already processed)"
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process event: {str(e)}")


@app.get("/events/{event_id}")
async def get_event(event_id: str):
    """Fetch event by ID"""
    event = event_bus.get_event(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    return event.to_dict()


@app.get("/events")
async def list_events(limit: int = 50):
    """List recent events"""
    events = event_bus.get_all_events()
    # Sort by timestamp, most recent first
    sorted_events = sorted(events, key=lambda e: e.timestamp, reverse=True)
    return [event.to_dict() for event in sorted_events[:limit]]


# Agent endpoints
@app.get("/agents")
async def list_agents():
    """List all agents and their status"""
    return agent_runtime.get_all_agents()


@app.get("/agents/{agent_id}")
async def get_agent(agent_id: str):
    """Get specific agent details and status"""
    agent_status = agent_runtime.get_agent_status(agent_id)
    if not agent_status:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    return agent_status


@app.post("/agents/{agent_id}/tick", response_model=AgentTickResponse)
async def tick_agent(agent_id: str):
    """Force a single processing tick for specific agent"""
    try:
        # Check if agent exists
        agent_status = agent_runtime.get_agent_status(agent_id)
        if not agent_status:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Process one event for this agent
        result = agent_runtime.tick_agent(agent_id)
        
        if result:
            return AgentTickResponse(
                agent_id=agent_id,
                processed_event=result,
                message="Event processed successfully"
            )
        else:
            return AgentTickResponse(
                agent_id=agent_id,
                processed_event=None,
                message="No events available for this agent"
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to tick agent: {str(e)}")


# Admin endpoints
@app.post("/admin/reload-config")
async def reload_config():
    """Reload configuration from disk"""
    try:
        agent_runtime.reload_config()
        return {"message": "Configuration reloaded successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to reload config: {str(e)}")


@app.post("/admin/tick-all")
async def tick_all_agents():
    """Process all pending events across all agents"""
    try:
        results = agent_runtime.tick_all_agents()
        return {
            "processed_events": len(results),
            "results": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process events: {str(e)}")


# Memory and state endpoints
@app.get("/memory/shared")
async def get_shared_memory():
    """Get shared memory contents"""
    return store.load_state('shared_memory')


@app.put("/memory/shared")
async def update_shared_memory(memory: Dict[str, Any]):
    """Update shared memory (admin use)"""
    try:
        store.save_state('shared_memory', memory)
        return {"message": "Shared memory updated successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update shared memory: {str(e)}")


@app.get("/snapshot")
async def get_status_snapshot():
    """Get current status snapshot"""
    return store.load_state('status_snapshot')


# Health check
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """System health check"""
    components = {}
    
    # Check LLM
    components["llm"] = "ok" if agent_runtime.llm else "not_configured"
    
    # Check config files
    try:
        store.load_all_configs()
        components["config"] = "ok"
    except Exception:
        components["config"] = "error"
    
    # Check state files
    try:
        store.load_all_state()
        components["state"] = "ok"
    except Exception:
        components["state"] = "error"
    
    # Check event bus
    components["event_bus"] = "ok"
    
    # Overall status
    overall_status = "healthy" if all(status in ["ok", "not_configured"] for status in components.values()) else "degraded"
    
    return HealthResponse(
        status=overall_status,
        timestamp=datetime.utcnow().isoformat() + "Z",
        components=components
    )


# Root endpoint
@app.get("/")
async def root():
    """API root information"""
    return {
        "name": "Agentic System PoC",
        "version": "1.0.0",
        "description": "Policy-driven agentic system powered by Gemini 2.5",
        "endpoints": {
            "events": "/events",
            "agents": "/agents", 
            "memory": "/memory/shared",
            "snapshot": "/snapshot",
            "health": "/health",
            "admin": "/admin/*"
        }
    }


if __name__ == "__main__":
    import uvicorn
    
    # Get configuration from environment
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    
    uvicorn.run(app, host=host, port=port)