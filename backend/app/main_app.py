import os
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from backend.app.config import APP_ENV
from backend.app.db import init_db
from backend.app.api.ideas import router as ideas_router
from backend.app.api.videos import router as videos_router
from backend.app.api.posts import router as posts_router
from backend.app.api.status import router as status_router
from backend.app.api.dashboard import router as dashboard_router
from backend.app.api.profiles import router as profiles_router
from backend.app.api.jobs import router as jobs_router
from backend.app.api.settings import router as settings_router
from backend.app.api.media import router as media_router
from backend.app.api.events import router as events_router
from backend.app.api.schedule import router as schedule_router

if APP_ENV == "dev":
    from backend.app.api.dev import router as dev_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logic: Khởi tạo database và bảng
    await init_db()
    from backend.app.services.muse_recovery import recover_muse_jobs
    await recover_muse_jobs()
    from backend.app.services.pipeline_runner import retry_gemini_loop
    retry_task=asyncio.create_task(retry_gemini_loop())
    from backend.app.services.pipeline_runner import auto_pipeline_loop
    auto_task=asyncio.create_task(auto_pipeline_loop())
    from backend.app.services.publisher import publisher_loop
    publish_task=asyncio.create_task(publisher_loop())
    from backend.app.services.batch_schedule import schedule_loop
    schedule_task=asyncio.create_task(schedule_loop())
    try:
        yield
    finally:
        auto_task.cancel()
        try: await auto_task
        except asyncio.CancelledError: pass
        schedule_task.cancel()
        try: await schedule_task
        except asyncio.CancelledError: pass
        publish_task.cancel()
        try: await publish_task
        except asyncio.CancelledError: pass
        retry_task.cancel()
        try: await retry_task
        except asyncio.CancelledError: pass
    # Shutdown logic

app = FastAPI(
    title="Stitch Audiobook Reels Studio API",
    version="3.0.0",
    description="Backend API cho hệ thống tự động hoá sáng tạo và kiểm duyệt Audiobook Reels",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(dashboard_router, prefix="/api/dashboard")
app.include_router(status_router, prefix="/api/status")
app.include_router(profiles_router, prefix="/api/profiles")
app.include_router(ideas_router, prefix="/api/ideas")
app.include_router(videos_router, prefix="/api/videos")
app.include_router(jobs_router, prefix="/api/jobs")
app.include_router(posts_router, prefix="/api/posts")
app.include_router(settings_router, prefix="/api/settings")
app.include_router(media_router, prefix="/api/media")
app.include_router(events_router, prefix="/api/events")
app.include_router(schedule_router,prefix="/api")

if APP_ENV == "dev":
    app.include_router(dev_router, prefix="/api/dev")

@app.get("/api/health", tags=["health"])
async def health_check():
    return {"status": "ok", "version": "3.0.0"}

# Serve frontend build in production if exists
frontend_dist = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist"))
if os.path.exists(frontend_dist):
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_dist, "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        index_file = os.path.join(frontend_dist, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        return {"error": "Frontend build not found"}
