from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing import Optional
from backend.app.db import Repository, get_repo
from backend.app.exceptions import EntityNotFoundError, InvalidStateTransitionError
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.job import JobResponse, JobDetailResponse

router = APIRouter(tags=["jobs"])

@router.get("", response_model=PaginatedResponse[JobResponse])
@router.get("/", response_model=PaginatedResponse[JobResponse], include_in_schema=False)
async def list_jobs(
    profile_id: Optional[int] = Query(None, description="Lọc theo ID hồ sơ kênh"),
    status: Optional[str] = Query(None, description="Lọc theo trạng thái tác vụ"),
    q: Optional[str] = Query(None, description="Tìm kiếm theo chủ đề hoặc mã tác vụ"),
    page: int = Query(1, ge=1, description="Số trang hiện tại"),
    page_size: int = Query(20, ge=1, le=100, description="Số mục trên mỗi trang"),
    repo: Repository = Depends(get_repo),
):
    items, total = await repo.list_jobs(
        profile_id=profile_id,
        status=status,
        q=q,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse[JobResponse](
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )

@router.get("/{id}", response_model=JobDetailResponse)
async def get_job_detail(id: int, repo: Repository = Depends(get_repo)):
    job = await repo.get_job_detail(id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy tác vụ #{id}",
        )
    return job

@router.post("/{id}/retry", status_code=status.HTTP_200_OK)
async def retry_job(id: int, repo: Repository = Depends(get_repo)):
    """Thử lại tác vụ bị lỗi render hệ thống."""
    try:
        updated_video = await repo.retry_video_render(id)
        return {
            "success": True,
            "message": f"Đã xếp lại video #{id} vào hàng đợi render",
            "video": updated_video,
        }
    except EntityNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except InvalidStateTransitionError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

import asyncio
import logging
from backend.app.db import get_db_repo
from backend.app.services.pipeline_runner import run_pipeline_step

logger = logging.getLogger(__name__)

async def _bg_run_pipeline():
    try:
        async with get_db_repo() as bg_repo:
            result = await run_pipeline_step(bg_repo)
            await bg_repo.log_event("pipeline_result", "info", result["message"])
    except Exception as e:
        logger.error(f"Lỗi worker pipeline ngầm: {e}", exc_info=True)

@router.post("/run-now", status_code=status.HTTP_200_OK)
async def run_now(repo: Repository = Depends(get_repo)):
    """Kích hoạt chạy pipeline ngay lập tức dưới dạng background task."""
    if await repo.get_setting("pipeline_paused", "false") == "true":
        raise HTTPException(status_code=409, detail="Pipeline đang tạm dừng. Nhấn Tiếp tục; với job lỗi, nhấn Thử lại để xếp lại vào hàng đợi.")
    _, waiting = await repo.list_videos(status="cho_tao", page=1, page_size=1)
    if not waiting:
        return {"status": "empty", "message": "Không có job chờ tạo. Với job lỗi, nhấn Thử lại trước khi chạy Run now.", "processed": 0}
    await repo.log_event(
        event_type="pipeline_trigger",
        level="info",
        message="Người dùng kích hoạt chạy pipeline ngay lập tức từ giao diện Hàng đợi",
    )
    asyncio.create_task(_bg_run_pipeline())
    return {
        "status": "triggered",
        "message": "Đã gửi tín hiệu và kích hoạt worker Playwright xử lý video trong hàng đợi.",
        "processed": 0,
    }


@router.delete("")
async def clear_queue(profile_id: Optional[int] = Query(None), repo: Repository = Depends(get_repo)):
    deleted = await repo.delete_queue(profile_id=profile_id)
    return {"deleted": deleted, "message": f"Đã xóa {deleted} job chờ/lỗi. Job đang chạy, video chờ duyệt và bài đăng được giữ lại."}

@router.delete("/{id}")
async def delete_job(id: int, repo: Repository = Depends(get_repo)):
    try:
        deleted=await repo.delete_queue(video_id=id)
        return {"deleted": deleted, "message": f"Đã xóa tác vụ #{id}."}
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except InvalidStateTransitionError as e:
        raise HTTPException(status_code=409, detail=str(e))
