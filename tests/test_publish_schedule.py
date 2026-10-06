import asyncio,json
from datetime import datetime,timedelta,timezone
from unittest.mock import AsyncMock
import pytest
from backend.app.services import publish_schedule as schedule,publisher
from backend.app.exceptions import InvalidStateTransitionError

NOW=datetime(2026,10,6,0,0,tzinfo=timezone.utc) # 07:00 Vietnam

async def post(repo,topic='topic'):
    profile=await repo.create_profile({'name':'test','prompt_mau':'{topic}'})
    idea=await repo.create_idea({'profile_id':profile['id'],'chu_de':topic,'thong_diep':'message'})
    _,video=await repo.atomic_approve_idea(idea['id'])
    await repo.update_video(video['id'],{'status':'cho_duyet_video'})
    _,result=await repo.atomic_approve_video(video['id'])
    return result

@pytest.mark.asyncio
async def test_two_windows_persist_random_time_across_connections(repo,test_db_path,monkeypatch):
    monkeypatch.setattr(schedule,'utcnow',lambda:NOW)
    first=await post(repo,'first');second=await post(repo,'second');third=await post(repo,'third')
    assert first['slot_key']=='2026-10-06-morning'
    assert second['slot_key']=='2026-10-06-evening'
    assert third['slot_key']=='2026-10-07-morning'
    for p in [first,second,third]:
        vn=schedule.parse(p['scheduled_at']).astimezone(schedule.VN)
        minute=vn.hour*60+vn.minute
        assert 6*60+45<=minute<=7*60+30 or 20*60<=minute<=21*60+15
        assert schedule.parse(p['scheduled_at'])>=NOW+schedule.MIN_LEAD
    from backend.app.db import get_db_repo
    async with get_db_repo(test_db_path) as restarted:
        await schedule.maintain_calendar(restarted,NOW)
        assert (await restarted.get_post_by_video_id(first['video_id']))['scheduled_at']==first['scheduled_at']

@pytest.mark.asyncio
async def test_missed_slots_move_to_future_without_burst(repo,monkeypatch):
    monkeypatch.setattr(schedule,'utcnow',lambda:NOW)
    first=await post(repo,'first');second=await post(repo,'second')
    await repo.conn.execute('UPDATE posts SET publish_requested=1')
    next_day=NOW+timedelta(days=1,hours=2)
    await schedule.maintain_calendar(repo,next_day)
    cursor=await repo.conn.execute('SELECT scheduled_at,slot_key FROM posts ORDER BY id')
    rows=await cursor.fetchall()
    assert len({r['slot_key'] for r in rows})==2
    assert all(schedule.parse(r['scheduled_at'])>=next_day+schedule.MIN_LEAD for r in rows)
    cursor=await repo.conn.execute("SELECT count(*) FROM publish_slots WHERE state='missed'")
    assert (await cursor.fetchone())[0]==2

@pytest.mark.asyncio
async def test_cancel_reschedule_deadline_and_no_duplicates(repo,monkeypatch):
    monkeypatch.setattr(schedule,'utcnow',lambda:NOW)
    first=await post(repo,'first');second=await post(repo,'second')
    with pytest.raises(ValueError):
        await schedule.edit_schedule(repo,first['id'],'reschedule','2026-10-06T20:30:00+07:00',NOW)
    unchanged=await repo.get_post_by_video_id(first['video_id'])
    assert unchanged['scheduled_at']==first['scheduled_at']
    changed=await schedule.edit_schedule(repo,first['id'],'reschedule','2026-10-06T07:25:00+07:00',NOW)
    assert changed['scheduled_at']=='2026-10-06T00:25:00+00:00'
    with pytest.raises(InvalidStateTransitionError):
        await schedule.edit_schedule(repo,first['id'],'cancel',now=NOW+timedelta(minutes=11))
    canceled=await schedule.edit_schedule(repo,second['id'],'cancel',now=NOW)
    assert canceled['publish_requested']==0 and canceled['schedule_state']=='canceled'
    replacement=await post(repo,'replacement')
    assert replacement['slot_key']==second['slot_key']
    await repo.conn.execute("UPDATE posts SET publish_sent_at='sent' WHERE id=?",(first['id'],))
    with pytest.raises(InvalidStateTransitionError):
        await schedule.edit_schedule(repo,first['id'],'reschedule',now=NOW)

@pytest.mark.asyncio
async def test_dispatch_future_manual_and_canceled_never_call_muse(repo,test_db_path,monkeypatch):
    monkeypatch.setattr(schedule,'utcnow',lambda:NOW)
    monkeypatch.setattr(publisher,'utcnow',lambda:NOW)
    p=await post(repo)
    await repo.conn.execute("UPDATE posts SET publish_requested=1,publish_payload='{}' WHERE id=?",(p['id'],))
    send=AsyncMock();monkeypatch.setattr(publisher,'send_publish_request',send)
    await publisher.dispatch_publish_once(test_db_path)
    assert not send.called # Future schedule.
    await repo.conn.execute('UPDATE posts SET scheduled_at=? WHERE id=?',(schedule.iso(NOW),p['id']))
    await repo.set_setting('pipeline.publish_mode','manual')
    await publisher.dispatch_publish_once(test_db_path)
    assert not send.called
    await repo.set_setting('pipeline.publish_mode','app')
    await repo.conn.execute("UPDATE posts SET schedule_state='canceled',publish_requested=0 WHERE id=?",(p['id'],))
    await publisher.dispatch_publish_once(test_db_path)
    assert not send.called

@pytest.mark.asyncio
async def test_due_claim_once_and_journal_prevents_retry(repo,test_db_path,monkeypatch):
    monkeypatch.setattr(schedule,'utcnow',lambda:NOW)
    monkeypatch.setattr(publisher,'utcnow',lambda:NOW)
    p=await post(repo)
    await repo.conn.execute("UPDATE posts SET scheduled_at=?,publish_requested=1,publish_payload='{}' WHERE id=?",(schedule.iso(NOW),p['id']))
    calls=[]
    async def send(payload,event,before_send):
        calls.append(payload)
        assert await before_send()
        raise RuntimeError('Interrupted after send')
    monkeypatch.setattr(publisher,'send_publish_request',send)
    await asyncio.gather(publisher.dispatch_publish_once(test_db_path),publisher.dispatch_publish_once(test_db_path))
    await publisher.dispatch_publish_once(test_db_path)
    assert len(calls)==1
    result=await repo.get_post_by_video_id(p['video_id'])
    assert result['status']=='dang_chua_ro' and result['publish_sent_at']

@pytest.mark.asyncio
async def test_approve_api_does_not_dispatch_muse(async_client,repo,monkeypatch):
    profile=await repo.create_profile({'name':'test','prompt_mau':'{topic}'})
    idea=await repo.create_idea({'profile_id':profile['id'],'chu_de':'topic','thong_diep':'message'})
    _,video=await repo.atomic_approve_idea(idea['id'])
    await repo.update_video(video['id'],{'status':'cho_duyet_video'})
    dispatch=AsyncMock();monkeypatch.setattr(publisher,'dispatch_publish_once',dispatch)
    response=await async_client.post(f"/api/videos/{video['id']}/approve")
    assert response.status_code==200 and response.json()['scheduled_at']
    assert not dispatch.called
