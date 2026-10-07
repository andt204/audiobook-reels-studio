import asyncio,json,sqlite3
from datetime import datetime,timedelta,timezone
import pytest
from unittest.mock import AsyncMock
from backend.app.db import get_db_repo,init_db,get_connection
from backend.app.exceptions import InvalidStateTransitionError
from backend.app.services import batch_schedule as service
from backend.app.services.schedule_models import ScheduleConfig,Window,instant
from backend.app.services.muse_schedule_client import receipt_items,build_prompt

NOW=datetime(2026,10,6,15,0,tzinfo=timezone.utc) # 22:00 VN

@pytest.fixture
def fixed(monkeypatch):
    monkeypatch.setattr(service,'now',lambda:NOW)
    monkeypatch.setattr(service,'notify',AsyncMock())
    return NOW

async def setup(repo,count=6,policy='partial'):
    profile=await repo.create_profile({'name':'Sách Nói - Bạn Nghe','prompt_mau':'{topic}','facebook_page_target':'Sách Nói - Bạn Nghe'})
    cfg=ScheduleConfig(publish_mode='scheduled_muse',batch_anchor_date='2026-10-07',partial_batch_policy=policy)
    await repo.conn.execute('UPDATE profiles SET schedule_config_json=? WHERE id=?',(json.dumps(cfg.snapshot()),profile['id']))
    for i in range(count): await add_post(repo,profile['id'],i)
    return profile['id'],cfg

async def add_post(repo,pid,index):
    idea=await repo.create_idea({'profile_id':pid,'chu_de':f'Book {index}','thong_diep':'test'})
    _,video=await repo.atomic_approve_idea(idea['id'])
    await repo.conn.execute("UPDATE videos SET status='cho_duyet_video',muse_video_id=?,muse_video_name=?,chat_url='https://muse.ai/thread/35934e9d-842a-4c5c-8202-4c70a9651c65',muse_identity_ack=1,muse_message_id=?,video_sha256='digest' WHERE id=?",(f'ARS-P{pid}-J{video["id"]}-R1',f'Book {index}',f'm{video["id"]}',video['id']))
    _,post=await repo.atomic_approve_video(video['id'],caption='Approved',hashtags=['#book'])
    assert post['status']=='cho_xep_lich' and not post['scheduled_at']
    assert post['publish_requested']==1
    return post

class FakeMuse:
    def __init__(self,mode='ok'):
        self.calls=[];self.remote={};self.mode=mode
    async def execute(self,payload,chat_url,before_send,on_chat):
        assert await before_send()
        await on_chat('https://muse.ai/thread/35934e9d-842a-4c5c-8202-4c70a9651c65')
        self.calls.append(payload)
        result={k:payload[k] for k in ('request_id','batch_id','page')};result['complete']=True;result['items']=[]
        for index,item in enumerate(payload['items']):
            key=item['schedule_key'];receipt={**item}
            if payload['action']=='schedule':
                receipt.update(status='accepted',schedule_id='remote-'+key)
                self.remote[key]=receipt.copy()
                if self.mode=='unsupported':receipt.update(status='unsupported',reason='No scheduling support');self.remote.pop(key)
                if self.mode=='partial' and index>0:continue
                if self.mode=='lost':continue
            elif payload['action']=='query':
                receipt.update(status='scheduled' if key in self.remote else 'not_found',schedule_id=self.remote.get(key,{}).get('schedule_id'))
                if self.mode=='incomplete':continue
            elif payload['action']=='cancel':
                if self.mode=='cancel_lost':continue
                if self.mode=='posted_race':receipt.update(status='already_posted',post_url='https://www.facebook.com/reel/12345')
                else:receipt.update(status='cancelled');self.remote.pop(key,None)
            result['items'].append(receipt)
        return result

@pytest.mark.asyncio
async def test_ui_schedule_receipt_without_id_is_saved_and_not_resent(repo,test_db_path,fixed):
    pid,cfg=await setup(repo,count=1)
    class UiMuse(FakeMuse):
        async def execute(self,*args):
            result=await super().execute(*args)
            for item in result['items']:
                item.update(schedule_id=None,schedule_url='https://business.facebook.com/latest/posts/scheduled_posts?asset_id=123',reason='Verified correct Reel, Page and time in Content > Scheduled.')
            return result
    client=UiMuse()
    await service.handoff_profile(test_db_path,pid,client)
    posts=await service.profile_posts(repo,pid)
    assert posts[0]['status']=='da_len_lich' and posts[0]['muse_schedule_id'] is None
    assert posts[0]['muse_schedule_url'].startswith('https://business.facebook.com/')
    assert json.loads(posts[0]['schedule_receipt_json'])['status']=='accepted'
    await service.handoff_profile(test_db_path,pid,client)
    assert len(client.calls)==1
    # Query and cancellation preserve the actual URL without inventing an ID.
    item=service.item_payload(posts[0],cfg)
    assert item['schedule_url']==posts[0]['muse_schedule_url'] and item['schedule_id'] is None

def test_ui_receipts_require_identity_time_and_real_meta_url():
    payload={'request_id':'r','batch_id':3,'page':'Page','action':'schedule','items':[{'schedule_key':'v27:g1','video_id':'ARS27','video_name':'Name','scheduled_at':'2026-10-07T20:38+07:00'}]}
    item={**payload['items'][0],'status':'accepted','schedule_id':None,'schedule_url':'https://business.facebook.com/latest/posts/scheduled_posts?asset_id=123','reason':'Verified in scheduled content'}
    response={**payload,'items':[item]}
    assert receipt_items(response,payload)
    # Equivalent time zone represents the same absolute minute.
    assert receipt_items({**response,'items':[{**item,'scheduled_at':'2026-10-07T13:38Z'}]},payload)
    for change in [{'schedule_url':'https://evil.example/latest/posts/scheduled_posts'}, {'reason':''}, {'video_id':'OTHER'}, {'scheduled_at':'2026-10-07T20:39+07:00'}]:
        assert not receipt_items({**response,'items':[{**item,**change}]},payload)

@pytest.mark.asyncio
async def test_six_videos_one_command_and_persisted_slots(repo,test_db_path,fixed):
    pid,cfg=await setup(repo);client=FakeMuse()
    await asyncio.gather(service.handoff_profile(test_db_path,pid,client),service.handoff_profile(test_db_path,pid,client))
    await service.handoff_profile(test_db_path,pid,client)
    assert len(client.calls)==1 and len(client.calls[0]['items'])==6
    posts=await service.profile_posts(repo,pid)
    assert all(p['status']=='da_len_lich' for p in posts)
    times={p['id']:p['scheduled_at'] for p in posts}
    assert len(set(times.values()))==6
    async with get_db_repo(test_db_path) as restarted:
        await service.recover_commands(restarted)
        assert {p['id']:p['scheduled_at'] for p in await service.profile_posts(restarted,pid)}==times
    daily={}
    for item in client.calls[0]['items']:
        value=instant(item['scheduled_at']);daily[value.date()]=daily.get(value.date(),0)+1
        minutes=value.hour*60+value.minute
        assert 405<=minutes<=450 or 1200<=minutes<=1275
    assert list(daily.values())==[2,2,2]

@pytest.mark.asyncio
async def test_partial_response_locks_missing_never_resends(repo,test_db_path,fixed):
    pid,cfg=await setup(repo,2);client=FakeMuse('partial')
    await service.handoff_profile(test_db_path,pid,client)
    assert [p['status'] for p in await service.profile_posts(repo,pid)]==['da_len_lich','dang_chua_ro']
    await service.handoff_profile(test_db_path,pid,client)
    assert len(client.calls)==1
    await add_post(repo,pid,3)
    await service.handoff_profile(test_db_path,pid,client)
    assert len(client.calls)==2 and len(client.calls[1]['items'])==1
    assert not ({i['schedule_key'] for i in client.calls[0]['items']} & {i['schedule_key'] for i in client.calls[1]['items']})

@pytest.mark.asyncio
async def test_wait_policy_sends_nothing_until_full(repo,test_db_path,fixed):
    pid,cfg=await setup(repo,5,'wait');client=FakeMuse()
    await service.handoff_profile(test_db_path,pid,client);assert not client.calls
    await add_post(repo,pid,6)
    await service.handoff_profile(test_db_path,pid,client);assert len(client.calls[0]['items'])==6

@pytest.mark.asyncio
async def test_replan_cancels_before_new_generations(repo,test_db_path,fixed):
    pid,cfg=await setup(repo,2);client=FakeMuse()
    await service.handoff_profile(test_db_path,pid,client)
    changed=cfg.model_copy(update={'windows':[Window(name='Sáng',start='08:00',end='08:30'),Window(name='Tối',start='20:00',end='21:15')]})
    view=await service.save_config(repo,pid,changed)
    assert view['current']['windows'][0]['start']=='06:45' and view['draft']['windows'][0]['start']=='08:00'
    rid=await service.begin_replan(repo,pid)
    with pytest.raises(InvalidStateTransitionError):await service.begin_replan(repo,pid)
    await service.advance_replan(test_db_path,rid,client)
    actions=[c['action'] for c in client.calls]
    assert actions==['schedule','query','cancel','cancel','schedule']
    posts=await service.profile_posts(repo,pid)
    assert all(p['generation']==2 and p['status']=='da_len_lich' for p in posts)
    effective=await service.rows(repo,"SELECT post_id,count(*) AS n FROM post_schedule_history WHERE outcome IN ('accepted','unknown') GROUP BY post_id")
    assert all(p['n']==1 for p in effective)
    assert (await service.row(repo,'SELECT status FROM replan_runs WHERE id=?',(rid,)))['status']=='done'

@pytest.mark.asyncio
async def test_unknown_cancel_locks_old_generation_and_capacity(repo,test_db_path,fixed):
    pid,cfg=await setup(repo,2);client=FakeMuse()
    await service.handoff_profile(test_db_path,pid,client);client.mode='cancel_lost'
    rid=await service.begin_replan(repo,pid)
    await service.advance_replan(test_db_path,rid,client)
    posts=await service.profile_posts(repo,pid)
    assert all(p['status']=='huy_chua_ro' and p['generation']==1 for p in posts)
    assert [c['action'] for c in client.calls].count('schedule')==1
    run=await service.row(repo,'SELECT * FROM replan_runs WHERE id=?',(rid,))
    assert run['status']=='needs_attention'
    newslots=await service.rows(repo,'SELECT * FROM schedule_slots WHERE batch_id=?',(run['new_batch_id'],))
    assert len(newslots)==4 # Two occupied slots remain reserved by uncertain old generations.

@pytest.mark.asyncio
async def test_posted_during_cancel_is_terminal(repo,test_db_path,fixed):
    pid,cfg=await setup(repo,1);client=FakeMuse()
    await service.handoff_profile(test_db_path,pid,client);client.mode='posted_race'
    rid=await service.begin_replan(repo,pid);await service.advance_replan(test_db_path,rid,client)
    post=(await service.profile_posts(repo,pid))[0]
    assert post['status']=='da_dang' and post['generation']==1
    with pytest.raises(sqlite3.IntegrityError):await repo.conn.execute("UPDATE posts SET status='cho_xep_lich' WHERE id=?",(post['id'],))
    assert [c['action'] for c in client.calls].count('schedule')==1

@pytest.mark.asyncio
async def test_restart_after_send_recovers_without_resubmit(repo,test_db_path,fixed):
    pid,cfg=await setup(repo,1)
    async with repo.transaction():
        batch=await service.plan_batch(repo,pid,cfg,1,NOW)
        await service.assign_batch(repo,pid,batch,cfg,NOW)
        cid=await service.prepare_command(repo,pid,'schedule',await service.profile_posts(repo,pid),cfg,batch['id'])
        await repo.conn.execute("UPDATE schedule_commands SET state='sending',sent_at=? WHERE id=?",(service.stamp(NOW),cid))
    await service.recover_commands(repo)
    assert (await service.profile_posts(repo,pid))[0]['status']=='dang_chua_ro'
    client=FakeMuse();await service.handoff_profile(test_db_path,pid,client)
    assert not client.calls

@pytest.mark.asyncio
async def test_incomplete_query_does_not_release_unknown(repo,test_db_path,fixed):
    pid,cfg=await setup(repo,1);client=FakeMuse('lost')
    await service.handoff_profile(test_db_path,pid,client)
    client.mode='incomplete';await service.query_posts(test_db_path,pid,await service.profile_posts(repo,pid),client)
    assert (await service.profile_posts(repo,pid))[0]['status']=='dang_chua_ro'
    assert (await service.row(repo,"SELECT outcome FROM post_schedule_history WHERE post_id=1"))['outcome']=='unknown'

@pytest.mark.asyncio
async def test_disabled_schedule_does_not_send(repo,test_db_path,fixed):
    pid,cfg=await setup(repo,1);client=FakeMuse()
    await repo.conn.execute('UPDATE profiles SET schedule_config_json=? WHERE id=?',(json.dumps(cfg.model_copy(update={'schedule_enabled':False}).snapshot()),pid))
    await service.handoff_profile(test_db_path,pid,client);assert not client.calls

@pytest.mark.asyncio
async def test_api_draft_preview_apply_and_new_status(repo,async_client,fixed):
    pid,cfg=await setup(repo,1)
    response=await async_client.get('/api/jobs');assert response.status_code==200
    response=await async_client.get(f'/api/profiles/{pid}/schedule-config');assert response.status_code==200
    response=await async_client.put(f'/api/profiles/{pid}/schedule-config',json=cfg.model_copy(update={'handoff_every_days':4}).snapshot())
    assert response.status_code==200 and response.json()['draft']['handoff_every_days']==4
    response=await async_client.post(f'/api/profiles/{pid}/schedule/preview');assert response.json()['capacity']==8
    response=await async_client.post(f'/api/profiles/{pid}/schedule/apply',json={'confirm':True});assert response.status_code==202
    response=await async_client.post(f'/api/profiles/{pid}/schedule/apply',json={'confirm':True});assert response.status_code==409

def test_receipts_require_exact_time_identity_and_unique_keys():
    payload={'request_id':'request','batch_id':1,'page':'test','action':'schedule','items':[{'schedule_key':'v1:g1','video_id':'ARS1','video_name':'Name','scheduled_at':'2026-10-07T07:00:00+07:00'}]}
    accepted={**payload['items'][0],'status':'accepted','schedule_id':'schedule-1'}
    response={**payload,'items':[accepted]}
    assert len(receipt_items(response,payload))==1
    for change in [{'scheduled_at':'2026-10-07T07:01:00+07:00'},{'video_id':'OTHER'},{'video_name':'OTHER'},{'schedule_id':''}]:
        assert not receipt_items({**response,'items':[{**accepted,**change}]},payload)
    assert not receipt_items({**response,'items':[accepted,accepted]},payload)
    assert not receipt_items({**response,'items':[{'schedule_key':{},'status':'accepted'}]},payload)
    assert 'LÊN LỊCH' in build_prompt(payload)

def test_windows_cannot_overlap_or_have_multiple_videos():
    with pytest.raises(ValueError):ScheduleConfig(windows=[Window(name='a',start='07:00',end='08:00'),Window(name='b',start='07:30',end='09:00')])
    with pytest.raises(ValueError):Window(name='a',start='07:00',end='08:00',capacity=2)

@pytest.mark.asyncio
async def test_unsupported_can_fall_back_to_app_without_resending_unknown(repo,test_db_path,fixed):
    pid,cfg=await setup(repo,1);client=FakeMuse('unsupported')
    await service.handoff_profile(test_db_path,pid,client)
    assert (await service.profile_posts(repo,pid))[0]['status']=='loi'
    await service.save_config(repo,pid,cfg.model_copy(update={'publish_mode':'app'}))
    rid=await service.begin_replan(repo,pid);await service.advance_replan(test_db_path,rid,client)
    post=(await service.profile_posts(repo,pid))[0]
    assert post['status']=='cho_dang' and post['schedule_owner']=='app' and post['scheduled_at']
    assert [c['action'] for c in client.calls]==['schedule']

@pytest.mark.asyncio
async def test_pause_and_cutoff_prevent_sending(repo,test_db_path,fixed):
    pid,cfg=await setup(repo,1)
    async with repo.transaction():
        batch=await service.plan_batch(repo,pid,cfg,1,NOW);await service.assign_batch(repo,pid,batch,cfg,NOW)
        cid=await service.prepare_command(repo,pid,'schedule',await service.profile_posts(repo,pid),cfg,batch['id'])
    await repo.set_setting('pipeline_paused','true')
    client=FakeMuse();await service.execute_command(test_db_path,cid,client)
    assert not client.calls and (await service.profile_posts(repo,pid))[0]['status']=='da_xep_gio'
    assert (await service.row(repo,'SELECT sent_at FROM schedule_commands WHERE id=?',(cid,)))['sent_at'] is None

@pytest.mark.asyncio
async def test_resolve_generation_and_release_only_explicit_confirmation(repo,test_db_path,fixed):
    pid,cfg=await setup(repo,1);client=FakeMuse('lost')
    await service.handoff_profile(test_db_path,pid,client);p=(await service.profile_posts(repo,pid))[0]
    with pytest.raises(InvalidStateTransitionError):await service.resolve_post(repo,p['id'],'cancelled',generation=99)
    result=await service.resolve_post(repo,p['id'],'still_scheduled',generation=1,schedule_id='verified-remote')
    assert result['status']=='da_len_lich'
    await service.resolve_post(repo,p['id'],'cancelled',generation=1)
    result=await repo.get_post_by_id(p['id']);assert result['status']=='cho_xep_lich'
    assert not await service.row(repo,"SELECT * FROM post_schedule_history WHERE post_id=? AND outcome IN ('accepted','unknown')",(p['id'],))

@pytest.mark.asyncio
async def test_v2_migration_preserves_posts_sequence_and_foreign_keys(tmp_path):
    from backend.app.db import SCHEMA_SQL
    path=tmp_path/'old.db';conn=await get_connection(path)
    await conn.executescript(SCHEMA_SQL)
    await conn.execute("INSERT INTO profiles(id,name,created_at,updated_at) VALUES(1,'legacy','now','now')")
    await conn.execute("INSERT INTO ideas(id,profile_id,chu_de,thong_diep,status,created_at,updated_at) VALUES(1,1,'topic','message','da_duyet','now','now')")
    await conn.execute("INSERT INTO videos(id,idea_id,profile_id,status,created_at,updated_at) VALUES(1,1,1,'da_duyet','now','now')")
    await conn.execute("INSERT INTO posts(id,video_id,status,idempotency_key,created_at,updated_at) VALUES(81,1,'da_dang','old','now','now')")
    await conn.execute('PRAGMA user_version=2');await conn.close()
    await init_db(path)
    async with get_db_repo(path) as repo:
        p=await repo.get_post_by_id(81);assert p['status']=='da_dang' and p['idempotency_key']=='old'
        cursor=await repo.conn.execute('PRAGMA foreign_key_check');assert not await cursor.fetchall()
        cursor=await repo.conn.execute("SELECT seq FROM sqlite_sequence WHERE name='posts'");assert (await cursor.fetchone())[0]>=81
        cursor=await repo.conn.execute('PRAGMA user_version');assert (await cursor.fetchone())[0]==3

@pytest.mark.asyncio
async def test_migration_rolls_back_on_bad_original_data(tmp_path):
    from backend.app.db import SCHEMA_SQL
    from backend.app.services.schedule_migration import migrate_v3
    conn=await get_connection(tmp_path/'broken.db');await conn.executescript(SCHEMA_SQL)
    await conn.execute('PRAGMA foreign_keys=OFF');await conn.execute('PRAGMA ignore_check_constraints=ON')
    await conn.execute("INSERT INTO posts(id,video_id,status,idempotency_key,created_at,updated_at) VALUES(1,999,'bad','key','now','now')")
    await conn.execute('PRAGMA user_version=2');await conn.execute('PRAGMA ignore_check_constraints=OFF')
    with pytest.raises(sqlite3.IntegrityError):await migrate_v3(conn)
    cursor=await conn.execute('PRAGMA user_version');assert (await cursor.fetchone())[0]==2
    cursor=await conn.execute('SELECT status FROM posts');assert (await cursor.fetchone())[0]=='bad'
    cursor=await conn.execute("SELECT name FROM sqlite_master WHERE name='posts_v3'");assert await cursor.fetchone() is None
    await conn.close()

@pytest.mark.asyncio
async def test_replan_restart_after_config_commit_does_not_increment_twice(repo,test_db_path,fixed):
    pid,cfg=await setup(repo,1);client=FakeMuse()
    rid=await service.begin_replan(repo,pid)
    await repo.conn.execute('UPDATE replan_runs SET step=6 WHERE id=?',(rid,))
    await repo.conn.execute('UPDATE profiles SET schedule_revision=2 WHERE id=?',(pid,))
    await service.advance_replan(test_db_path,rid,client)
    await service.advance_replan(test_db_path,rid,client)
    assert (await repo.get_profile(pid))['schedule_revision']==2
    assert len(client.calls)==1

@pytest.mark.asyncio
async def test_three_published_two_cancelled_one_unknown(repo,test_db_path,fixed,monkeypatch):
    pid,cfg=await setup(repo,6);client=FakeMuse()
    await service.handoff_profile(test_db_path,pid,client)
    posts=await service.profile_posts(repo,pid)
    for p in posts[:3]:
        await service.set_outcome(repo,p,{'status':'posted','post_url':f'https://www.facebook.com/reel/{10000+p["id"]}'},'query')
        await repo.conn.execute('UPDATE posts SET posted_at=scheduled_at WHERE id=?',(p['id'],))
        client.remote.pop(f'v{p["video_id"]}:g1')
    monkeypatch.setattr(service,'now',lambda:datetime(2026,10,8,5,0,tzinfo=timezone.utc))
    execute=client.execute
    async def mixed(payload,chat_url,before_send,on_chat):
        if payload['action']=='cancel' and payload['items'][0]['post_id']==posts[-1]['id']:
            assert await before_send();client.calls.append(payload);return None
        return await execute(payload,chat_url,before_send,on_chat)
    client.execute=mixed
    rid=await service.begin_replan(repo,pid);await service.advance_replan(test_db_path,rid,client)
    result=await service.profile_posts(repo,pid)
    assert [p['status'] for p in result]==['da_dang']*3+['da_len_lich']*2+['huy_chua_ro']
    assert [p['generation'] for p in result]==[1,1,1,2,2,1]
    new=client.calls[-1]
    assert new['action']=='schedule' and len(new['items'])==2
    assert {i['post_id'] for i in new['items']}=={posts[3]['id'],posts[4]['id']}

@pytest.mark.asyncio
async def test_random_faults_and_restart_keep_one_effective_generation(repo,test_db_path,fixed):
    import random
    pid,cfg=await setup(repo,3);client=FakeMuse();randomizer=random.Random(42)
    for step in range(12):
        client.mode=randomizer.choice(['ok','partial','lost','cancel_lost'])
        if step%3==0:await add_post(repo,pid,100+step)
        await service.handoff_profile(test_db_path,pid,client)
        if step%2:
            rid=await service.begin_replan(repo,pid);await service.advance_replan(test_db_path,rid,client)
        await service.recover_commands(repo)
        effective=await service.rows(repo,"SELECT post_id,count(*) AS n FROM post_schedule_history WHERE outcome IN ('accepted','unknown') GROUP BY post_id")
        assert all(p['n']==1 for p in effective)
        active=await service.rows(repo,"SELECT post_id,count(*) AS n FROM schedule_slots WHERE status IN ('assigned','locked') AND post_id IS NOT NULL GROUP BY post_id")
        assert all(p['n']==1 for p in active)

@pytest.mark.asyncio
async def test_approval_during_fallback_finishes_in_correct_queue(repo,test_db_path,fixed,monkeypatch):
    pid,cfg=await setup(repo,0);client=FakeMuse()
    await service.save_config(repo,pid,cfg.model_copy(update={'publish_mode':'app'}))
    rid=await service.begin_replan(repo,pid)
    handoff=service.handoff_profile
    async def approve_during_finalize(*args,**kwargs):
        await handoff(*args,**kwargs)
        await add_post(repo,pid,999)
    monkeypatch.setattr(service,'handoff_profile',approve_during_finalize)
    await service.advance_replan(test_db_path,rid,client)
    post=(await service.profile_posts(repo,pid))[0]
    assert post['status']=='cho_dang' and post['schedule_owner']=='app' and post['scheduled_at']
    assert not client.calls
