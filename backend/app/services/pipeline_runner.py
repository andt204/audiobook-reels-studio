"""Claim jobs atomically, prepare prompts and run a shared Muse browser batch."""
import asyncio
import json
from pathlib import Path
from backend.app.config import VIDEOS_DIR,TELEGRAM_BOT_TOKEN,TELEGRAM_CHAT_ID
from backend.app.db import get_db_repo,now_utc_iso
from backend.app.services.gemini_client import gemini_client,GeminiUnavailable
from backend.app.services.prompt_builder import PromptBuilder,BOOK_SOURCE_RULE,BOOK_REVIEW_RULE,HOOK_LAYOUT_RULE,SUBTITLE_TIMING_RULE
from backend.app.services.muse_types import MuseJob,MuseConfig,MuseError,MuseResult
from backend.app.services.muse_result import safe_detail
from backend.app.services.notifier import TelegramNotifier

_pipeline_lock=asyncio.Lock()

async def run_pipeline_step(repo,retry_only=False,automatic=False):
    if _pipeline_lock.locked():
        return {'processed':0,'message':'Worker đang xử lý hàng đợi.'}
    async with _pipeline_lock:
        if automatic:
            return await _run_pipeline_step(repo,automatic=True)
        return await _run_pipeline_step(repo,retry_only=True) if retry_only else await _run_pipeline_step(repo)

async def _run_pipeline_step(repo,retry_only=False,automatic=False):
    if automatic and await repo.get_setting('pipeline.auto_mode','false')!='true':
        return {'processed':0,'message':'Auto đang tắt.'}
    if await repo.get_setting('pipeline_paused','false')=='true':
        return {'processed':0,'message':'Pipeline đang tạm dừng.'}
    cursor=await repo.conn.execute('PRAGMA database_list')
    db_path=Path((await cursor.fetchone())[2])
    values=(await repo.get_all_settings())['pipeline']
    cfg=MuseConfig(max_concurrent=values['max_concurrent'],video_timeout_s=values.get('video_timeout_s') or values['video_timeout_min']*60,
        settle_s=values.get('settle_s',10),text_only_grace_s=values.get('text_only_grace_s',180),
        poll_interval_s=values.get('poll_interval_s',2),duration_min_s=values.get('duration_min_s',18),
        duration_max_s=values.get('duration_max_s',45),max_file_mb=values.get('max_file_mb',300),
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
                    cursor=await current.conn.execute('SELECT muse_prompt_attempted_at FROM videos WHERE id=?',(vid,))
                    sent=await cursor.fetchone()
                    if sent and sent[0]:
                        await current.fail_muse_job(vid,MuseError('muse_gui_chua_xac_nhan','Worker đã dừng sau bước gửi; cần kiểm tra Muse trước khi thử lại.'))
                    else:
                        await current.conn.execute("UPDATE videos SET status='cho_tao',started_at=NULL,updated_at=? WHERE id=? AND status='dang_tao'",(now_utc_iso(),vid))
                elif await current.fail_muse_job(vid,result):
                    await notifier.notify_error(result.error_type,f'Video #{vid}: {result.detail}')
    async def before_start(vid):
        async with get_db_repo(db_path) as current:
            video=await current.get_video_with_details(vid)
            profile=await current.get_profile(video['profile_id']) if video else None
            return bool(video and video['status']=='dang_tao' and profile and profile['active'] and not profile['is_paused'] and await current.get_setting('pipeline_paused','false')!='true' and (not automatic or await current.get_setting('pipeline.auto_mode','false')=='true'))
    async def before_send(vid):
        if not await before_start(vid): return False
        async with get_db_repo(db_path) as current:
            async with current.transaction():
                cursor=await current.conn.execute("UPDATE videos SET muse_prompt_attempted_at=?,updated_at=? WHERE id=? AND status='dang_tao' AND muse_prompt_attempted_at IS NULL",(now_utc_iso(),now_utc_iso(),vid))
                return cursor.rowcount==1
    if retry_only:
        cursor=await repo.conn.execute("SELECT * FROM videos WHERE status='cho_tao' AND error_type='gemini_tam_thoi' AND gemini_retry_at<=? ORDER BY gemini_retry_at LIMIT 20",(now_utc_iso(),))
        items=[dict(row) for row in await cursor.fetchall()]
    else:
        cursor=await repo.conn.execute("""SELECT v.* FROM videos v JOIN profiles p ON p.id=v.profile_id
            WHERE v.status='cho_tao' AND p.active=1 AND p.is_paused=0
            AND v.muse_prompt_attempted_at IS NULL
            AND (v.gemini_retry_at IS NULL OR v.gemini_retry_at<=?)
            ORDER BY v.created_at,v.id LIMIT ?""",(now_utc_iso(),cfg.max_concurrent))
        items=[dict(row) for row in await cursor.fetchall()]
    jobs=[]
    for video in items:
        if automatic and await repo.get_setting('pipeline.auto_mode','false')!='true': break
        if retry_only and video.get('error_type')!='gemini_tam_thoi': continue
        if not await repo.claim_muse_job(video['id']): continue
        try:
            prompt=video.get('full_prompt_text')
            if not prompt or 'Tổng thời lượng dự kiến: 38.0 giây.' not in prompt or 'Mọi khoảng ngưng chỉ dừng lời thoại' not in prompt or '[PHỤ ĐỀ KARAOKE THEO TỪ]' not in prompt or '- Quy tắc giọng đọc & Nhịp kể xuyên suốt:' not in prompt:
                idea=await repo.get_idea(video['idea_id'])
                profile=await repo.get_profile(video['profile_id'])
                async def progress(message):
                    await event(video['id'],'gemini.retry','info',message)
                    await repo.conn.execute("UPDATE videos SET error_message=?,updated_at=? WHERE id=? AND status='dang_tao'",(message,now_utc_iso(),video['id']))
                draft=video.get('gemini_draft_json')
                if draft and len(json.loads(draft).get('phan_doan',[]))==5:
                    data=json.loads(draft)
                elif prompt and 'Tổng thời lượng dự kiến: 38.0 giây.' in prompt:
                    scenes=video.get('phan_doan',[])
                    data={'phan_doan':json.loads(scenes) if isinstance(scenes,str) else scenes,
                          'caption':video.get('caption',''),'hashtags':video.get('hashtags',[]),
                          'sach_tham_khao':idea.get('sach_tham_khao','')}
                else:
                    data=await gemini_client.generate_full_prompt(summary=idea,profile=profile,reject_note=video.get('review_note'),on_retry=progress)
                await repo.update_video(video['id'],{'gemini_draft_json':json.dumps(data,ensure_ascii=False)})
                await progress('Đang gọi Gemini review cách dẫn nguồn, nhịp kể và sửa kịch bản nếu cần.')
                data=await gemini_client.review_full_prompt(data,idea,profile,on_retry=progress)
                await event(video['id'],'gemini.reviewed','info','Gemini đã review và trả kịch bản hoàn chỉnh.')
                prompt=PromptBuilder.build_muse_prompt(data,profile)
                hashtags=data.get('hashtags',[])
                if isinstance(hashtags,str): hashtags=[tag for tag in hashtags.split() if tag.startswith('#')]
                await repo.update_video(video['id'],{'full_prompt_text':prompt,'phan_doan':json.dumps(data.get('phan_doan',[])),
                    'caption':data.get('caption',''),'hashtags':json.dumps(hashtags),'gemini_draft_json':None})
            await repo.conn.execute('UPDATE videos SET error_message=NULL,gemini_retry_at=NULL,gemini_retry_count=0 WHERE id=?',(video['id'],))
            label,name=await repo.reserve_muse_identity(video['id'])
            outgoing=prompt+'\n\n'+PromptBuilder.identity_note(label,name)
            if video.get('regen_count',0)>0:
                outgoing+='\n\n'+PromptBuilder.regeneration_note(label,video.get('review_note'))
                await event(video['id'],'muse.regeneration','info','Đã thêm xác nhận dựng mới hoàn toàn và góp ý của người duyệt; không dùng lại bản cũ.')
            await event(video['id'],'muse.identity','info',f'Nhãn lưu Muse: {label} — {name}; nhãn không xuất hiện trong video.')
            jobs.append(MuseJob(video['id'],outgoing,VIDEOS_DIR/f"{video['id']}.mp4"))
        except GeminiUnavailable as error:
            await repo.defer_gemini_job(video['id'],str(error))
        except Exception as error:
            await complete(video['id'],MuseError('khac',safe_detail(type(error).__name__+': '+str(error))))
    if not jobs:
        return {'processed':0,'message':'Không có job đủ điều kiện xử lý.'}
    from backend.app.services.muse_worker import muse_worker
    try:
        outcomes=await muse_worker.run_jobs(jobs,cfg,event,before_start,complete,before_send=before_send)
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


async def retry_gemini_loop():
    """Resume only deferred Gemini jobs; survives restart through persisted deadlines."""
    import logging
    while True:
        try:
            async with get_db_repo() as repo:
                cursor=await repo.conn.execute("SELECT 1 FROM videos WHERE status='cho_tao' AND error_type='gemini_tam_thoi' AND gemini_retry_at<=? LIMIT 1",(now_utc_iso(),))
                if await cursor.fetchone(): await run_pipeline_step(repo,retry_only=True)
        except asyncio.CancelledError: raise
        except Exception:
            logging.getLogger(__name__).exception('Gemini retry loop failed')
        await asyncio.sleep(15)

async def auto_pipeline_tick(repo):
    """Read the current switch on every tick; manual runs share the same lock."""
    if await repo.get_setting('pipeline.auto_mode','false')!='true': return
    if await repo.get_setting('pipeline_paused','false')=='true': return
    cursor=await repo.conn.execute("""SELECT 1 FROM videos v JOIN profiles p ON p.id=v.profile_id
        WHERE v.status='cho_tao' AND p.active=1 AND p.is_paused=0
        AND v.muse_prompt_attempted_at IS NULL
        AND (v.gemini_retry_at IS NULL OR v.gemini_retry_at<=?) LIMIT 1""",(now_utc_iso(),))
    if await cursor.fetchone():
        import logging
        logging.getLogger('uvicorn.error.auto').info('[AUTO VIDEO] Có job đủ điều kiện; bắt đầu xử lý hàng đợi.')
        await run_pipeline_step(repo,automatic=True)

async def auto_pipeline_loop():
    while True:
        try:
            async with get_db_repo() as repo: await auto_pipeline_tick(repo)
        except asyncio.CancelledError: raise
        except Exception:
            import logging
            logging.getLogger('uvicorn.error.auto').exception('[AUTO VIDEO] Lỗi vòng quét.')
        await asyncio.sleep(5)
