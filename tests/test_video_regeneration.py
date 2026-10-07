import pytest
from unittest.mock import AsyncMock
from backend.app.services import pipeline_runner
from backend.app.services.muse_worker import muse_worker
from tests.test_gemini_review import draft

@pytest.mark.asyncio
async def test_reject_clears_cached_prompt_and_passes_note_to_gemini(repo,monkeypatch):
    profile=await repo.create_profile({'name':'test','prompt_mau':'{topic}'})
    idea=await repo.create_idea({'profile_id':profile['id'],'chu_de':'topic','thong_diep':'message'})
    _,video=await repo.atomic_approve_idea(idea['id'])
    await repo.conn.execute("UPDATE videos SET status='cho_duyet_video',full_prompt_text='Tổng thời lượng dự kiến: 38.0 giây.',gemini_draft_json='{}',path_video='old.mp4',chat_url='https://muse.ai/thread/old' WHERE id=?",(video['id'],))
    stored,action=await repo.atomic_reject_video(video['id'],review_note='Giọng trầm hơn, bớt chữ.')
    assert action=='regenerating' and stored['regen_count']==1
    assert stored['full_prompt_text'] is None and stored['gemini_draft_json'] is None
    assert stored['path_video'] is None and stored['chat_url'] is None
    generate=AsyncMock(return_value=draft());review=AsyncMock(return_value=draft())
    monkeypatch.setattr(pipeline_runner.gemini_client,'generate_full_prompt',generate)
    monkeypatch.setattr(pipeline_runner.gemini_client,'review_full_prompt',review)
    worker=AsyncMock(return_value=[])
    monkeypatch.setattr(muse_worker,'run_jobs',worker)
    await pipeline_runner._run_pipeline_step(repo)
    assert generate.await_args.kwargs['reject_note']=='Giọng trầm hơn, bớt chữ.'
    prompt=worker.await_args.args[0][0].prompt_text
    assert '[YÊU CẦU TẠO LẠI — ĐÃ XÁC NHẬN]' in prompt
    assert 'Giọng trầm hơn, bớt chữ.' in prompt
    assert 'chấp nhận chi phí tạo lại' in prompt
    assert 'Không hỏi lại lựa chọn' in prompt

@pytest.mark.asyncio
async def test_two_regenerations_allowed_then_rejection_is_terminal(repo):
    profile=await repo.create_profile({'name':'test','prompt_mau':'{topic}'})
    idea=await repo.create_idea({'profile_id':profile['id'],'chu_de':'topic','thong_diep':'message'})
    _,video=await repo.atomic_approve_idea(idea['id'])
    for expected in (1,2):
        await repo.conn.execute("UPDATE videos SET status='cho_duyet_video' WHERE id=?",(video['id'],))
        stored,action=await repo.atomic_reject_video(video['id'])
        assert action=='regenerating' and stored['regen_count']==expected
    await repo.conn.execute("UPDATE videos SET status='cho_duyet_video' WHERE id=?",(video['id'],))
    stored,action=await repo.atomic_reject_video(video['id'])
    assert action=='rejected' and stored['status']=='tu_choi_video' and stored['regen_count']==2
