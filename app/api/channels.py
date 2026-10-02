from fastapi import APIRouter, Depends, HTTPException

from app.db import db, get_db

router = APIRouter(tags=["channels"])

@router.get("/")
async def list_channels():
    """List all channels."""
    return await db.list_channels()

@router.get("/{id}")
async def get_channel(id: str):
    """Get single channel."""
    channel = await db.get_channel(id)
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")
    return channel

@router.post("/")
async def create_channel(payload: dict):
    """Create a new channel."""
    channel = await db.create_channel(payload)
    return channel

@router.put("/{id}")
async def update_channel(id: str, payload: dict):
    """Update a channel."""
    channel = await db.update_channel(id, payload)
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")
    return channel

@router.delete("/{id}")
async def delete_channel(id: str):
    """Delete a channel."""
    success = await db.delete_channel(id)
    if not success:
        raise HTTPException(status_code=404, detail="Channel not found")
    return {"status": "success"}
