from fastapi import APIRouter, Depends, HTTPException

from app.db import db, get_db
from app.models import PostStatus, EventLevel, EventType

router = APIRouter(tags=["posts"])

@router.get("/")
async def list_posts():
    """List all posts."""
    posts = await db.list_posts()
    return posts

@router.post("/{id}/confirm")
async def confirm_post(id: str):
    """Manual confirm post as published."""
    post = await db.get_post(id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
        
    updated_post = await db.update_post(id, {"status": PostStatus.da_dang.value})
    
    await db.log_event(
        entity_type="post",
        entity_id=id,
        level=EventLevel.info.value,
        event_type="confirm",
        message="Post manually confirmed"
    )
    return updated_post

@router.post("/{id}/retry")
async def retry_post(id: str):
    """Retry posting."""
    post = await db.get_post(id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
        
    updated_post = await db.update_post(id, {"status": PostStatus.cho_dang.value})
    
    await db.log_event(
        entity_type="post",
        entity_id=id,
        level=EventLevel.info.value,
        event_type="retry",
        message="Post retried"
    )
    return updated_post
