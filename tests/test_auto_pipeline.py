from unittest.mock import AsyncMock
import pytest
from backend.app.services import pipeline_runner as runner
from backend.app.services.muse_worker import muse_worker
from backend.app.services.muse_types import MuseError
from backend.app.db import get_db_repo

async def queued(repo):
    p=await repo.create_profile({'name':'Auto test','prompt_mau':'{topic}'})
    i=await repo.create_idea({'profile_id':p['id'],'chu_de':'topic','thong_diep':'message'})
    _,v=await repo.atomic_approve_idea(i['id'])
    await repo.update_video(v['id'],{'full_prompt_text':'Tổng thời lượng dự kiến: 38.0 giây.\nMọi khoảng ngưng chỉ dừng lời thoại\n[PHỤ ĐỀ KARAOKE THEO TỪ]\n- Quy tắc giọng đọc & Nhịp kể xuyên suốt:'})
    return p,v

@pytest.mark.asyncio
async def test_auto_switch_pause_and_job_eligibility(repo,monkeypatch):
    p,v=await queued(repo)
    run=AsyncMock()
    monkeypatch.setattr(runner,'run_pipeline_step',run)
    await runner.auto_pipeline_tick(repo)
    assert not run.called
    await repo.set_setting('pipeline.auto_mode','true')
    await runner.auto_pipeline_tick(repo)
    assert run.await_args.kwargs=={'automatic':True}
    run.reset_mock()
    await repo.set_setting('pipeline_paused','true')
    await runner.auto_pipeline_tick(repo)
    assert not run.called
    await repo.set_setting('pipeline_paused','false')
    await repo.conn.execute("UPDATE videos SET status='loi' WHERE id=?",(v['id'],))
    await runner.auto_pipeline_tick(repo)
    assert not run.called

@pytest.mark.asyncio
async def test_manual_run_works_with_auto_off_and_send_is_journaled(repo,monkeypatch):
    _,v=await queued(repo)
    async def worker(jobs,cfg,event,before_start,complete,before_send):
        assert await before_start(jobs[0].video_id)
        assert await before_send(jobs[0].video_id)
        assert not await before_send(jobs[0].video_id)
        return [MuseError('muse_gui_chua_xac_nhan','No receipt')]
    monkeypatch.setattr(muse_worker,'run_jobs',worker)
    monkeypatch.setattr(runner.TelegramNotifier,'notify_error',AsyncMock())
    await runner.run_pipeline_step(repo)
    stored=await repo.get_video_with_details(v['id'])
    assert stored['status']=='loi' and stored['muse_prompt_attempted_at']
    await repo.set_setting('pipeline.auto_mode','true')
    run=AsyncMock();monkeypatch.setattr(runner,'run_pipeline_step',run)
    await runner.auto_pipeline_tick(repo)
    assert not run.called

@pytest.mark.asyncio
async def test_turning_auto_off_before_send_requeues_without_sending(repo,monkeypatch):
    _,v=await queued(repo)
    await repo.set_setting('pipeline.auto_mode','true')
    async def worker(jobs,cfg,event,before_start,complete,before_send):
        await repo.set_setting('pipeline.auto_mode','false')
        assert not await before_start(jobs[0].video_id)
        assert not await before_send(jobs[0].video_id)
        return [MuseError('pipeline_paused','Auto off')]
    monkeypatch.setattr(muse_worker,'run_jobs',worker)
    await runner.run_pipeline_step(repo,automatic=True)
    stored=await repo.get_video_with_details(v['id'])
    assert stored['status']=='cho_tao' and stored['muse_prompt_attempted_at'] is None

@pytest.mark.asyncio
async def test_recovery_does_not_resubmit_attempted_prompt(repo,test_db_path,tmp_path,monkeypatch):
    from backend.app.services import muse_recovery
    _,v=await queued(repo)
    await repo.conn.execute("UPDATE videos SET status='dang_tao',started_at='2000-01-01T00:00:00.000Z',muse_prompt_attempted_at='2000-01-01T00:00:00.000Z' WHERE id=?",(v['id'],))
    monkeypatch.setattr(muse_recovery,'get_db_repo',lambda:get_db_repo(test_db_path))
    monkeypatch.setattr(muse_recovery,'VIDEOS_DIR',tmp_path)
    await muse_recovery.recover_muse_jobs()
    stored=await repo.get_video_with_details(v['id'])
    assert stored['status']=='loi' and stored['error_type']=='muse_gui_chua_xac_nhan'
