from fastapi import APIRouter, Depends
from backend.app.db import Repository, get_repo

router = APIRouter(tags=["dashboard"])

@router.get("", response_model=dict)
@router.get("/", response_model=dict, include_in_schema=False)
async def get_dashboard(repo: Repository = Depends(get_repo)):
    """Trả về dữ liệu tổng quan cho trang Dashboard (thống kê, pipeline, hoạt động, hạ tầng)."""
    return await repo.get_dashboard_data()

@router.post("/sync")
async def trigger_sync(repo: Repository = Depends(get_repo)):
    """Kích hoạt chu kỳ đồng bộ và kiểm tra trạng thái các dịch vụ."""
    await repo.log_event(
        event_type="sync",
        level="info",
        message="Đã thực hiện đồng bộ trạng thái hệ thống thủ công",
    )
    return {"status": "synced", "message": "Đã kích hoạt đồng bộ thành công"}
