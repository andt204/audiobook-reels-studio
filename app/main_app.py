from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os

from app.db import get_db, db
from app.api.ideas import router as ideas_router
from app.api.videos import router as videos_router
from app.api.posts import router as posts_router
from app.api.channels import router as channels_router
from app.api.status import router as status_router
from app.api.ws import router as ws_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.init_db()
    yield

app = FastAPI(title="Stitch Audiobook Reels Studio API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost", "http://localhost:8000", "http://127.0.0.1", "http://127.0.0.1:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure directories exist so mounting doesn't fail
os.makedirs("app/web/static", exist_ok=True)
os.makedirs("app/web/templates", exist_ok=True)

app.mount("/static", StaticFiles(directory="app/web/static"), name="static")

app.include_router(ideas_router, prefix="/api/ideas")
app.include_router(videos_router, prefix="/api/videos")
app.include_router(posts_router, prefix="/api/posts")
app.include_router(channels_router, prefix="/api/channels")
app.include_router(status_router, prefix="/api/status")
app.include_router(ws_router)

@app.get("/api/health", tags=["health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}
