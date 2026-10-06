from fastapi import APIRouter, Depends, HTTPException, status
from typing import Optional
from backend.app.db import Repository, get_repo
from backend.app.exceptions import EntityNotFoundError, InvalidStateTransitionError
from backend.app.schemas.job import JobConfirmRequest
from pydantic import BaseModel
from typing import Literal
from datetime import datetime
from backend.app.services.publish_schedule import edit_schedule

router = APIRouter(tags=["posts"])

class ScheduleRequest(BaseModel):
    action: Literal['cancel','reschedule']
    scheduled_at: Optional[datetime] = None

@router.post('/{id}/schedule')
async def change_schedule(id:int,payload:ScheduleRequest,repo:Repository=Depends(get_repo)):
    try:
        post=await edit_schedule(repo,id,payload.action,payload.scheduled_at.isoformat() if payload.scheduled_at else None)
        return {'success':True,'post':post,'message':'Đã hủy lịch đăng.' if payload.action=='cancel' else 'Đã đổi lịch đăng.'}
    except EntityNotFoundError as error: raise HTTPException(404,str(error))
    except InvalidStateTransitionError as error: raise HTTPException(409,str(error))
    except (ValueError,TypeError) as error: raise HTTPException(400,str(error))

@router.post("/{id}/confirm", status_code=status.HTTP_200_OK)
async def confirm_post(id: int, payload: JobConfirmRequest, repo: Repository = Depends(get_repo)):
    """Xác nhận trạng thái xuất bản bài đăng (posted hoặc retry_publish)."""
    try:
        updated_post = await repo.confirm_post_status(
            post_or_video_id=id,
            result=payload.result,
            platform_post_url=payload.platform_post_url,
        )
        return {
            "success": True,
            "message": "Cập nhật trạng thái bài đăng thành công",
            "post": updated_post,
        }
    except EntityNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except InvalidStateTransitionError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
