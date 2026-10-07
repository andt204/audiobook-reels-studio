import json
from pathlib import Path
import pytest
from backend.app.db import init_db,get_connection,Repository
from backend.app.services.muse_types import MuseResult,MuseError

async def queued(repo):
    profile=await repo.create_profile({'name':'test','prompt_mau':'{topic} {message} {outline} {closing_line} {used_topics} {keywords}'})
    idea=await repo.create_idea({'profile_id':profile['id'],'chu_de':'topic','thong_diep':'message'})
    result=await repo.atomic_approve_idea(idea['id'])
    return result[1]

@pytest.mark.asyncio
async def test_result_commit_is_conditional_and_idempotent(repo):
    video=await queued(repo)
    result=MuseResult(Path('test.mp4'),'button',{'width':720,'height':1280,'fps':29.97,'duration':24,'size':300000,'has_audio':True},'reused scene','https://muse.ai/chat/test',2,['nhieu_video'])
    assert not await repo.complete_muse_job(video['id'],result)
    assert await repo.claim_muse_job(video['id'])
    assert await repo.complete_muse_job(video['id'],result)
    assert not await repo.complete_muse_job(video['id'],result)
    stored=await repo.get_video_with_details(video['id'])
    assert stored['duration_sec']==24 and stored['warnings']==['nhieu_video'] and stored['muse_reply_text']=='reused scene'
    cursor=await repo.conn.execute("SELECT COUNT(*) FROM events WHERE event_type='video_ready' AND ref_id=?",(video['id'],))
    assert (await cursor.fetchone())[0]==1

@pytest.mark.asyncio
async def test_pause_and_quota_block_claim(repo):
    video=await queued(repo)
    await repo.set_setting('pipeline_paused','true')
    assert not await repo.claim_muse_job(video['id'])
    await repo.set_setting('pipeline_paused','false')
    await repo.conn.execute('UPDATE profiles SET han_muc_ngay=0 WHERE id=?',(video['profile_id'],))
    assert not await repo.claim_muse_job(video['id'])

@pytest.mark.asyncio
async def test_interface_error_pauses_worker_and_preserves_reply(repo):
    video=await queued(repo);assert await repo.claim_muse_job(video['id'])
    error=MuseError('giao_dien_doi','selector changed','reply note','https://muse.ai/chat/test')
    assert await repo.fail_muse_job(video['id'],error)
    assert await repo.get_setting('pipeline_paused')=='true'
    assert (await repo.get_video_with_details(video['id']))['muse_reply_text']=='reply note'

@pytest.mark.asyncio
async def test_migration_preserves_v1_data(tmp_path):
    path=tmp_path/'v1.db';await init_db(path)
    conn=await get_connection(path)
    try:
        await conn.execute('PRAGMA user_version=1')
        await conn.execute("INSERT INTO settings(key,value,updated_at) VALUES('migration-marker','preserve','now')")
    finally:await conn.close()
    await init_db(path)
    conn=await get_connection(path)
    try:
        assert await Repository(conn).get_setting('migration-marker')=='preserve'
        cursor=await conn.execute('PRAGMA user_version');assert (await cursor.fetchone())[0]==3
        cursor=await conn.execute('PRAGMA table_info(videos)');columns={row[1] for row in await cursor.fetchall()}
        assert {'muse_reply_text','chat_url','warnings_json'}<=columns
    finally:await conn.close()


@pytest.mark.asyncio
async def test_two_jobs_claim_when_quota_allows_and_explain_when_full(repo):
    first=await queued(repo)
    profile_id=first['profile_id']
    idea=await repo.create_idea({'profile_id':profile_id,'chu_de':'second topic','thong_diep':'message'})
    _,second=await repo.atomic_approve_idea(idea['id'])
    await repo.conn.execute('UPDATE profiles SET han_muc_ngay=1 WHERE id=?',(profile_id,))
    assert await repo.claim_muse_job(first['id'])
    assert not await repo.claim_muse_job(second['id'])
    cursor=await repo.conn.execute("SELECT message FROM events WHERE event_type='muse.queue_blocked' AND ref_id=?",(second['id'],))
    assert '1/1' in (await cursor.fetchone())[0]
    assert (await repo.get_video_with_details(second['id']))['status']=='cho_tao'
    await repo.conn.execute('UPDATE profiles SET han_muc_ngay=2 WHERE id=?',(profile_id,))
    assert await repo.claim_muse_job(second['id'])


@pytest.mark.asyncio
async def test_deferred_gemini_releases_quota_and_honors_deadline(repo):
    video=await queued(repo)
    assert await repo.claim_muse_job(video['id'])
    assert await repo.defer_gemini_job(video['id'],'HTTP 503')
    stored=await repo.get_video_with_details(video['id'])
    assert stored['status']=='cho_tao' and stored['started_at'] is None
    assert stored['gemini_retry_count']==1 and stored['gemini_retry_at']
    assert (await repo.get_job_detail(video['id']))['retry_at']==stored['gemini_retry_at']
    assert not await repo.claim_muse_job(video['id'])
    await repo.conn.execute("UPDATE videos SET gemini_retry_at='2000-01-01T00:00:00.000Z' WHERE id=?",(video['id'],))
    assert await repo.claim_muse_job(video['id'])
    await repo.conn.execute('UPDATE videos SET gemini_retry_count=5 WHERE id=?',(video['id'],))
    assert not await repo.defer_gemini_job(video['id'],'HTTP 503')
    assert (await repo.get_video_with_details(video['id']))['status']=='loi'
    await repo.retry_video_render(video['id'])
    assert (await repo.get_video_with_details(video['id']))['gemini_retry_count']==0


@pytest.mark.asyncio
async def test_manual_retry_bypasses_gemini_wait_but_not_running_job(repo):
    from backend.app.exceptions import InvalidStateTransitionError
    video=await queued(repo)
    assert await repo.claim_muse_job(video['id'])
    with pytest.raises(InvalidStateTransitionError): await repo.retry_video_render(video['id'])
    await repo.defer_gemini_job(video['id'],'HTTP 503')
    assert not await repo.claim_muse_job(video['id'])
    updated=await repo.retry_video_render(video['id'])
    assert updated['status']=='cho_tao' and updated['gemini_retry_count']==0
    assert await repo.claim_muse_job(video['id'])
    with pytest.raises(InvalidStateTransitionError): await repo.retry_video_render(video['id'])
