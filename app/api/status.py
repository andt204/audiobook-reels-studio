from fastapi import APIRouter, Depends

from app.db import db, get_db

router = APIRouter(tags=["status"])

# Global flag for pausing pipeline
pipeline_paused = False

@router.get("/")
async def get_status():
    """Return status overview."""
    ideas = await db.list_ideas()
    videos = await db.list_videos()
    posts = await db.list_posts()
    
    # A simple count logic - assuming db returns dicts
    overview = {
        "ideas": len(ideas),
        "videos": len(videos),
        "posts": len(posts),
        "pipeline_paused": pipeline_paused
    }
    return overview

@router.post("/pipeline/pause")
async def pause_pipeline():
    """Set global flag to pause scheduler."""
    global pipeline_paused
    pipeline_paused = True
    return {"status": "paused"}

@router.post("/pipeline/resume")
async def resume_pipeline():
    """Set global flag to resume scheduler."""
    global pipeline_paused
    pipeline_paused = False
    return {"status": "resumed"}
