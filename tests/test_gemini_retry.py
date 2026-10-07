import asyncio
import httpx
import pytest
from unittest.mock import AsyncMock
from backend.app.services import gemini_client as module
from backend.app.services.gemini_client import GeminiClient,GeminiUnavailable,GeminiConfigurationError

@pytest.mark.asyncio
async def test_fallback_then_backoff_recovers(monkeypatch):
    calls=[]
    def respond(request):
        calls.append(request)
        if len(calls)<=2: return httpx.Response(503,headers={'Retry-After':'12'})
        return httpx.Response(200,json={'candidates':[{'content':{'parts':[{'text':'{"ok":true}'}]}}]})
    real_client=httpx.AsyncClient
    monkeypatch.setattr(module.httpx,'AsyncClient',lambda **kwargs:real_client(transport=httpx.MockTransport(respond)))
    monkeypatch.setattr(module,'CANDIDATE_MODELS',['main','fallback'])
    sleeping=AsyncMock();monkeypatch.setattr(module.asyncio,'sleep',sleeping)
    progress=AsyncMock()
    result=await GeminiClient('secret-test')._generate_json('prompt',.6,lambda x:x,3,progress)
    assert result=={'ok':True} and len(calls)==3
    assert '/main:' in str(calls[0].url) and '/fallback:' in str(calls[1].url)
    assert 12<=sleeping.await_args.args[0]<=13
    assert all('secret-test' not in str(request.url) for request in calls)

@pytest.mark.asyncio
async def test_all_503_is_transient_but_auth_is_not(monkeypatch):
    real_client=httpx.AsyncClient
    status=[503]
    monkeypatch.setattr(module.httpx,'AsyncClient',lambda **kwargs:real_client(transport=httpx.MockTransport(lambda r:httpx.Response(status[0]))))
    monkeypatch.setattr(module,'CANDIDATE_MODELS',['main'])
    sleeping=AsyncMock();monkeypatch.setattr(module.asyncio,'sleep',sleeping)
    client=GeminiClient('test')
    with pytest.raises(GeminiUnavailable):await client._generate_json('prompt',.6,lambda x:x,3)
    assert sleeping.await_count==2
    status[0]=403;sleeping.reset_mock()
    with pytest.raises(GeminiConfigurationError):await client._generate_json('prompt',.6,lambda x:x,3)
    assert sleeping.await_count==0


@pytest.mark.asyncio
async def test_pipeline_defers_overload_without_launching_muse(repo,monkeypatch):
    from backend.app.services import pipeline_runner
    from backend.app.services.muse_worker import muse_worker
    profile=await repo.create_profile({'name':'retry','prompt_mau':'{topic} {message} {outline} {closing_line} {used_topics} {keywords}'})
    idea=await repo.create_idea({'profile_id':profile['id'],'chu_de':'topic','thong_diep':'message'})
    _,video=await repo.atomic_approve_idea(idea['id'])
    generation=AsyncMock(side_effect=GeminiUnavailable('HTTP 503'))
    worker=AsyncMock()
    monkeypatch.setattr(pipeline_runner.gemini_client,'generate_full_prompt',generation)
    monkeypatch.setattr(muse_worker,'run_jobs',worker)
    await pipeline_runner._run_pipeline_step(repo)
    stored=await repo.get_video_with_details(video['id'])
    assert stored['status']=='cho_tao' and stored['error_type']=='gemini_tam_thoi'
    assert stored['started_at'] is None and not worker.called
    await pipeline_runner._run_pipeline_step(repo,retry_only=True)
    assert generation.await_count==1

@pytest.mark.asyncio
async def test_cached_prompt_skips_gemini(repo,monkeypatch):
    from backend.app.services import pipeline_runner
    from backend.app.services.muse_worker import muse_worker
    from backend.app.services.prompt_builder import BOOK_SOURCE_RULE,BOOK_REVIEW_RULE,HOOK_LAYOUT_RULE
    profile=await repo.create_profile({'name':'cache','prompt_mau':'{topic} {message} {outline} {closing_line} {used_topics} {keywords}'})
    idea=await repo.create_idea({'profile_id':profile['id'],'chu_de':'topic','thong_diep':'message'})
    _,video=await repo.atomic_approve_idea(idea['id'])
    prompt='[Global Style & Audio-Visual Flow]\nTổng thời lượng dự kiến: 38.0 giây.\nMọi khoảng ngưng chỉ dừng lời thoại\n[PHỤ ĐỀ KARAOKE THEO TỪ]\n- Quy tắc giọng đọc & Nhịp kể xuyên suốt:\n'+BOOK_SOURCE_RULE+'\n'+BOOK_REVIEW_RULE+'\n'+HOOK_LAYOUT_RULE
    await repo.update_video(video['id'],{'full_prompt_text':prompt})
    generation=AsyncMock();worker=AsyncMock(return_value=[])
    monkeypatch.setattr(pipeline_runner.gemini_client,'generate_full_prompt',generation)
    monkeypatch.setattr(muse_worker,'run_jobs',worker)
    await pipeline_runner._run_pipeline_step(repo)
    assert not generation.called
    sent=worker.await_args.args[0][0].prompt_text
    assert sent.startswith(prompt)
    assert f"ARS-P{profile['id']}-J{video['id']}-R1" in sent
    assert 'không phải nội dung video' in sent
