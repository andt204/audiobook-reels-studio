"""Claim jobs atomically, prepare prompts and run a shared Muse browser batch."""
import asyncio
import json
from pathlib import Path
from backend.app.config import VIDEOS_DIR,TELEGRAM_BOT_TOKEN,TELEGRAM_CHAT_ID
from backend.app.db import get_db_repo,now_utc_iso
from backend.app.services.gemini_client import gemini_client
from backend.app.services.prompt_builder import PromptBuilder,BOOK_SOURCE_RULE
from backend.app.services.muse_types import MuseJob,MuseConfig,MuseError,MuseResult
from backend.app.services.muse_result import safe_detail
from backend.app.services.notifier import TelegramNotifier

_pipeline_lock=asyncio.Lock()

async def run_pipeline_step(repo):
    if _pipeline_lock.locked():
        return {'processed':0,'message':'Worker đang xử lý hàng đợi.'}
    async with _pipeline_lock:
        return await _run_pipeline_step(repo)

async def _run_pipeline_step(repo):
    if await repo.get_setting('pipeline_paused','false')=='true':
        return {'processed':0,'message':'Pipeline đang tạm dừng.'}
    cursor=await repo.conn.execute('PRAGMA database_list')
    db_path=Path((await cursor.fetchone())[2])
    values=(await repo.get_all_settings())['pipeline']
    cfg=MuseConfig(max_concurrent=values['max_concurrent'],video_timeout_s=values.get('video_timeout_s') or values['video_timeout_min']*60,
        settle_s=values.get('settle_s',10),text_only_grace_s=values.get('text_only_grace_s',180),
        poll_interval_s=values.get('poll_interval_s',2),duration_min_s=values.get('duration_min_s',18),
        duration_max_s=values.get('duration_max_s',26),max_file_mb=values.get('max_file_mb',300),
        download_retries=values.get('download_retries',2),action_delay_min=values['action_delay_min'],
        action_delay_max=values['action_delay_max'])
    notifier=TelegramNotifier(TELEGRAM_BOT_TOKEN,await repo.get_setting('telegram_chat_id',TELEGRAM_CHAT_ID) or TELEGRAM_CHAT_ID)
    async def event(vid,event_type,level,message):
        async with get_db_repo(db_path) as current:
            await current.log_event(event_type=event_type,level=level,message=message,ref_type='video',ref_id=vid)
    async def complete(vid,result):
        async with get_db_repo(db_path) as current:
            if isinstance(result,MuseResult):
                changed=await current.complete_muse_job(vid,result)
                if changed: await notifier.send(f'Có video #{vid} chờ duyệt.')
            elif isinstance(result,MuseError):
                if result.error_type in ('pipeline_paused','worker_stopped'):
                    await current.conn.execute("UPDATE videos SET status='cho_tao',started_at=NULL,updated_at=? WHERE id=? AND status='dang_tao'",(now_utc_iso(),vid))
                elif await current.fail_muse_job(vid,result):
                    await notifier.notify_error(result.error_type,f'Video #{vid}: {result.detail}')
    async def before_start(vid):
        async with get_db_repo(db_path) as current:
            video=await current.get_video_with_details(vid)
            profile=await current.get_profile(video['profile_id']) if video else None
            return bool(video and video['status']=='dang_tao' and profile and profile['active'] and not profile['is_paused'] and await current.get_setting('pipeline_paused','false')!='true')
    items,_=await repo.list_videos(status='cho_tao',page=1,page_size=20)
    jobs=[]
    for video in items:
        if not await repo.claim_muse_job(video['id']): continue
        try:
            prompt=video.get('full_prompt_text')
            if not prompt or not prompt.startswith('[Global Style & Audio-Visual Flow]') or BOOK_SOURCE_RULE not in prompt:
                idea=await repo.get_idea(video['idea_id'])
                profile=await repo.get_profile(video['profile_id'])
                data=await gemini_client.generate_full_prompt(summary=idea,profile=profile,reject_note=video.get('review_note'))
                prompt=PromptBuilder.build_muse_prompt(data,profile)
                hashtags=data.get('hashtags',[])
                if isinstance(hashtags,str): hashtags=[tag for tag in hashtags.split() if tag.startswith('#')]
                await repo.update_video(video['id'],{'full_prompt_text':prompt,'phan_doan':json.dumps(data.get('phan_doan',[])),
                    'caption':data.get('caption',''),'hashtags':json.dumps(hashtags)})
            jobs.append(MuseJob(video['id'],prompt,VIDEOS_DIR/f"{video['id']}.mp4"))
        except Exception as error:
            await complete(video['id'],MuseError('khac',safe_detail(type(error).__name__+': '+str(error))))
    if not jobs:
        return {'processed':0,'message':'Không có job đủ điều kiện xử lý.'}
    from backend.app.services.muse_worker import muse_worker
    try:
        outcomes=await muse_worker.run_jobs(jobs,cfg,event,before_start,complete)
        for job,result in zip(jobs,outcomes):
            if isinstance(result,asyncio.CancelledError):
                await complete(job.video_id,MuseError('worker_stopped','Worker đã dừng.'))
            elif isinstance(result,MuseError):
                await complete(job.video_id,result)
            elif isinstance(result,BaseException):
                await complete(job.video_id,MuseError('khac',safe_detail(str(result))))
        return {'processed':sum(isinstance(result,MuseResult) for result in outcomes),'message':'Đã xử lý batch Muse.'}
    except Exception as error:
        for job in jobs:
            await complete(job.video_id,error if isinstance(error,MuseError) else MuseError('khac',safe_detail(type(error).__name__+': '+str(error))))
        return {'processed':0,'message':'Worker gặp lỗi khởi tạo.'}
