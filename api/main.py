"""
Customer Pulse AI - FastAPI Server
Serves as the backend API for the React frontend
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from storage.db import (
    init_db,
    get_all_clients,
    get_client_by_id,
    create_client,
    update_client,
    archive_client,
    delete_client,
    get_messages_for_client,
    add_manual_message,
    get_latest_pulse,
    save_pulse,
    update_action_item_status,
    update_internal_notes,
    get_sentiment_trend,
    insert_message,
)
from pipeline.poll import run_poll
from pipeline.summarizer_with_ai import build_client_pulse
from models import ClientPulse, CanonicalMessage
from config import USE_REAL_LLM

# Import ingestion router
from api.ingestion import router as ingestion_router

app = FastAPI(title="Customer Pulse AI API", version="1.0.0")

# Register ingestion router
app.include_router(ingestion_router)

# Enable CORS for frontend - allow all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=".*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    init_db()
    # Check if we have any clients, if not, run the pipeline to import sandbox data
    clients = get_all_clients()
    if not clients:
        print("No clients found. Running pipeline to import sandbox data...")
        try:
            run_poll()
            print("Sandbox data imported successfully!")
        except Exception as e:
            print(f"Warning: Failed to import sandbox data: {e}")

# ============ Request/Response Models ============

class CreateClientRequest(BaseModel):
    name: str
    owner: str
    tier: str = "Growth"
    keywords: List[str] = []

class UpdateClientRequest(BaseModel):
    name: Optional[str] = None
    owner: Optional[str] = None
    tier: Optional[str] = None
    risk: Optional[str] = None

class ManualMessageRequest(BaseModel):
    client_id: str
    source: str
    sender: str
    content: str

class ActionItemUpdateRequest(BaseModel):
    client_id: str
    action_id: str
    status: str

class NotesUpdateRequest(BaseModel):
    client_id: str
    notes: str

# ============ Client APIs ============

@app.get("/api/clients")
def list_clients():
    """Get all clients"""
    clients = get_all_clients()
    return clients

@app.get("/api/clients/{client_id}")
def get_client(client_id: str):
    """Get a single client by ID"""
    client = get_client_by_id(client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    return client

@app.post("/api/clients")
def create_new_client(request: CreateClientRequest):
    """Create a new client"""
    client_id = create_client(request.name, request.owner, request.tier, request.keywords)
    if not client_id:
        raise HTTPException(status_code=500, detail="Failed to create client")
    return {"id": client_id, "message": "Client created successfully"}

@app.patch("/api/clients/{client_id}")
def update_client_info(client_id: str, request: UpdateClientRequest):
    """Update client information"""
    update_data = {k: v for k, v in request.model_dump().items() if v is not None}
    success = update_client(client_id, **update_data)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to update client")
    return {"message": "Client updated successfully"}

@app.post("/api/clients/{client_id}/archive")
def toggle_archive(client_id: str):
    """Toggle client archive status"""
    success = archive_client(client_id)
    if not success:
        raise HTTPException(status_code=404, detail="Client not found")
    return {"message": "Client archive status toggled"}

@app.delete("/api/clients/{client_id}")
def delete_client_data(client_id: str):
    """Delete a client"""
    success = delete_client(client_id)
    if not success:
        raise HTTPException(status_code=404, detail="Client not found")
    return {"message": "Client deleted successfully"}

# ============ Message APIs ============

@app.post("/api/messages")
def add_message(request: ManualMessageRequest):
    """Add a manual message to a client"""
    success = add_manual_message(request.client_id, request.source, request.sender, request.content)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to add message")
    return {"message": "Message added successfully"}

@app.get("/api/clients/{client_id}/messages")
def get_client_messages(client_id: str):
    """Get all messages for a client"""
    messages = get_messages_for_client(client_id)
    return messages

# ============ Pulse APIs ============

@app.get("/api/clients/{client_id}/pulse")
def get_client_pulse(client_id: str):
    """Get the latest pulse for a client"""
    pulse = get_latest_pulse(client_id)
    if not pulse:
        return {"summary": "No pulse data available", "risks": [], "actionItems": [], "sentimentScore": 0.5}
    return pulse.model_dump()

@app.post("/api/clients/{client_id}/action-item")
def update_action_item(request: ActionItemUpdateRequest):
    """Update action item status"""
    success = update_action_item_status(request.client_id, request.action_id, request.status)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to update action item")
    return {"message": "Action item updated"}

@app.patch("/api/clients/{client_id}/notes")
def update_notes(client_id: str, request: NotesUpdateRequest):
    """Update internal notes"""
    success = update_internal_notes(client_id, request.notes)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to update notes")
    return {"message": "Notes updated successfully"}

# ============ Trend APIs ============

@app.get("/api/clients/{client_id}/trend")
def get_client_trend(client_id: str, days: int = 30):
    """Get sentiment trend for a client"""
    trend = get_sentiment_trend(client_id, days)
    return trend

# ============ Pipeline APIs ============

@app.post("/api/pipeline/run")
def run_pipeline(background_tasks: BackgroundTasks = None):
    """Run the full pipeline to ingest messages and generate pulses"""
    try:
        # Run synchronously for now
        clients = run_poll()
        return {"message": "Pipeline completed", "clients_updated": list(clients) if clients else []}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline failed: {str(e)}")

@app.post("/api/pipeline/refresh/{client_id}")
def refresh_client_pulse(client_id: str):
    """Refresh pulse for a specific client (force regenerate)"""
    try:
        pulse = build_client_pulse(client_id, force_refresh=True)
        if pulse:
            save_pulse(pulse)
            return {"message": "Pulse refreshed", "pulse": pulse.model_dump()}
        return {"message": "No messages to analyze"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to refresh pulse: {str(e)}")

# ============ Health Check ============

@app.get("/api/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
