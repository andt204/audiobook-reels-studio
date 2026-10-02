from fastapi import APIRouter, Depends, Query
from typing import Optional
from backend.app.db import Repository, get_repo

router = APIRouter(tags=["status"])

@router.get("", response_model=dict)
@router.get("/", response_model=dict, include_in_schema=False)
async def get_status(
    profile_id: Optional[int] = Query(None, description="Lọc theo ID hồ sơ kênh"),
    repo: Repository = Depends(get_repo),
):
    """Trả về trạng thái tóm tắt siêu nhẹ cho thanh TopBar và Sidebar (polling 10s)."""
    return await repo.get_status_overview(profile_id=profile_id)

@router.post("/pause")
async def pause_pipeline(repo: Repository = Depends(get_repo)):
    """Tạm dừng toàn bộ pipeline xử lý tự động."""
    await repo.set_setting("pipeline_paused", "true")
    await repo.log_event("pipeline", "warning", "Người dùng đã tạm dừng pipeline hệ thống")
    return {"pipeline_paused": True, "message": "Đã tạm dừng toàn bộ pipeline"}

@router.post("/resume")
async def resume_pipeline(repo: Repository = Depends(get_repo)):
    """Tiếp tục pipeline xử lý tự động."""
    await repo.set_setting("pipeline_paused", "false")
    await repo.log_event("pipeline", "info", "Người dùng đã tiếp tục pipeline hệ thống")
    return {"pipeline_paused": False, "message": "Đã tiếp tục pipeline"}
