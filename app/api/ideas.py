from fastapi import APIRouter, Depends, HTTPException
from typing import List, Optional
from datetime import datetime

from app.db import db, get_db
from app.models import IdeaStatus, VideoStatus, EventLevel, EventType

router = APIRouter(tags=["ideas"])

@router.get("/")
async def list_ideas(status: Optional[str] = None):
    """List all ideas, optionally filtered by status."""
    ideas = await db.list_ideas(status=status)
    return ideas

@router.get("/{id}")
async def get_idea(id: str):
    """Get a single idea by ID."""
    idea = await db.get_idea(id)
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")
    return idea

@router.post("/generate")
async def generate_idea():
    """Trigger new idea generation."""
    # Placeholder for actual generation logic
    idea_data = {
        "status": IdeaStatus.cho_duyet.value,
        "topic": "Sample Topic",
        "message": "Sample Message",
        "outline": "Sample Outline",
        "closing_line": "Sample Closing Line"
    }
    new_idea = await db.create_idea(idea_data)
    return new_idea

@router.post("/{id}/approve")
async def approve_idea(id: str, edits: dict = None):
    """Approve an idea, with optional edits, and create a video record."""
    idea = await db.get_idea(id)
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")
    
    # Normally we would validate state transition here using app.state_machine
    
    update_data = {"status": IdeaStatus.da_duyet.value, "decided_at": datetime.now().isoformat()}
    if edits:
        update_data.update({k: v for k, v in edits.items() if k in ["topic", "message", "outline", "closing_line"]})
        
    updated_idea = await db.update_idea(id, update_data)
    
    # Create video record
    video_data = {
        "idea_id": id,
        "status": VideoStatus.cho_tao.value
    }
    await db.create_video(video_data)
    
    # Log event
    await db.log_event(
        entity_type="idea",
        entity_id=id,
        level=EventLevel.info.value,
        event_type="approve",
        message="Idea approved"
    )
    
    return updated_idea

@router.post("/{id}/reject")
async def reject_idea(id: str, payload: dict):
    """Reject an idea."""
    reason = payload.get("reason", "")
    idea = await db.get_idea(id)
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")
        
    updated_idea = await db.update_idea(id, {
        "status": IdeaStatus.tu_choi.value,
        "reject_count": idea.get("reject_count", 0) + 1
    })
    
    await db.log_event(
        entity_type="idea",
        entity_id=id,
        level=EventLevel.warning.value,
        event_type="reject",
        message=f"Idea rejected: {reason}"
    )
    return updated_idea
