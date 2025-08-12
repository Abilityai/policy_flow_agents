import json
import httpx
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Type
from langchain.tools import BaseTool
from pydantic import BaseModel, Field

from app.storage.json_store import store


class SearchInput(BaseModel):
    query: str = Field(description="Search query string")


class SearchTool(BaseTool):
    name: str = "search"
    description: str = "Lightweight search over internal documents"
    args_schema: Type[BaseModel] = SearchInput
    
    def _run(self, query: str) -> str:
        # Mock search implementation for PoC
        # In a real system, this would search through documents, databases, etc.
        mock_results = [
            {"title": "Company Handbook", "snippet": f"Found reference to '{query}' in employee guidelines"},
            {"title": "Technical Docs", "snippet": f"Documentation mentions '{query}' in system architecture"},
            {"title": "Process Guide", "snippet": f"Process documentation contains information about '{query}'"}
        ]
        
        return json.dumps({
            "query": query,
            "results": mock_results[:2],  # Return top 2 results
            "total_found": len(mock_results)
        })


class PlanWriterInput(BaseModel):
    plan: str = Field(description="The plan content to write")


class PlanWriterTool(BaseTool):
    name: str = "plan_writer"
    description: str = "Writes plans to shared memory"
    args_schema: Type[BaseModel] = PlanWriterInput
    
    def _run(self, plan: str) -> str:
        try:
            # Load current shared memory
            shared_memory = store.load_state('shared_memory')
            
            # Add the plan
            plan_entry = {
                "id": f"plan_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
                "content": plan,
                "created_at": datetime.utcnow().isoformat() + "Z",
                "status": "draft"
            }
            
            if 'plans' not in shared_memory:
                shared_memory['plans'] = []
            shared_memory['plans'].append(plan_entry)
            
            # Save updated shared memory
            store.save_state('shared_memory', shared_memory)
            
            return json.dumps({
                "success": True,
                "plan_id": plan_entry["id"],
                "message": "Plan written to shared memory"
            })
            
        except Exception as e:
            return json.dumps({
                "success": False,
                "error": str(e)
            })


class HttpRequestInput(BaseModel):
    method: str = Field(description="HTTP method (GET, POST, PUT, DELETE)")
    url: str = Field(description="Target URL")
    body: Optional[Dict[str, Any]] = Field(default=None, description="Request body for POST/PUT")


class HttpRequestTool(BaseTool):
    name: str = "http_request"
    description: str = "Makes HTTP requests"
    args_schema: Type[BaseModel] = HttpRequestInput
    
    def _run(self, method: str, url: str, body: Optional[Dict[str, Any]] = None) -> str:
        try:
            # For PoC, we'll make real HTTP requests but with safety limits
            with httpx.Client(timeout=10.0) as client:
                if method.upper() == "GET":
                    response = client.get(url)
                elif method.upper() == "POST":
                    response = client.post(url, json=body)
                elif method.upper() == "PUT":
                    response = client.put(url, json=body)
                elif method.upper() == "DELETE":
                    response = client.delete(url)
                else:
                    return json.dumps({
                        "success": False,
                        "error": f"Unsupported HTTP method: {method}"
                    })
                
                return json.dumps({
                    "success": True,
                    "status_code": response.status_code,
                    "headers": dict(response.headers),
                    "body": response.text[:1000]  # Limit response size
                })
                
        except Exception as e:
            return json.dumps({
                "success": False,
                "error": str(e)
            })


class NotifierInput(BaseModel):
    message: str = Field(description="The notification message")


class NotifierTool(BaseTool):
    name: str = "notifier"
    description: str = "Sends notifications to a mock channel"
    args_schema: Type[BaseModel] = NotifierInput
    
    def _run(self, message: str) -> str:
        # Mock notification system - in real system would integrate with Slack, email, etc.
        notification = {
            "id": f"notif_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
            "message": message,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "channel": "general",
            "sent": True
        }
        
        # Log notification to file for PoC
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        notifications_log = log_dir / "notifications.jsonl"
        
        with open(notifications_log, 'a', encoding='utf-8') as f:
            json.dump(notification, f, ensure_ascii=False)
            f.write('\n')
        
        return json.dumps({
            "success": True,
            "notification_id": notification["id"],
            "message": "Notification sent successfully"
        })


# Tool registry
AVAILABLE_TOOLS = {
    "search": SearchTool(),
    "plan_writer": PlanWriterTool(),
    "http_request": HttpRequestTool(),
    "notifier": NotifierTool()
}


def get_tools_for_role(role_id: str) -> List[BaseTool]:
    """Get tools allowed for a specific role"""
    try:
        roles_config = store.load_config('roles')
        role_config = None
        
        for role in roles_config.get('roles', []):
            if role['id'] == role_id:
                role_config = role
                break
        
        if not role_config:
            return []
        
        allowed_tools = role_config.get('allowed_tools', [])
        return [AVAILABLE_TOOLS[tool_id] for tool_id in allowed_tools if tool_id in AVAILABLE_TOOLS]
        
    except Exception:
        return []


def get_all_tools() -> List[BaseTool]:
    """Get all available tools"""
    return list(AVAILABLE_TOOLS.values())