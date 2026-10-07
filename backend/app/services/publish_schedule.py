"""Persistent two-slot calendar, independent of rendering and browser lifetime."""
import random
from datetime import datetime,timedelta,timezone
from backend.app.exceptions import EntityNotFoundError,InvalidStateTransitionError

VN=timezone(timedelta(hours=7),'Asia/Ho_Chi_Minh')
UTC=timezone.utc
MIN_LEAD=timedelta(minutes=15)
LATE_GRACE=timedelta(minutes=5)
WINDOWS=((6,45,7,30,'morning'),(20,0,21,15,'evening'))

def utcnow(): return datetime.now(UTC)
def iso(value): return value.astimezone(UTC).isoformat(timespec='seconds')
def parse(value): return datetime.fromisoformat(value.replace('Z','+00:00'))

def windows_after(now,days=370):
    date=now.astimezone(VN).date()
    for offset in range(days):
        day=date+timedelta(days=offset)
        for sh,sm,eh,em,label in WINDOWS:
            start=datetime(day.year,day.month,day.day,sh,sm,tzinfo=VN)
            end=start.replace(hour=eh,minute=em)
            yield f'{day.isoformat()}-{label}',start,end


async def assign_slot(repo,post_id,now=None,requested=None):
    """Caller holds BEGIN IMMEDIATE; uniqueness also enforced by SQLite."""
    now=now or utcnow();cutoff=now+MIN_LEAD
    cursor=await repo.conn.execute('SELECT v.profile_id,f.schedule_config_json FROM posts p JOIN videos v ON v.id=p.video_id JOIN profiles f ON f.id=v.profile_id WHERE p.id=?',(post_id,))
    profile=await cursor.fetchone();configured=bool(profile and profile['schedule_config_json'])
    candidates=windows_after(now)
    commitments=[]
    if configured:
        import json
        from backend.app.services.schedule_models import ScheduleConfig,clock
        cfg=ScheduleConfig.model_validate(json.loads(profile['schedule_config_json']))
        cutoff=now+timedelta(minutes=cfg.min_lead_minutes)
        def configured_windows():
            for offset in range(370):
                day=now.astimezone(VN).date()+timedelta(days=offset)
                for index,w in enumerate(sorted(cfg.windows,key=lambda item:item.start)):
                    sh,sm=divmod(clock(w.start),60);eh,em=divmod(clock(w.end),60)
                    start=datetime(day.year,day.month,day.day,sh,sm,tzinfo=VN);end=start.replace(hour=eh,minute=em)
                    yield f'p{profile["profile_id"]}-{day.isoformat()}-w{index}',start,end
        candidates=configured_windows()
        cursor=await repo.conn.execute("SELECT p.scheduled_at,p.posted_at,p.status FROM posts p JOIN videos v ON v.id=p.video_id WHERE v.profile_id=? AND p.id!=? AND (p.status IN ('da_len_lich','dang_len_lich','dang_chua_ro','dang_huy','huy_chua_ro','da_dang','dang_dang') OR (p.status='cho_dang' AND p.schedule_state!='canceled'))",(profile['profile_id'],post_id))
        commitments=[dict(r) for r in await cursor.fetchall()]
    cursor=await repo.conn.execute("SELECT slot_key FROM publish_slots WHERE state!='canceled'")
    occupied={r[0] for r in await cursor.fetchall()}
    target=parse(requested) if requested else None
    if target and (target.tzinfo is None or target<cutoff):
        raise ValueError('Giờ mới phải có múi giờ và cách hiện tại ít nhất 15 phút.')
    for key,start,end in candidates:
        if end<cutoff or key in occupied: continue
        if configured:
            times=[parse((p['posted_at'] if p['status']=='da_dang' and p['posted_at'] else p['scheduled_at']) or p['posted_at']) for p in commitments if p['scheduled_at'] or p['posted_at']]
            day=start.astimezone(VN).date()
            if sum(t.astimezone(VN).date()==day for t in times)>=len(cfg.windows) or any(start<=t<=end for t in times): continue
        if target and not start<=target<=end: continue
        lower=max(start,cutoff)
        selected=target or lower+timedelta(seconds=random.randint(0,int((end-lower).total_seconds())))
        await repo.conn.execute("INSERT INTO publish_slots(slot_key,post_id,scheduled_at,window_end,state) VALUES (?,?,?,?,?) ON CONFLICT(slot_key) DO UPDATE SET post_id=excluded.post_id,scheduled_at=excluded.scheduled_at,window_end=excluded.window_end,state='reserved' WHERE publish_slots.state='canceled'",
                                (key,post_id,iso(selected),iso(end),'reserved'))
        await repo.conn.execute("UPDATE posts SET scheduled_at=?,slot_key=?,window_end=?,schedule_state='waiting',updated_at=? WHERE id=?",
                                (iso(selected),key,iso(end),iso(now),post_id))
        return iso(selected)
    raise ValueError('Khung giờ đã có bài hoặc thời điểm không nằm trong khung đăng được cấu hình.')


async def maintain_calendar(repo,now=None):
    now=now or utcnow()
    async with repo.transaction():
        cursor=await repo.conn.execute("SELECT id,slot_key,scheduled_at,window_end FROM posts WHERE NOT EXISTS(SELECT 1 FROM videos v JOIN replan_runs r ON r.profile_id=v.profile_id WHERE v.id=posts.video_id AND r.status='running') AND status='cho_dang' AND schedule_owner='app' AND publish_requested=1 AND publish_sent_at IS NULL AND schedule_state!='canceled' ORDER BY id")
        for row in await cursor.fetchall():
            if row['scheduled_at'] and (now>parse(row['scheduled_at'])+LATE_GRACE or now>parse(row['window_end'])):
                await repo.conn.execute("UPDATE publish_slots SET state='missed' WHERE slot_key=?",(row['slot_key'],))
                await repo.conn.execute("UPDATE posts SET scheduled_at=NULL,slot_key=NULL,window_end=NULL,error_message='Lỡ giờ đăng; chuyển sang khung tiếp theo, không đăng bù dồn.' WHERE id=?",(row['id'],))
                await assign_slot(repo,row['id'],now)
                await repo.log_event('publish.missed','warning',f"Bài #{row['id']} lỡ giờ; đã xếp lại vào khung tương lai.",ref_type='post',ref_id=row['id'])
            elif not row['scheduled_at']:
                await assign_slot(repo,row['id'],now)


async def edit_schedule(repo,post_id,action,requested=None,now=None):
    now=now or utcnow()
    async with repo.transaction():
        cursor=await repo.conn.execute('SELECT * FROM posts WHERE id=?',(post_id,))
        row=await cursor.fetchone()
        if not row: raise EntityNotFoundError('Không tìm thấy bài đăng.')
        post=dict(row)
        if post.get('schedule_owner')=='scheduled_muse':
            raise InvalidStateTransitionError('Lịch Muse được quản lý theo đợt; hãy đổi khung giờ trong Cài đặt lịch.')
        if post['status']!='cho_dang' or post['publish_sent_at'] or post['schedule_state']=='canceled':
            raise InvalidStateTransitionError('Bài đã gửi/đang gửi hoặc đã hủy; không thay lịch để tránh đăng trùng.')
        if post['scheduled_at'] and parse(post['scheduled_at'])-now<MIN_LEAD:
            raise InvalidStateTransitionError('Chỉ được hủy/đổi giờ trước giờ đăng ít nhất 15 phút.')
        if action=='cancel':
            await repo.conn.execute("UPDATE posts SET publish_requested=0,schedule_state='canceled',updated_at=? WHERE id=?",(iso(now),post_id))
            await repo.conn.execute("UPDATE publish_slots SET state='canceled' WHERE slot_key=?",(post['slot_key'],))
        else:
            if requested and post['scheduled_at'] and parse(requested)==parse(post['scheduled_at']): return post
            old=post['slot_key']
            # Releasing only an unsent reservation permits moving within the same slot.
            await repo.conn.execute("DELETE FROM publish_slots WHERE slot_key=? AND state='reserved'",(old,))
            await assign_slot(repo,post_id,now,requested)
        await repo.log_event('publish.schedule','info','Đã hủy lịch đăng.' if action=='cancel' else 'Đã đổi lịch đăng.',ref_type='post',ref_id=post_id)
        return await repo.get_post_by_video_id(post['video_id'])
