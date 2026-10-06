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
    cursor=await repo.conn.execute("SELECT slot_key FROM publish_slots WHERE state!='canceled'")
    occupied={r[0] for r in await cursor.fetchall()}
    target=parse(requested) if requested else None
    if target and (target.tzinfo is None or target<cutoff):
        raise ValueError('Giờ mới phải có múi giờ và cách hiện tại ít nhất 15 phút.')
    for key,start,end in windows_after(now):
        if end<cutoff or key in occupied: continue
        if target and not start<=target<=end: continue
        lower=max(start,cutoff)
        selected=target or lower+timedelta(seconds=random.randint(0,int((end-lower).total_seconds())))
        await repo.conn.execute("INSERT INTO publish_slots(slot_key,post_id,scheduled_at,window_end,state) VALUES (?,?,?,?,?) ON CONFLICT(slot_key) DO UPDATE SET post_id=excluded.post_id,scheduled_at=excluded.scheduled_at,window_end=excluded.window_end,state='reserved' WHERE publish_slots.state='canceled'",
                                (key,post_id,iso(selected),iso(end),'reserved'))
        await repo.conn.execute("UPDATE posts SET scheduled_at=?,slot_key=?,window_end=?,schedule_state='waiting',updated_at=? WHERE id=?",
                                (iso(selected),key,iso(end),iso(now),post_id))
        return iso(selected)
    raise ValueError('Khung giờ đã có bài hoặc thời điểm không nằm trong 06:45–07:30 / 20:00–21:15 giờ Việt Nam.')


async def maintain_calendar(repo,now=None):
    now=now or utcnow()
    async with repo.transaction():
        cursor=await repo.conn.execute("SELECT id,slot_key,scheduled_at,window_end FROM posts WHERE status='cho_dang' AND publish_requested=1 AND publish_sent_at IS NULL AND schedule_state!='canceled' ORDER BY id")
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
