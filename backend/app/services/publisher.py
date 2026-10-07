"""Persistent publishing dispatcher. Only newly approved, armed posts are eligible."""
import asyncio
import json
import logging
from backend.app.db import get_db_repo,now_utc_iso
from backend.app.services.muse_publish import send_publish_request,confirmed_publish_result
from backend.app.services.publish_identity import extract_result
from backend.app.services.publish_schedule import maintain_calendar,utcnow,iso,parse,LATE_GRACE
from backend.app.services.muse_types import MuseError

logger=logging.getLogger(__name__)
_lock=asyncio.Lock()
_recovery_attempts={}


async def recover_publish_once(db_path=None):
    """Read pending results only. This path cannot submit a publishing prompt."""
    if _lock.locked(): return
    async with _lock:
        args=[db_path] if db_path is not None else []
        async with get_db_repo(*args) as repo:
            cursor=await repo.conn.execute("SELECT * FROM posts WHERE schedule_owner='app' AND status='dang_chua_ro' AND publish_sent_at IS NOT NULL AND publish_payload IS NOT NULL ORDER BY id")
            rows=await cursor.fetchall()
        now=asyncio.get_running_loop().time()
        for row in rows:
            post=dict(row);key=(str(db_path),post['id'])
            count,last=_recovery_attempts.get(key,(0,0))
            if count>=3 or (count and now-last<180): continue
            _recovery_attempts[key]=(count+1,now)
            async def event(kind,message):
                async with get_db_repo(*args) as repo:
                    await repo.log_event(kind,'info',f"Video #{post['video_id']}: {message}",ref_type='post',ref_id=post['id'])
            async def forbid_send():
                raise RuntimeError('Recovery must never submit a prompt')
            try:
                payload=json.loads(post['publish_payload'])
                saved=extract_result(post.get('publish_reply') or '',payload)
                result=confirmed_publish_result(saved,post['publish_reply']) if saved else await send_publish_request(payload,event,forbid_send,recover_only=True)
                async with get_db_repo(*args) as repo:
                    success=result['status']=='da_dang'
                    await repo.conn.execute("UPDATE posts SET status=?,platform_post_url=COALESCE(?,platform_post_url),publish_reply=?,error_type=?,error_message=?,posted_at=COALESCE(?,posted_at),updated_at=? WHERE id=? AND status='dang_chua_ro'",(result['status'],result.get('url'),result.get('reply',''),None if success else 'can_xac_minh_dang',None if success else result['detail'],now_utc_iso() if success else None,now_utc_iso(),post['id']))
                    await repo.log_event('publish.recovered','info',f"Video #{post['video_id']}: {result['detail']}",ref_type='post',ref_id=post['id'])
            except asyncio.CancelledError: raise
            except Exception:
                logger.warning('Could not read pending publishing result for post %s',post['id'])
            return


async def dispatch_publish_once(db_path=None):
    if _lock.locked(): return
    async with _lock:
        args=[db_path] if db_path is not None else []
        async with get_db_repo(*args) as repo:
            await maintain_calendar(repo)
            if await repo.get_setting('pipeline_paused','false')=='true': return
            cursor=await repo.conn.execute("SELECT p.* FROM posts p JOIN videos v ON v.id=p.video_id JOIN profiles f ON f.id=v.profile_id WHERE p.schedule_owner='app' AND (f.schedule_config_json IS NULL OR (json_extract(f.schedule_config_json,'$.publish_mode')='app' AND json_extract(f.schedule_config_json,'$.schedule_enabled')=1)) AND (f.schedule_config_json IS NOT NULL OR COALESCE((SELECT value FROM settings WHERE key='pipeline.publish_mode'),'app')='app') AND NOT EXISTS (SELECT 1 FROM replan_runs r WHERE r.profile_id=f.id AND r.status='running') AND p.status='cho_dang' AND p.publish_requested=1 AND p.publish_sent_at IS NULL AND p.schedule_state='waiting' AND p.scheduled_at<=? AND p.window_end>=? AND f.active=1 AND f.is_paused=0 ORDER BY p.scheduled_at LIMIT 1",(iso(utcnow()),iso(utcnow())))
            row=await cursor.fetchone()
            if not row: return
            post=dict(row)
            from backend.app.services.batch_schedule import config
            cursor=await repo.conn.execute('SELECT profile_id FROM videos WHERE id=?',(post['video_id'],))
            profile_id=(await cursor.fetchone())[0]
            _,cfg=await config(repo,profile_id)
            if cfg.publish_mode!='app' or not cfg.schedule_enabled: return
            claim=await repo.conn.execute("UPDATE posts SET status='dang_dang',schedule_state='sending',updated_at=? WHERE id=? AND status='cho_dang' AND publish_requested=1 AND publish_sent_at IS NULL AND schedule_state='waiting'",(now_utc_iso(),post['id']))
            if claim.rowcount!=1: return
        async def event(kind,message):
            async with get_db_repo(*args) as current:
                await current.log_event(kind,'info',f"Video #{post['video_id']}: {message}",ref_type='post',ref_id=post['id'])
        async def before_send():
            async with get_db_repo(*args) as current:
                if await current.get_setting('pipeline_paused','false')=='true': return False
                _,cfg=await config(current,profile_id)
                if cfg.publish_mode!='app' or not cfg.schedule_enabled: return False
                cursor=await current.conn.execute("SELECT id FROM replan_runs WHERE profile_id=? AND status='running'",(profile_id,))
                if await cursor.fetchone(): return False
                if utcnow()>parse(post['scheduled_at'])+LATE_GRACE or utcnow()>parse(post['window_end']):
                    raise MuseError('publish_paused','Lỡ giờ đăng trong lúc mở Muse; chuyển sang khung tương lai, chưa gửi prompt.')
                cursor=await current.conn.execute("UPDATE posts SET publish_sent_at=?,updated_at=? WHERE id=? AND status='dang_dang' AND publish_sent_at IS NULL AND EXISTS (SELECT 1 FROM videos v JOIN profiles f ON f.id=v.profile_id WHERE v.id=posts.video_id AND f.active=1 AND f.is_paused=0)",(now_utc_iso(),now_utc_iso(),post['id']))
                if cursor.rowcount==1:
                    await current.conn.execute("UPDATE publish_slots SET state='submitted' WHERE slot_key=?",(post['slot_key'],))
                return cursor.rowcount==1
        try:
            payload=json.loads(post['publish_payload'])
            result=await send_publish_request(payload,event,before_send)
            state=result['status']
            if state not in ('da_dang','dang_chua_ro'): raise ValueError('Kết quả xuất bản không hợp lệ.')
            async with get_db_repo(*args) as current:
                await current.conn.execute("UPDATE posts SET status=?,platform_post_url=?,publish_reply=?,error_type=?,error_message=?,posted_at=?,updated_at=? WHERE id=? AND status='dang_dang'",(state,result.get('url'),result.get('reply',''),'can_xac_minh_dang' if state=='dang_chua_ro' else None,result.get('detail') or None,now_utc_iso() if state=='da_dang' else None,now_utc_iso(),post['id']))
                await current.log_event('publish.result','success' if state=='da_dang' else 'warning',f"Video #{post['video_id']}: "+('Đã xác minh bài đăng.' if state=='da_dang' else result.get('detail','Chưa xác minh kết quả đăng.')),ref_type='post',ref_id=post['id'])
        except asyncio.CancelledError: raise
        except Exception as error:
            async with get_db_repo(*args) as current:
                cursor=await current.conn.execute('SELECT publish_sent_at FROM posts WHERE id=?',(post['id'],))
                sent=(await cursor.fetchone())[0]
                state='dang_chua_ro' if sent else 'cho_dang' if getattr(error,'error_type','')=='publish_paused' else 'loi'
                detail='Đã hoặc có thể đã gửi yêu cầu đăng; không tự gửi lại. ' if sent else 'Chưa gửi yêu cầu đăng. '
                # Never log raw Playwright errors that may include credentials in URLs.
                detail+=getattr(error,'detail',type(error).__name__)
                await current.conn.execute("UPDATE posts SET status=?,schedule_state=?,error_type=?,error_message=?,updated_at=? WHERE id=? AND status='dang_dang'",(state,'sending' if sent else 'waiting','publish_chua_ro' if sent else 'publish_loi',detail,now_utc_iso(),post['id']))
                await current.log_event('publish.error','warning' if sent else 'error',f"Video #{post['video_id']}: {detail}",ref_type='post',ref_id=post['id'])


async def publisher_loop():
    async with get_db_repo() as repo:
        # Never resend an interrupted request whose journal indicates possible submission.
        await repo.conn.execute("UPDATE posts SET status=CASE WHEN publish_sent_at IS NULL THEN 'cho_dang' ELSE 'dang_chua_ro' END,schedule_state=CASE WHEN publish_sent_at IS NULL THEN 'waiting' ELSE 'sending' END,error_message='Worker đăng bị gián đoạn; cần kiểm tra nếu yêu cầu đã gửi.',updated_at=? WHERE status='dang_dang'",(now_utc_iso(),))
    while True:
        try:
            await dispatch_publish_once()
            await recover_publish_once()
        except asyncio.CancelledError: raise
        except Exception: logger.exception('Publisher dispatcher failed')
        await asyncio.sleep(5)
