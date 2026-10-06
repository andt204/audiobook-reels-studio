import asyncio
from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing import Optional
from backend.app.db import Repository, get_repo
from backend.app.exceptions import EntityNotFoundError, InvalidStateTransitionError
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.video import (
    VideoResponse,
    VideoApproveRequest,
    VideoRejectRequest,
    CaptionSuggestResponse,
)

router = APIRouter(tags=["videos"])

@router.get("", response_model=PaginatedResponse[VideoResponse])
@router.get("/", response_model=PaginatedResponse[VideoResponse], include_in_schema=False)
async def list_videos(
    profile_id: Optional[int] = Query(None, description="Lọc theo ID hồ sơ kênh"),
    status: Optional[str] = Query("cho_duyet_video", description="Trạng thái video"),
    page: int = Query(1, ge=1, description="Số trang hiện tại"),
    page_size: int = Query(20, ge=1, le=100, description="Số mục trên mỗi trang"),
    repo: Repository = Depends(get_repo),
):
    items, total = await repo.list_videos(
        profile_id=profile_id, status=status, page=page, page_size=page_size
    )
    return PaginatedResponse[VideoResponse](
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )

@router.get("/{id}", response_model=VideoResponse)
async def get_video(id: int, repo: Repository = Depends(get_repo)):
    video = await repo.get_video_with_details(id)
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Không tìm thấy video #{id}")
    return video

@router.post("/{id}/approve", status_code=status.HTTP_200_OK)
async def approve_video(
    id: int, payload: Optional[VideoApproveRequest] = None, repo: Repository = Depends(get_repo)
):
    try:
        caption = payload.caption if payload else None
        hashtags = payload.hashtags if payload else None
        video, post = await repo.atomic_approve_video(id, caption=caption, hashtags=hashtags)
        if post.get('publish_requested'):
            from backend.app.services.publisher import dispatch_publish_once
            cursor=await repo.conn.execute('PRAGMA database_list')
            path=(await cursor.fetchone())[2]
            asyncio.create_task(dispatch_publish_once(path))
        return {
            "success": True,
            "message": "Đã duyệt video và kích hoạt worker đăng qua Muse." if post.get('publish_requested') else "Đã duyệt video. "+(post.get('error_message') or "Đang chờ đăng."),
            "video": video,
            "post_id": post["id"],
        }
    except EntityNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except InvalidStateTransitionError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/{id}/reject", status_code=status.HTTP_200_OK)
async def reject_video(
    id: int, payload: VideoRejectRequest, repo: Repository = Depends(get_repo)
):
    try:
        video, action = await repo.atomic_reject_video(id, review_note=payload.note)
        msg = (
            "Đã gửi yêu cầu render lại video với ghi chú chỉnh sửa"
            if action == "regenerating"
            else "Đã từ chối video (đạt giới hạn số lần làm lại tối đa)"
        )
        return {
            "success": True,
            "message": msg,
            "action": action,
            "video": video,
        }
    except EntityNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except InvalidStateTransitionError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.get("/{id}/caption/suggest", response_model=CaptionSuggestResponse)
async def suggest_caption(id: int, repo: Repository = Depends(get_repo)):
    try:
        res = await repo.suggest_caption(id)
        return res
    except EntityNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
