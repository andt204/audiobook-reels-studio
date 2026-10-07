import json
from datetime import timedelta
from backend.app.services.schedule_models import VN,now
from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from backend.app.db import Repository, get_repo
from backend.app.exceptions import EntityNotFoundError, InvalidStateTransitionError
from backend.app.services.schedule_models import ScheduleConfig
from backend.app.services import batch_schedule as service

router = APIRouter(tags=['schedule'])

async def invoke(call):
    try: return await call
    except EntityNotFoundError as error: raise HTTPException(404, str(error))
    except InvalidStateTransitionError as error: raise HTTPException(409, str(error))
    except (ValueError, TypeError) as error: raise HTTPException(400, str(error))

@router.get('/profiles/{id}/schedule-config')
async def configuration(id:int, repo:Repository=Depends(get_repo)):
    return await invoke(service.config_view(repo,id))

@router.put('/profiles/{id}/schedule-config')
async def save(id:int, payload:ScheduleConfig, repo:Repository=Depends(get_repo)):
    return await invoke(service.save_config(repo,id,payload))

@router.post('/profiles/{id}/schedule/preview')
async def preview(id:int, repo:Repository=Depends(get_repo)):
    return await invoke(service.preview(repo,id))

class ApplyRequest(BaseModel):
    confirm: bool = False

@router.post('/profiles/{id}/schedule/apply',status_code=202)
async def apply(id:int,payload:ApplyRequest,repo:Repository=Depends(get_repo)):
    if not payload.confirm: raise HTTPException(400,'Cần xác nhận bản xem trước trước khi áp dụng.')
    return {'run_id':await invoke(service.begin_replan(repo,id))}

@router.post('/profiles/{id}/schedule/cancel-all',status_code=202)
async def cancel(id:int,payload:ApplyRequest,repo:Repository=Depends(get_repo)):
    if not payload.confirm: raise HTTPException(400,'Cần xác nhận hủy lịch.')
    return {'run_id':await invoke(service.begin_replan(repo,id,disable=True))}

@router.get('/schedule/runs/{id}')
async def run(id:int,repo:Repository=Depends(get_repo)):
    result=await service.row(repo,'SELECT * FROM replan_runs WHERE id=?',(id,))
    if not result: raise HTTPException(404,'Không tìm thấy tiến trình.')
    if result['summary_json']: result['summary']=json.loads(result['summary_json'])
    return result

@router.get('/schedule')
async def calendar(profile_id:Optional[int]=None,days:int=30,repo:Repository=Depends(get_repo)):
    if not 1<=days<=90: raise HTTPException(400,'Số ngày phải từ 1 đến 90.')
    today=now().astimezone(VN).date()
    end=(today+timedelta(days=days)).isoformat();start=(today-timedelta(days=7)).isoformat()
    where=' WHERE b.period_start<=? AND b.period_end>=?'+(' AND b.profile_id=?' if profile_id else '')
    args=(end,start,profile_id) if profile_id else (end,start)
    batches=await service.rows(repo,'SELECT b.*,f.name AS profile_name FROM schedule_batches b JOIN profiles f ON f.id=b.profile_id'+where+' ORDER BY b.id DESC LIMIT 30',args)
    for batch in batches:
        batch['slots']=await service.rows(repo,'SELECT s.*,p.status AS post_status,p.video_id,p.generation,p.error_message,p.muse_schedule_id,p.muse_schedule_url,v.muse_video_name FROM schedule_slots s LEFT JOIN posts p ON p.id=s.post_id LEFT JOIN videos v ON v.id=p.video_id WHERE s.batch_id=? ORDER BY s.planned_at',(batch['id'],))
    waiting=await service.rows(repo,"SELECT p.*,v.muse_video_name,v.profile_id FROM posts p JOIN videos v ON v.id=p.video_id WHERE p.schedule_owner='scheduled_muse' AND p.status NOT IN ('da_dang','da_huy')"+(' AND v.profile_id=?' if profile_id else '')+' ORDER BY p.approved_at,p.id',(profile_id,) if profile_id else ())
    alerts=await service.rows(repo,"SELECT created_at,message FROM events WHERE event_type LIKE 'schedule.%' AND level IN ('warning','error')"+(' AND ref_type=\'profile\' AND ref_id=?' if profile_id else '')+' ORDER BY id DESC LIMIT 15',(profile_id,) if profile_id else ())
    return {'batches':batches,'waiting':waiting,'alerts':alerts}

class ResolveRequest(BaseModel):
    resolution: Literal['cancelled','posted','still_scheduled']
    post_url: Optional[str] = None
    generation: Optional[int] = None
    schedule_id: Optional[str] = None

@router.post('/posts/{id}/resolve')
async def resolve(id:int,payload:ResolveRequest,repo:Repository=Depends(get_repo)):
    return await invoke(service.resolve_post(repo,id,payload.resolution,payload.post_url,payload.generation,payload.schedule_id))
