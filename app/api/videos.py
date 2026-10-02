from fastapi import APIRouter, Depends, HTTPException
from typing import Optional

from app.db import db, get_db
from app.models import VideoStatus, PostStatus, EventLevel, EventType

router = APIRouter(tags=["videos"])

@router.get("/")
async def list_videos(status: Optional[str] = None):
    """List videos, optionally filtered by status."""
    videos = await db.list_videos(status=status)
    return videos

@router.get("/{id}")
async def get_video(id: str):
    """Get single video with related idea info."""
    video = await db.get_video(id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    idea = await db.get_idea(video.get("idea_id"))
    return {"video": video, "idea": idea}

@router.post("/{id}/approve")
async def approve_video(id: str, payload: dict = None):
    """Approve a video."""
    video = await db.get_video(id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
        
    update_data = {"status": VideoStatus.da_duyet.value}
    if payload and "caption" in payload:
        update_data["caption"] = payload["caption"]
        
    updated_video = await db.update_video(id, update_data)
    
    # Create post record
    post_data = {
        "video_id": id,
        "status": PostStatus.cho_dang.value
    }
    await db.create_post(post_data)
    
    await db.log_event(
        entity_type="video",
        entity_id=id,
        level=EventLevel.info.value,
        event_type="approve",
        message="Video approved"
    )
    return updated_video

@router.post("/{id}/reject")
async def reject_video(id: str, payload: dict):
    """Reject a video."""
    note = payload.get("note", "")
    video = await db.get_video(id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
        
    regen_count = video.get("regen_count", 0)
    max_regen = 3
    
    new_status = VideoStatus.cho_tao.value if regen_count < max_regen else VideoStatus.tu_choi_video.value
    
    updated_video = await db.update_video(id, {
        "status": new_status,
        "regen_count": regen_count + 1
    })
    
    await db.log_event(
        entity_type="video",
        entity_id=id,
        level=EventLevel.warning.value,
        event_type="reject",
        message=f"Video rejected: {note}"
    )
    return updated_video
