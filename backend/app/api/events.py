from fastapi import APIRouter, Depends, Query, status
from typing import List, Dict, Any
from backend.app.db import Repository, get_repo

router = APIRouter(tags=["events"])

@router.get("", response_model=List[Dict[str, Any]])
@router.get("/", response_model=List[Dict[str, Any]], include_in_schema=False)
async def list_events(
    limit: int = Query(20, ge=1, le=100, description="Số lượng sự kiện"),
    unread_only: bool = Query(False, description="Chỉ lấy sự kiện chưa đọc"),
    repo: Repository = Depends(get_repo),
):
    """Lấy danh sách nhật ký sự kiện và thông báo hệ thống."""
    return await repo.list_recent_events(limit=limit, unread_only=unread_only)

@router.get("/unread", response_model=Dict[str, int])
async def get_unread_count(repo: Repository = Depends(get_repo)):
    """Đếm số thông báo chưa đọc."""
    count = await repo.count_unread_events()
    return {"unread": count}

@router.post("/read-all", status_code=status.HTTP_200_OK)
async def mark_all_read(repo: Repository = Depends(get_repo)):
    """Đánh dấu tất cả thông báo là đã đọc."""
    marked = await repo.mark_events_read()
    return {"success": True, "marked_count": marked}
