"""Batch handoff, per-generation receipts, durable replan and read-only recovery."""
import asyncio,json,random,uuid,logging
from datetime import datetime,timedelta
from backend.app.db import get_db_repo
from backend.app.exceptions import EntityNotFoundError,InvalidStateTransitionError
from backend.app.services.schedule_models import ScheduleConfig,LIVE_FIELDS,LOCKED,VN,now,stamp,instant,clock
from backend.app.services.muse_schedule_client import MuseScheduleClient,receipt_items

logger=logging.getLogger('uvicorn.error.schedule')
def terminal(message,*args):
    logger.info('[LỊCH MUSE %s VN] '+message,now().astimezone(VN).strftime('%H:%M:%S'),*args)

async def rows(repo,sql,args=()):
    cursor=await repo.conn.execute(sql,args);return [dict(r) for r in await cursor.fetchall()]
async def row(repo,sql,args=()):
    result=await rows(repo,sql,args);return result[0] if result else None

async def config(repo,pid):
    profile=await repo.get_profile(pid)
    if not profile: raise EntityNotFoundError('Không tìm thấy hồ sơ.')
    if profile.get('schedule_config_json'): data=json.loads(profile['schedule_config_json'])
    else:
        data=ScheduleConfig().snapshot()
        data['publish_mode']=await repo.get_setting('pipeline.publish_mode','app')
        data['page_name']=profile.get('facebook_page_target') or profile['name']
    return profile,ScheduleConfig.model_validate(data)

async def config_view(repo,pid):
    profile,cfg=await config(repo,pid)
    return {'current':cfg.snapshot(),'draft':json.loads(profile['schedule_draft_json']) if profile.get('schedule_draft_json') else None,
            'revision':profile['schedule_revision'],'chat_url':profile.get('schedule_chat_url'),
            'running':await row(repo,"SELECT * FROM replan_runs WHERE profile_id=? AND status='running'",(pid,))}

async def save_config(repo,pid,proposed):
    async with repo.transaction():
        profile,current=await config(repo,pid)
        if await row(repo,"SELECT id FROM replan_runs WHERE profile_id=? AND status='running'",(pid,)):
            raise InvalidStateTransitionError('Đang áp dụng lịch; chờ tiến trình hoàn tất.')
        new=proposed.snapshot();active=current.snapshot()
        for field in LIVE_FIELDS: active[field]=new[field]
        ScheduleConfig.model_validate(active)
        changed=any(active[k]!=new[k] for k in new)
        await repo.conn.execute('UPDATE profiles SET schedule_config_json=?,schedule_draft_json=?,updated_at=? WHERE id=?',
                               (json.dumps(active,ensure_ascii=False),json.dumps(new,ensure_ascii=False) if changed else None,stamp(),pid))
    return await config_view(repo,pid)

async def profile_posts(repo,pid):
    return await rows(repo,'SELECT p.*,v.muse_video_id,v.muse_video_name,v.chat_url,v.profile_id FROM posts p JOIN videos v ON v.id=p.video_id WHERE v.profile_id=? ORDER BY p.approved_at,p.id',(pid,))

def classify(post,cfg,at):
    if post['status']=='da_dang': return 'keep'
    if post['status']=='dang_dang' or (post['publish_sent_at'] and post['schedule_owner']!='scheduled_muse'): return 'lock'
    if post['status']=='loi' and post['schedule_owner']=='scheduled_muse' and post['error_type']=='muse_lich_khong_ho_tro': return 'reassign'
    if post['status'] in ('loi','da_huy'): return 'ignore'
    if post['status'] in LOCKED or (post['publish_sent_at'] and post['schedule_owner']!='scheduled_muse'): return 'lock'
    if post['status']=='da_len_lich':
        if not post['scheduled_at'] or instant(post['scheduled_at'])-at<=timedelta(minutes=cfg.cancel_cutoff_min): return 'lock'
        return 'cancel'
    return 'reassign'

async def preview(repo,pid,proposed=None):
    profile,current=await config(repo,pid)
    desired=proposed or ScheduleConfig.model_validate(json.loads(profile['schedule_draft_json'])) if profile.get('schedule_draft_json') else proposed or current
    items=[{'post_id':p['id'],'video_id':p['video_id'],'video_name':p['muse_video_name'],'status':p['status'],'scheduled_at':p['scheduled_at'],
            'action':classify(p,current,now())} for p in await profile_posts(repo,pid)]
    counts={key:sum(i['action']==key for i in items) for key in ('keep','ignore','lock','cancel','reassign')}
    return {'config':desired.snapshot(),'items':items,'counts':counts,'capacity':desired.handoff_every_days*sum(w.capacity for w in desired.windows),
            'warning':'Xem trước từ DB; kết quả sẽ được đối chiếu lại với Muse trước khi hủy/giao mới.'}

async def begin_replan(repo,pid,disable=False):
    async with repo.transaction():
        profile,current=await config(repo,pid)
        if await row(repo,"SELECT id FROM replan_runs WHERE profile_id=? AND status='running'",(pid,)):
            raise InvalidStateTransitionError('Đã có tiến trình áp dụng lịch đang chạy.')
        target=ScheduleConfig.model_validate(json.loads(profile['schedule_draft_json'])) if profile.get('schedule_draft_json') else current
        if disable: target=target.model_copy(update={'schedule_enabled':False})
        old=await row(repo,"SELECT id FROM schedule_batches WHERE profile_id=? AND status='active' ORDER BY id DESC LIMIT 1",(pid,))
        cursor=await repo.conn.execute("INSERT INTO replan_runs(profile_id,old_batch_id,status,new_config_json,started_at) VALUES (?,?,'running',?,?)",(pid,old['id'] if old else None,json.dumps(target.snapshot(),ensure_ascii=False),stamp()))
        # Prepared commands have never crossed the send boundary: retire them under
        # the same lock as the new run. Sending commands remain uncertain and locked.
        for command in await rows(repo,"SELECT * FROM schedule_commands WHERE profile_id=? AND state='prepared'",(pid,)):
            if command['action']=='schedule':
                await repo.conn.execute("UPDATE posts SET status='da_xep_gio' WHERE status='dang_len_lich' AND id IN (SELECT post_id FROM schedule_command_items WHERE command_id=?)",(command['id'],))
                await repo.conn.execute("UPDATE post_schedule_history SET outcome='never_accepted' WHERE (post_id,generation) IN (SELECT post_id,generation FROM schedule_command_items WHERE command_id=?)",(command['id'],))
            elif command['action']=='cancel':
                await repo.conn.execute("UPDATE posts SET status='da_len_lich' WHERE status='dang_huy' AND id IN (SELECT post_id FROM schedule_command_items WHERE command_id=?)",(command['id'],))
            await repo.conn.execute("UPDATE schedule_commands SET state='failed',finished_at=? WHERE id=?",(stamp(),command['id']))
        await repo.conn.execute("UPDATE schedule_batches SET status='superseding' WHERE profile_id=? AND status IN ('active','planning')",(pid,))
        await repo.log_event('schedule.apply','info','Bắt đầu đối chiếu và áp dụng cấu hình lịch mới.',ref_type='profile',ref_id=pid)
        return cursor.lastrowid

def period(cfg,at):
    today=at.astimezone(VN).date();anchor=cfg.batch_anchor_date
    k=max(0,(today-anchor).days//cfg.handoff_every_days)
    start=anchor+timedelta(days=k*cfg.handoff_every_days)
    # After today's cycle ends, prepare the next period only at its handoff boundary.
    end=start+timedelta(days=cfg.handoff_every_days-1)
    h,m=divmod(clock(cfg.handoff_time),60)
    handoff=datetime(start.year,start.month,start.day,h,m,tzinfo=VN)-timedelta(days=1)
    next_start=start+timedelta(days=cfg.handoff_every_days)
    next_handoff=datetime(next_start.year,next_start.month,next_start.day,h,m,tzinfo=VN)-timedelta(days=1)
    if at>=next_handoff: start=next_start;end=start+timedelta(days=cfg.handoff_every_days-1);handoff=next_handoff
    return start,end,handoff

async def plan_batch(repo,pid,cfg,version,at=None):
    """Caller holds a transaction. Count posted/locked across versions, not just this batch."""
    at=at or now();start,end,handoff=period(cfg,at)
    batch=await row(repo,'SELECT * FROM schedule_batches WHERE profile_id=? AND version=? AND period_start=?',(pid,version,start.isoformat()))
    if batch: return batch
    cursor=await repo.conn.execute("INSERT INTO schedule_batches(profile_id,version,status,period_start,period_end,config_json,created_at) VALUES (?,?,'planning',?,?,?,?)",(pid,version,start.isoformat(),end.isoformat(),json.dumps(cfg.snapshot(),ensure_ascii=False),stamp(at)))
    bid=cursor.lastrowid
    existing=await profile_posts(repo,pid)
    for offset in range(cfg.handoff_every_days):
        day=start+timedelta(days=offset)
        used=[p for p in existing if p['status'] in LOCKED|{'da_len_lich','da_dang','dang_dang'} and (p['scheduled_at'] or p['posted_at']) and instant(p['posted_at'] if p['status']=='da_dang' and p['posted_at'] else p['scheduled_at']).astimezone(VN).date()==day]
        capacity=sum(w.capacity for w in cfg.windows);remaining=max(0,capacity-len(used))
        for w in cfg.windows:
            sh,sm=divmod(clock(w.start),60);eh,em=divmod(clock(w.end),60)
            ws=datetime(day.year,day.month,day.day,sh,sm,tzinfo=VN);we=ws.replace(hour=eh,minute=em)
            in_window=sum(ws<=instant(p['scheduled_at'] or p['posted_at'])<=we for p in used)
            for position in range(w.capacity):
                lower=max(ws,at+timedelta(minutes=cfg.min_lead_minutes))
                if position<in_window or remaining<=0 or lower>we: continue
                seconds=random.randint(0,int((we-lower).total_seconds()//60))
                selected=lower.replace(second=0,microsecond=0)+timedelta(minutes=seconds)
                if selected<lower: selected+=timedelta(minutes=1)
                if selected>we: continue
                await repo.conn.execute("INSERT INTO schedule_slots(profile_id,batch_id,local_date,window_name,window_start,window_end,position,planned_at,status) VALUES (?,?,?,?,?,?,?,?,'open')",(pid,bid,day.isoformat(),w.name,stamp(ws),stamp(we),position,stamp(selected)))
                remaining-=1
    return await row(repo,'SELECT * FROM schedule_batches WHERE id=?',(bid,))

async def assign_batch(repo,pid,batch,cfg,at):
    await repo.conn.execute("UPDATE schedule_slots SET status='retired' WHERE batch_id=? AND status='open' AND planned_at<?",(batch['id'],stamp(at+timedelta(minutes=cfg.min_lead_minutes))))
    slots=await rows(repo,"SELECT * FROM schedule_slots WHERE batch_id=? AND status='open' ORDER BY planned_at,id",(batch['id'],))
    posts=[p for p in await profile_posts(repo,pid) if p['status']=='cho_xep_lich' and p['publish_requested']==1]
    if cfg.partial_batch_policy=='wait' and len(posts)<len(slots): return []
    assigned=[]
    for p,s in zip(posts,slots):
        if await row(repo,"SELECT id FROM post_schedule_history WHERE post_id=? AND outcome IN ('unknown','accepted')",(p['id'],)): continue
        generation=p['generation']
        if await row(repo,'SELECT id FROM post_schedule_history WHERE post_id=? AND generation=?',(p['id'],generation)): generation+=1
        cursor=await repo.conn.execute("UPDATE posts SET status='da_xep_gio',schedule_owner='scheduled_muse',batch_id=?,generation=?,scheduled_at=?,publish_sent_at=NULL,muse_schedule_id=NULL,muse_schedule_url=NULL,schedule_receipt_json=NULL,cancel_attempts=0,updated_at=? WHERE id=? AND status='cho_xep_lich'",(batch['id'],generation,s['planned_at'],stamp(),p['id']))
        if cursor.rowcount!=1: continue
        await repo.conn.execute("UPDATE schedule_slots SET status='assigned',post_id=? WHERE id=? AND status='open'",(p['id'],s['id']))
        await repo.conn.execute("INSERT INTO post_schedule_history(post_id,generation,batch_id,scheduled_at,outcome,created_at) VALUES (?,?,?,?,'never_accepted',?)",(p['id'],generation,batch['id'],s['planned_at'],stamp()))
        assigned.append(p['id'])
    return assigned

def item_payload(post,cfg):
    saved=json.loads(post['publish_payload'])
    return {'post_id':post['id'],'schedule_key':f"v{post['video_id']}:g{post['generation']}",'video_id':saved['video_id'],'video_name':saved['video_name'],
            'chat_url':saved['chat_url'],'message_id':saved.get('message_id'),'video_index':saved.get('video_index',0),'scheduled_at':instant(post['scheduled_at']).astimezone(VN).isoformat(timespec='minutes'),
            'schedule_id':post.get('muse_schedule_id'),'schedule_url':post.get('muse_schedule_url'),'caption':saved['caption'],'hashtags':saved['hashtags'],'ai_label':cfg.ai_label}

async def prepare_command(repo,pid,action,posts,cfg,batch_id=None,run_id=None):
    payload={'request_id':str(uuid.uuid4()),'action':action,'page':cfg.page_name,'timezone':'Asia/Ho_Chi_Minh','batch_id':batch_id,
             'items':[item_payload(p,cfg) for p in posts]}
    cursor=await repo.conn.execute("INSERT INTO schedule_commands(request_id,profile_id,batch_id,run_id,action,state,payload_json,created_at) VALUES (?,?,?,?,?,'prepared',?,?)",(payload['request_id'],pid,batch_id,run_id,action,json.dumps(payload,ensure_ascii=False),stamp()))
    cid=cursor.lastrowid
    for p in posts:
        await repo.conn.execute('INSERT INTO schedule_command_items(command_id,post_id,generation,schedule_key) VALUES (?,?,?,?)',(cid,p['id'],p['generation'],f"v{p['video_id']}:g{p['generation']}"))
        if action=='schedule':
            claim=await repo.conn.execute("UPDATE posts SET status='dang_len_lich' WHERE id=? AND generation=? AND status='da_xep_gio'",(p['id'],p['generation']))
            if claim.rowcount!=1: raise InvalidStateTransitionError('Bài đã đổi trạng thái; không chuẩn bị lệnh giao lịch.')
            await repo.conn.execute("UPDATE post_schedule_history SET outcome='unknown' WHERE post_id=? AND generation=?",(p['id'],p['generation']))
        elif action=='cancel':
            claim=await repo.conn.execute("UPDATE posts SET status='dang_huy' WHERE id=? AND generation=? AND status='da_len_lich'",(p['id'],p['generation']))
            if claim.rowcount!=1: raise InvalidStateTransitionError('Bài đã đổi trạng thái; không chuẩn bị lệnh hủy.')
    return cid

async def set_outcome(repo,p,receipt,action):
    status=receipt.get('status') if receipt else None
    key=(p['id'],p['generation']);at=stamp()
    if status in ('posted','already_posted'):
        await repo.conn.execute("UPDATE posts SET status='da_dang',platform_post_url=?,posted_at=COALESCE(posted_at,?),error_type=NULL,error_message=NULL,updated_at=? WHERE id=? AND generation=?",(receipt['post_url'],at,at,*key))
        outcome='posted';slot='done'
    elif status in ('accepted','scheduled'):
        await repo.conn.execute("UPDATE posts SET status='da_len_lich',muse_schedule_id=?,muse_schedule_url=COALESCE(?,muse_schedule_url),schedule_receipt_json=?,error_type=NULL,error_message=NULL,last_checked_at=?,updated_at=? WHERE id=? AND generation=?",(receipt.get('schedule_id'),receipt.get('schedule_url'),json.dumps(receipt,ensure_ascii=False),at,at,*key))
        outcome='accepted';slot='assigned'
    elif status in ('cancelled','not_found'):
        await repo.conn.execute("UPDATE posts SET status='cho_xep_lich',muse_schedule_id=NULL,muse_schedule_url=NULL,schedule_receipt_json=NULL,publish_sent_at=NULL,scheduled_at=NULL,batch_id=NULL,error_type=NULL,error_message=NULL,updated_at=? WHERE id=? AND generation=?",(at,*key))
        outcome='cancelled' if status=='cancelled' else 'never_accepted';slot='retired'
    elif status in ('rejected','unsupported'):
        await repo.conn.execute("UPDATE posts SET status='loi',error_type='muse_lich_khong_ho_tro',error_message=?,updated_at=? WHERE id=? AND generation=?",(receipt.get('reason') or 'Muse từ chối hoặc không hỗ trợ lên lịch.',at,*key))
        outcome='never_accepted';slot='retired'
    else:
        target='huy_chua_ro' if action=='cancel' or p['status'] in ('dang_huy','huy_chua_ro') else 'dang_chua_ro'
        await repo.conn.execute("UPDATE posts SET status=?,error_type='lich_chua_ro',error_message='Chưa có xác nhận hợp lệ; bài và slot bị khóa, không giao lại.',last_checked_at=?,updated_at=? WHERE id=? AND generation=?",(target,at,at,*key))
        outcome='unknown';slot='locked'
    await repo.conn.execute('UPDATE post_schedule_history SET outcome=?,muse_schedule_id=COALESCE(?,muse_schedule_id) WHERE post_id=? AND generation=?',(outcome,receipt.get('schedule_id') if receipt else None,*key))
    await repo.conn.execute("UPDATE schedule_slots SET status=? WHERE post_id=? AND (status IN ('assigned','locked') OR (status='retired' AND ?='assigned' AND batch_id=?))",(slot,p['id'],slot,p['batch_id']))

async def execute_command(db_path,cid,client=None):
    client=client or MuseScheduleClient()
    async with get_db_repo(db_path) as repo:
        cursor=await repo.conn.execute("UPDATE schedule_commands SET state='sending' WHERE id=? AND state='prepared'",(cid,))
        if cursor.rowcount!=1: return
        cmd=await row(repo,'SELECT * FROM schedule_commands WHERE id=?',(cid,));payload=json.loads(cmd['payload_json'])
        profile=await repo.get_profile(cmd['profile_id'])
    terminal('Lệnh #%s: %s cho %s video; đang mở chat điều phối.',cid,cmd['action'],len(payload['items']))
    async def before_send():
        async with get_db_repo(db_path) as repo:
            async with repo.transaction():
                if await repo.get_setting('pipeline_paused','false')=='true': return False
                current_profile,cfg=await config(repo,cmd['profile_id'])
                running=await row(repo,"SELECT id FROM replan_runs WHERE profile_id=? AND status='running'",(cmd['profile_id'],))
                if cmd['action']=='schedule':
                    if not cfg.schedule_enabled or cfg.publish_mode!='scheduled_muse' or not current_profile['active'] or current_profile['is_paused']: return False
                    if running and cmd['run_id']!=running['id']: return False
                    if any(instant(i['scheduled_at'])<now()+timedelta(minutes=cfg.min_lead_minutes) for i in payload['items']): return False
                    current=await rows(repo,'SELECT p.status,p.generation,i.generation AS intended FROM posts p JOIN schedule_command_items i ON p.id=i.post_id WHERE i.command_id=?',(cid,))
                    if len(current)!=len(payload['items']) or any(p['status']!='dang_len_lich' or p['generation']!=p['intended'] for p in current): return False
                if cmd['action']=='cancel' and any(instant(i['scheduled_at'])-now()<=timedelta(minutes=cfg.cancel_cutoff_min) for i in payload['items']): return False
                cursor=await repo.conn.execute("UPDATE schedule_commands SET sent_at=? WHERE id=? AND state='sending' AND sent_at IS NULL",(stamp(),cid))
                if cursor.rowcount==1 and cmd['action']=='schedule':
                    await repo.conn.execute('UPDATE posts SET publish_sent_at=? WHERE id IN (SELECT post_id FROM schedule_command_items WHERE command_id=?)',(stamp(),cid))
                if cursor.rowcount==1: terminal('Lệnh #%s: đã ghi journal trước khi gửi Enter.',cid)
                return cursor.rowcount==1
    async def on_chat(url):
        async with get_db_repo(db_path) as repo: await repo.conn.execute('UPDATE profiles SET schedule_chat_url=? WHERE id=?',(url,cmd['profile_id']))
    response=None
    try: response=await client.execute(payload,profile.get('schedule_chat_url'),before_send,on_chat)
    except asyncio.CancelledError: raise
    except Exception: response=None
    if not isinstance(response,dict) or not isinstance(response.get('items'),list): response=None
    async with get_db_repo(db_path) as repo:
        async with repo.transaction():
            actual=await row(repo,'SELECT * FROM schedule_commands WHERE id=?',(cid,));sent=bool(actual['sent_at'])
            valid=receipt_items(response,payload) if sent else {}
            posts=await rows(repo,'SELECT p.* FROM posts p JOIN schedule_command_items i ON i.post_id=p.id AND i.generation=p.generation WHERE i.command_id=?',(cid,))
            for p in posts:
                if p['status']=='da_dang': continue
                key=f"v{p['video_id']}:g{p['generation']}"
                if not sent and cmd['action']=='schedule':
                    await repo.conn.execute("UPDATE posts SET status='da_xep_gio' WHERE id=? AND status='dang_len_lich'",(p['id'],))
                    await repo.conn.execute("UPDATE post_schedule_history SET outcome='never_accepted' WHERE post_id=? AND generation=?",(p['id'],p['generation']))
                elif not sent and cmd['action']=='cancel': await repo.conn.execute("UPDATE posts SET status='da_len_lich' WHERE id=? AND status='dang_huy'",(p['id'],))
                elif sent: await set_outcome(repo,p,valid.get(key),cmd['action'])
            # Unexpected items are never assigned locally; warn about possible orphan schedules.
            extra={i.get('schedule_key') for i in (response or {}).get('items',[]) if isinstance(i,dict) and isinstance(i.get('schedule_key'),str)}-{i['schedule_key'] for i in payload['items']}
            if extra or (cmd['action']=='query' and (response or {}).get('complete') is not True):
                await repo.log_event('schedule.query_incomplete','warning','Muse chưa xác nhận danh sách đầy đủ hoặc có lịch không khớp DB; có thể còn lịch mồ côi.',ref_type='profile',ref_id=cmd['profile_id'])
            state='done' if sent and len(valid)==len(payload['items']) else 'unknown' if sent else 'failed'
            await repo.conn.execute('UPDATE schedule_commands SET state=?,reply_json=?,finished_at=? WHERE id=?',(state,json.dumps(response,ensure_ascii=False) if response else None,stamp(),cid))
            await repo.log_event('schedule.receipt','info' if state=='done' else 'warning',f"Đợt {cmd['batch_id'] or '-'}: {len(payload['items'])} bài, {len(valid)} phản hồi hợp lệ, {len(payload['items'])-len(valid)} chưa rõ/chưa gửi.",ref_type='profile',ref_id=cmd['profile_id'])
    terminal('Lệnh #%s kết thúc: %s; %s/%s phản hồi hợp lệ.',cid,state,len(valid),len(payload['items']))
    if cmd['action']!='query' or state!='done':
        await notify(db_path,f"Lịch Muse · {payload['page']} · {cmd['action']}: {len(valid)}/{len(payload['items'])} kết quả hợp lệ. Trạng thái: {state}.")

async def notify(db_path,message):
    from backend.app.config import TELEGRAM_BOT_TOKEN,TELEGRAM_CHAT_ID
    if not TELEGRAM_BOT_TOKEN: return
    from backend.app.services.notifier import TelegramNotifier
    async with get_db_repo(db_path) as repo: chat=await repo.get_setting('telegram_chat_id',TELEGRAM_CHAT_ID)
    await TelegramNotifier(TELEGRAM_BOT_TOKEN,chat).send(message)

async def recover_commands(repo):
    async with repo.transaction():
        commands=await rows(repo,"SELECT * FROM schedule_commands WHERE state='sending'")
        for cmd in commands:
            posts=await rows(repo,'SELECT p.* FROM posts p JOIN schedule_command_items i ON i.post_id=p.id AND i.generation=p.generation WHERE i.command_id=?',(cmd['id'],))
            for p in posts:
                if p['status']=='da_dang': continue
                if cmd['sent_at']: await set_outcome(repo,p,None,cmd['action'])
                elif cmd['action']=='schedule':
                    await repo.conn.execute("UPDATE posts SET status='da_xep_gio' WHERE id=? AND status='dang_len_lich'",(p['id'],))
                    await repo.conn.execute("UPDATE post_schedule_history SET outcome='never_accepted' WHERE post_id=? AND generation=?",(p['id'],p['generation']))
                elif cmd['action']=='cancel': await repo.conn.execute("UPDATE posts SET status='da_len_lich' WHERE id=? AND status='dang_huy'",(p['id'],))
            await repo.conn.execute('UPDATE schedule_commands SET state=? WHERE id=?',('unknown' if cmd['sent_at'] else 'failed',cmd['id']))

async def handoff_profile(db_path,pid,client=None,force=False,run_id=None):
    async with get_db_repo(db_path) as repo:
        async with repo.transaction():
            profile,cfg=await config(repo,pid)
            if not cfg.schedule_enabled or cfg.publish_mode!='scheduled_muse' or not profile['active'] or profile['is_paused']:
                terminal('Hồ sơ #%s: bỏ qua (chế độ=%s, bật lịch=%s, hoạt động=%s, tạm dừng=%s).',pid,cfg.publish_mode,cfg.schedule_enabled,bool(profile['active']),bool(profile['is_paused']))
                return
            running=await row(repo,"SELECT id FROM replan_runs WHERE profile_id=? AND status='running'",(pid,))
            if running and running['id']!=run_id:
                terminal('Hồ sơ #%s: chờ tiến trình áp dụng #%s hoàn tất.',pid,running['id']);return
            if await row(repo,"SELECT id FROM schedule_commands WHERE profile_id=? AND state IN ('prepared','sending')",(pid,)):
                terminal('Hồ sơ #%s: đã có lệnh chuẩn bị/đang gửi; không gửi thêm.',pid);return
            at=now();start,end,handoff=period(cfg,at)
            queued=await row(repo,"SELECT COUNT(*) AS n FROM posts p JOIN videos v ON v.id=p.video_id WHERE v.profile_id=? AND p.status='cho_xep_lich' AND p.publish_requested=1",(pid,))
            if not force and at<handoff:
                terminal('Hồ sơ #%s: %s video hợp lệ chờ lịch; chờ giờ giao %s cho đợt %s–%s.',pid,queued['n'],handoff.astimezone(VN).strftime('%d/%m/%Y %H:%M'),start,end);return
            # An unsent reservation from a previous period must return to FIFO,
            # never get dispatched late or disappear behind the next batch.
            for expired in await rows(repo,"SELECT p.* FROM posts p JOIN videos v ON v.id=p.video_id WHERE v.profile_id=? AND p.status='da_xep_gio' AND p.publish_sent_at IS NULL AND p.scheduled_at<?",(pid,stamp(at+timedelta(minutes=cfg.min_lead_minutes)))):
                await retire_post(repo,expired)
            batch=await plan_batch(repo,pid,cfg,profile['schedule_revision'],at)
            for expired in await rows(repo,"SELECT * FROM posts WHERE batch_id=? AND status='da_xep_gio' AND publish_sent_at IS NULL AND scheduled_at<?",(batch['id'],stamp(at+timedelta(minutes=cfg.min_lead_minutes)))):
                await retire_post(repo,expired)
            await assign_batch(repo,pid,batch,cfg,at)
            posts=await rows(repo,"SELECT * FROM posts WHERE batch_id=? AND status='da_xep_gio' AND schedule_owner='scheduled_muse' ORDER BY scheduled_at,id",(batch['id'],))
            if not posts:
                available=await row(repo,"SELECT COUNT(*) AS n FROM schedule_slots WHERE batch_id=? AND status='open'",(batch['id'],))
                terminal('Hồ sơ #%s, đợt #%s: chưa gửi; %s video chờ, %s khung trống, chính sách=%s.',pid,batch['id'],queued['n'],available['n'],cfg.partial_batch_policy)
                if not batch['last_wait_notice'] or now()-instant(batch['last_wait_notice'])>=timedelta(hours=1):
                    await repo.log_event('schedule.wait','warning' if cfg.partial_batch_policy=='wait' else 'info','Chưa đủ video/slot để giao đợt; chờ video được duyệt.',ref_type='profile',ref_id=pid)
                    await repo.conn.execute('UPDATE schedule_batches SET last_wait_notice=? WHERE id=?',(stamp(),batch['id']))
                return
            cid=await prepare_command(repo,pid,'schedule',posts,cfg,batch['id'],run_id)
            terminal('Hồ sơ #%s, đợt #%s: giao %s video bằng một prompt, lệnh #%s.',pid,batch['id'],len(posts),cid)
    await execute_command(db_path,cid,client)
    async with get_db_repo(db_path) as repo:
        await repo.conn.execute("UPDATE schedule_batches SET status='active' WHERE id=? AND status='planning'",(batch['id'],))

async def query_posts(db_path,pid,posts,client=None,run_id=None):
    if not posts: return
    # An old generation retains its original page/config even after switching
    # the profile to a new destination or disabling its scheduler.
    grouped={}
    for p in posts:
        if p.get('publish_payload') and p.get('scheduled_at') and p['schedule_owner']=='scheduled_muse': grouped.setdefault(p.get('batch_id'),[]).append(p)
    for bid,group in grouped.items():
        async with get_db_repo(db_path) as repo:
            async with repo.transaction():
                _,cfg=await config(repo,pid)
                batch=await row(repo,'SELECT config_json FROM schedule_batches WHERE id=?',(bid,)) if bid else None
                if batch: cfg=ScheduleConfig.model_validate(json.loads(batch['config_json']))
                cid=await prepare_command(repo,pid,'query',group,cfg,run_id=run_id)
        await execute_command(db_path,cid,client)

async def retire_post(repo,p):
    await repo.conn.execute("UPDATE schedule_slots SET status='retired' WHERE post_id=? AND status IN ('assigned','locked')",(p['id'],))
    await repo.conn.execute("UPDATE publish_slots SET state='canceled' WHERE post_id=? AND state='reserved'",(p['id'],))
    await repo.conn.execute("UPDATE posts SET status='cho_xep_lich',scheduled_at=NULL,batch_id=NULL,publish_sent_at=NULL,schedule_owner='scheduled_muse',updated_at=? WHERE id=? AND status!='da_dang'",(stamp(),p['id']))

async def fallback_pending(repo,pid,target):
    if target.publish_mode not in ('app','manual'): return
    # Also called during finalization: approvals may arrive after the config
    # commit while the profile remains frozen in step 6.
    await repo.conn.execute("UPDATE posts SET status='cho_dang',schedule_owner=?,scheduled_at=NULL,slot_key=NULL,window_end=NULL,schedule_state='waiting' WHERE status='cho_xep_lich' AND video_id IN (SELECT id FROM videos WHERE profile_id=?) AND NOT EXISTS (SELECT 1 FROM post_schedule_history h WHERE h.post_id=posts.id AND h.outcome IN ('accepted','unknown'))",(target.publish_mode,pid))
    from backend.app.services.publish_schedule import assign_slot
    for p in await profile_posts(repo,pid):
        if p['status']=='cho_dang' and p['schedule_owner']==target.publish_mode and not p['scheduled_at']:
            if p['publish_payload']:
                saved=json.loads(p['publish_payload']);saved['page']=target.page_name;saved['ai_label']=target.ai_label
                await repo.conn.execute('UPDATE posts SET publish_payload=? WHERE id=?',(json.dumps(saved,ensure_ascii=False),p['id']))
            await assign_slot(repo,p['id'],now=now())

async def advance_replan(db_path,rid,client=None):
    async with get_db_repo(db_path) as repo:
        run=await row(repo,"SELECT * FROM replan_runs WHERE id=? AND status='running'",(rid,))
        if not run: return
        pid=run['profile_id'];_,current=await config(repo,pid);target=ScheduleConfig.model_validate(json.loads(run['new_config_json']))
    if run['step']<=2:
        async with get_db_repo(db_path) as repo:
            await repo.conn.execute('UPDATE replan_runs SET step=2 WHERE id=?',(rid,))
            posts=[p for p in await profile_posts(repo,pid) if p['status'] in LOCKED|{'da_len_lich'} and p['schedule_owner']=='scheduled_muse']
        await query_posts(db_path,pid,posts,client,rid)
        async with get_db_repo(db_path) as repo: await repo.conn.execute('UPDATE replan_runs SET step=3 WHERE id=?',(rid,))
    async with get_db_repo(db_path) as repo:
        run=await row(repo,'SELECT * FROM replan_runs WHERE id=?',(rid,))
    if run['step']<=4:
        # A restarted cancellation is queried, not sent a second time blindly.
        async with get_db_repo(db_path) as repo:
            pending=[p for p in await profile_posts(repo,pid) if p['status'] in ('dang_huy','huy_chua_ro')]
        await query_posts(db_path,pid,pending,client,rid)
        async with get_db_repo(db_path) as repo:
            async with repo.transaction():
                await repo.conn.execute('UPDATE replan_runs SET step=4 WHERE id=?',(rid,))
                for p in await profile_posts(repo,pid):
                    action=classify(p,current,now())
                    if action=='reassign': await retire_post(repo,p)
                    elif action=='lock': await repo.conn.execute("UPDATE schedule_slots SET status='locked' WHERE post_id=? AND status='assigned'",(p['id'],))
        async with get_db_repo(db_path) as repo:
            candidates=[p for p in await profile_posts(repo,pid) if classify(p,current,now())=='cancel' and p['cancel_attempts']<2]
        for p in candidates:
            async with get_db_repo(db_path) as repo:
                async with repo.transaction():
                    fresh=await row(repo,'SELECT * FROM posts WHERE id=?',(p['id'],))
                    if fresh['status']!='da_len_lich' or classify(fresh,current,now())!='cancel': continue
                    old_batch=await row(repo,'SELECT config_json FROM schedule_batches WHERE id=?',(fresh['batch_id'],))
                    cancel_config=ScheduleConfig.model_validate(json.loads(old_batch['config_json'])) if old_batch else current
                    cid=await prepare_command(repo,pid,'cancel',[fresh],cancel_config,run_id=rid)
                    await repo.conn.execute('UPDATE posts SET cancel_attempts=cancel_attempts+1 WHERE id=?',(p['id'],))
            await execute_command(db_path,cid,client)
        async with get_db_repo(db_path) as repo: await repo.conn.execute('UPDATE replan_runs SET step=5 WHERE id=?',(rid,))
    async with get_db_repo(db_path) as repo:
        async with repo.transaction():
            run=await row(repo,'SELECT * FROM replan_runs WHERE id=?',(rid,))
            if run['step']<=5:
                profile,_=await config(repo,pid);version=profile['schedule_revision']+1
                await repo.conn.execute("UPDATE schedule_slots SET status='retired' WHERE profile_id=? AND status='open'",(pid,))
                await repo.conn.execute('UPDATE profiles SET schedule_config_json=?,schedule_draft_json=NULL,schedule_revision=?,schedule_enabled=?,facebook_page_target=?,updated_at=? WHERE id=?',(run['new_config_json'],version,int(target.schedule_enabled),target.page_name,stamp(),pid))
                batch=await plan_batch(repo,pid,target,version) if target.schedule_enabled and target.publish_mode=='scheduled_muse' else None
                await repo.conn.execute('UPDATE replan_runs SET new_batch_id=?,step=6 WHERE id=?',(batch['id'] if batch else None,rid))
                await fallback_pending(repo,pid,target)
    async with get_db_repo(db_path) as repo:
        prepared=await rows(repo,"SELECT id FROM schedule_commands WHERE profile_id=? AND run_id=? AND state='prepared' ORDER BY id",(pid,rid))
    for command in prepared: await execute_command(db_path,command['id'],client)
    await handoff_profile(db_path,pid,client,force=True,run_id=rid)
    async with get_db_repo(db_path) as repo:
        async with repo.transaction():
            run=await row(repo,'SELECT * FROM replan_runs WHERE id=?',(rid,))
            await fallback_pending(repo,pid,target)
            posts=await profile_posts(repo,pid)
            locked=[p for p in posts if classify(p,current,now())=='lock']
            cancelled=await row(repo,"SELECT COUNT(*) AS n FROM schedule_commands WHERE run_id=? AND action='cancel' AND state='done'",(rid,))
            summary={'posted':sum(p['status']=='da_dang' for p in posts),'cancelled':cancelled['n'],'locked':len(locked),'scheduled':sum(p['status']=='da_len_lich' for p in posts),'waiting':sum(p['status']=='cho_xep_lich' for p in posts),'errors':sum(p['status']=='loi' for p in posts)}
            await repo.conn.execute("UPDATE schedule_batches SET status='superseded',superseded_at=?,superseded_by=(SELECT new_batch_id FROM replan_runs WHERE id=?) WHERE profile_id=? AND status='superseding'",(stamp(),rid,pid))
            await repo.conn.execute('UPDATE replan_runs SET status=?,step=7,summary_json=?,finished_at=? WHERE id=?',('needs_attention' if locked or summary['errors'] else 'done',json.dumps(summary),stamp(),rid))
            await repo.log_event('schedule.replan_result','warning' if locked else 'success',f'Áp dụng lịch: {summary}',ref_type='profile',ref_id=pid)

async def resolve_post(repo,post_id,resolution,url=None,generation=None,schedule_id=None):
    async with repo.transaction():
        p=await row(repo,'SELECT * FROM posts WHERE id=?',(post_id,))
        if not p: raise EntityNotFoundError('Không tìm thấy bài.')
        if generation is not None and generation!=p['generation']: raise InvalidStateTransitionError('Thế hệ lịch đã đổi; tải lại trước khi xác nhận.')
        if p['status'] in ('dang_len_lich','dang_huy'): raise InvalidStateTransitionError('Đang có lệnh Muse chạy; chờ kết quả trước khi đối chiếu thủ công.')
        if await row(repo,"SELECT id FROM schedule_commands WHERE state='sending' AND id IN (SELECT command_id FROM schedule_command_items WHERE post_id=?)",(post_id,)): raise InvalidStateTransitionError('Đang đối chiếu trên Muse; chờ lệnh hoàn tất.')
        if p['schedule_owner']!='scheduled_muse' or p['status'] not in LOCKED|{'da_len_lich'}: raise InvalidStateTransitionError('Bài không ở trạng thái cần đối chiếu lịch Muse.')
        receipt={'status':{'cancelled':'cancelled','posted':'posted','still_scheduled':'scheduled'}[resolution]}
        if resolution=='posted':
            from urllib.parse import urlsplit
            if not url or urlsplit(url).hostname not in ('facebook.com','www.facebook.com','m.facebook.com'): raise ValueError('Cần URL Facebook của bài đã đăng.')
            receipt['post_url']=url
        if resolution=='still_scheduled':
            if not schedule_id and not p['muse_schedule_id'] and not p.get('muse_schedule_url'): raise ValueError('Thiếu xác nhận lịch; cần đối chiếu trên Muse trước.')
            receipt['schedule_url']=p.get('muse_schedule_url')
            receipt['reason']='Người dùng xác nhận lịch vẫn tồn tại trên Meta Business Suite.'
            receipt['schedule_id']=schedule_id or p['muse_schedule_id']
        await set_outcome(repo,p,receipt,'query')
        await repo.log_event('schedule.manual_resolve','info',f'Người dùng xác nhận: {resolution}',ref_type='post',ref_id=p['id'])
        return await row(repo,'SELECT * FROM posts WHERE id=?',(post_id,))

async def schedule_tick(db_path,client=None):
    terminal('Bắt đầu quét lịch.')
    async with get_db_repo(db_path) as repo:
        if await repo.get_setting('pipeline_paused','false')=='true':
            terminal('Pipeline đang tạm dừng; chưa giao lịch.');return
        runs=await rows(repo,"SELECT id FROM replan_runs WHERE status='running' ORDER BY id")
    for run in runs: await advance_replan(db_path,run['id'],client)
    async with get_db_repo(db_path) as repo:
        prepared=await rows(repo,"SELECT id FROM schedule_commands WHERE state='prepared' ORDER BY id")
    for cmd in prepared: await execute_command(db_path,cmd['id'],client)
    async with get_db_repo(db_path) as repo: profiles=await repo.list_profiles()
    for p in profiles:
        await handoff_profile(db_path,p['id'],client)
        async with get_db_repo(db_path) as repo:
            _,cfg=await config(repo,p['id'])
            pending=[item for item in await profile_posts(repo,p['id']) if item['schedule_owner']=='scheduled_muse' and item['status'] in LOCKED|{'da_len_lich'} and item.get('scheduled_at') and now()>=instant(item['scheduled_at'])+timedelta(minutes=cfg.verify_after_min) and (not item['last_checked_at'] or now()-instant(item['last_checked_at'])>=timedelta(minutes=cfg.verify_after_min))]
        await query_posts(db_path,p['id'],pending,client)
        async with get_db_repo(db_path) as repo:
            for late in await profile_posts(repo,p['id']):
                if late['schedule_owner']=='scheduled_muse' and late['status'] in LOCKED|{'da_len_lich'} and late['scheduled_at'] and now()>=instant(late['scheduled_at'])+timedelta(minutes=cfg.late_tolerance_min) and late['error_type']!='lich_tre':
                    await repo.conn.execute("UPDATE posts SET error_type='lich_tre',error_message='Quá ngưỡng trễ mà chưa có xác nhận đã đăng; giữ khóa, không đăng bù.',updated_at=? WHERE id=?",(stamp(),late['id']))
                    await repo.log_event('schedule.late','warning',f"Bài #{late['id']} quá ngưỡng trễ; cần đối chiếu.",ref_type='post',ref_id=late['id'])
    terminal('Quét xong: %s hồ sơ; chờ 15 giây đến vòng tiếp theo.',len(profiles))

async def schedule_loop():
    from backend.app.config import DB_PATH
    async with get_db_repo(DB_PATH) as repo: await recover_commands(repo)
    terminal('Worker lịch đã khởi động; nghỉ 15 giây giữa các vòng quét.')
    while True:
        try: await schedule_tick(DB_PATH)
        except asyncio.CancelledError: raise
        except Exception:
            logger.exception('Batch scheduler error')
        await asyncio.sleep(15)
